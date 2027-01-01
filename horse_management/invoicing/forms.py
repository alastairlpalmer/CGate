"""
Forms for invoicing app.
"""

from datetime import timedelta
from decimal import Decimal

from django import forms
from django.urls import reverse_lazy
from django.utils import timezone

from core.models import Owner
from core.widgets import MoneyInput
from invoicing import businesses
from invoicing.models import ClientCredit, Invoice, Payment
from core.templatetags.ui_extras import gbp

# Refresh the live preview panel whenever the owner or period changes — the
# invoice_preview endpoint reads owner/period_start/period_end from the
# included form fields.
#
# The boosted <body> sets hx-select="#main-content", hx-swap="outerHTML" and
# hx-push-url="true", and htmx inherits all three onto descendant requests.
# Left inherited, the preview response (a partial with no #main-content)
# selects to nothing, the empty outerHTML swap deletes #preview-content, and
# the address bar is rewritten to /invoicing/preview/?...&csrfmiddlewaretoken=…
# — from there "Create Invoice" leaves the user on a blank page. Each must be
# overridden locally.
PREVIEW_HTMX_ATTRS = {
    'hx-get': reverse_lazy('invoice_preview'),
    'hx-trigger': 'change',
    'hx-target': '#preview-content',
    'hx-include': 'closest form',
    'hx-select': 'unset',
    'hx-swap': 'innerHTML',
    'hx-push-url': 'false',
    # The CSRF token has no business in a GET query string (URL bar,
    # history, server logs).
    'hx-params': 'not csrfmiddlewaretoken',
}


class InvoiceCreateForm(forms.Form):
    """Form for creating a new invoice."""

    owner = forms.ModelChoiceField(
        queryset=Owner.objects.active(),
        widget=forms.Select(attrs={'class': 'form-select', **PREVIEW_HTMX_ATTRS})
    )
    period_start = forms.DateField(
        widget=forms.DateInput(
            format='%Y-%m-%d',
            # A period, not one day: no Yesterday, Today and Tomorrow (date_quick.js).
            attrs={'class': 'form-input', 'type': 'date', 'data-date-quick': 'off', **PREVIEW_HTMX_ATTRS},
        )
    )
    period_end = forms.DateField(
        widget=forms.DateInput(
            format='%Y-%m-%d',
            # A period, not one day: no Yesterday, Today and Tomorrow (date_quick.js).
            attrs={'class': 'form-input', 'type': 'date', 'data-date-quick': 'off', **PREVIEW_HTMX_ATTRS},
        )
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set by clean() when the period collides with a live invoice, so
        # the template can link to it rather than leave the user to hunt
        # for the invoice number in the list.
        self.overlapping_invoice = None
        # Set by clean() when the start moved past invoices that already
        # cover it: (requested start, live invoices skipped).
        self.start_moved_from = None
        self.skipped_invoices = []

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('period_start')
        end = cleaned_data.get('period_end')
        owner = cleaned_data.get('owner')

        if start and end and start > end:
            raise forms.ValidationError("Period start must be before period end.")

        if owner and start and end:
            from .services import InvoiceService
            resolved = InvoiceService.resolve_period(owner, start, end)
            existing = resolved['blocker']
            if existing:
                self.overlapping_invoice = existing
                raise forms.ValidationError(
                    f"{owner.name} already has invoice {existing.invoice_number} "
                    f"covering {existing.period_start} to {existing.period_end} "
                    f"which overlaps with this period. For a stay recorded after that "
                    f"invoice, use Livery check on the Invoices page."
                )
            # Invoices cover only the start of the range: bill from the
            # first day they do not cover.
            if resolved['period_start'] != start:
                self.start_moved_from = start
                self.skipped_invoices = resolved['invoiced']
                cleaned_data['period_start'] = resolved['period_start']

        return cleaned_data


class InvoiceUpdateForm(forms.ModelForm):
    """Form for updating invoice details."""

    # Valid status transitions
    ALLOWED_TRANSITIONS = {
        'draft': {'draft', 'sent', 'cancelled'},
        'sent': {'sent', 'paid', 'overdue', 'cancelled'},
        'overdue': {'overdue', 'paid', 'cancelled'},
        'paid': {'paid'},
        'cancelled': {'cancelled'},
        'closed': {'closed'},  # invoicing/closing.py closes and reopens
    }

    class Meta:
        model = Invoice
        fields = ['status', 'customer_reference', 'payment_terms_days', 'due_date', 'notes']
        widgets = {
            'customer_reference': forms.TextInput(attrs={'class': 'form-input'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'payment_terms_days': forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric'}),
            'due_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.status != Invoice.Status.CLOSED:
            self.fields['status'].choices = [c for c in self.fields['status'].choices if c[0] != Invoice.Status.CLOSED]
        # An empty date on a draft: the days to pay start when it is sent.
        self.due_from_sending = self.instance.due_from_sending
        # A draft can move to another business (invoicing/businesses.py).
        if businesses.others() and self.instance.status == Invoice.Status.DRAFT and not businesses.why_not(self.instance):
            self.fields['business'] = forms.ChoiceField(
                label='Invoice from', required=False, widget=forms.Select(attrs={'class': 'form-select'}),
                choices=[(businesses.MAIN, businesses.name_of(None)), *((b.pk, str(b)) for b in businesses.others())],
                initial=self.instance.business_id or businesses.MAIN,
                help_text='A change gives the draft a new number, and the VAT and bank details of that business.',
            )
        if self.due_from_sending:
            self.initial['due_date'] = None

    def clean(self):
        cleaned = super().clean()
        # Set to Sent by hand (printed, or given to the owner): that is the
        # day it went out.
        if (
            self.due_from_sending
            and cleaned.get('status') == Invoice.Status.SENT
            and 'due_date' in cleaned and not cleaned['due_date']
            and cleaned.get('payment_terms_days') is not None
        ):
            cleaned['due_date'] = timezone.localdate() + timedelta(days=cleaned['payment_terms_days'])
        return cleaned

    def clean_status(self):
        new_status = self.cleaned_data['status']
        if self.instance and self.instance.pk:
            current_status = self.instance.status
            allowed = self.ALLOWED_TRANSITIONS.get(current_status, set())
            if new_status not in allowed:
                raise forms.ValidationError(
                    f"Cannot change status from '{self.instance.get_status_display()}' "
                    f"to '{dict(Invoice.Status.choices).get(new_status, new_status)}'."
                )
            if (
                new_status != current_status
                and self.instance.is_send_queued
                and current_status == Invoice.Status.DRAFT
            ):
                raise forms.ValidationError(
                    "This invoice is being emailed right now. Wait for the send "
                    "to finish, then change its status."
                )
            # Money received against a cancelled invoice drops out of the
            # statement, aged debtors and reconciliation, and the owner is
            # never credited for it.
            if (
                new_status == Invoice.Status.CANCELLED
                and current_status != Invoice.Status.CANCELLED
                and self.instance.payments.exclude(method=Payment.Method.CREDIT).exists()
            ):
                raise forms.ValidationError(
                    "This invoice has payments or credit notes. Void them first, "
                    "then cancel the invoice."
                )
            # As for a delete (Invoice.deletion_blocker): the days are free
            # again, and the next invoice has this livery already.
            if new_status == Invoice.Status.CANCELLED and current_status == Invoice.Status.DRAFT:
                adjusted_on = self.instance.adjusted_on
                if adjusted_on:
                    raise forms.ValidationError(
                        f"{adjusted_on} bills livery that this draft missed. "
                        f"Delete or cancel {adjusted_on} first."
                    )
        return new_status

    def save(self, commit=True):
        if 'status' in self.changed_data and self.instance.status == Invoice.Status.SENT:
            self.instance.sent_how = Invoice.SentHow.HAND
        return super().save(commit)


class PaymentForm(forms.ModelForm):
    """Form for recording a payment against an invoice."""

    class Meta:
        model = Payment
        fields = ['date', 'amount', 'method', 'reference', 'notes']
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'amount': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'method': forms.Select(attrs={'class': 'form-select'}),
            'reference': forms.TextInput(attrs={'class': 'form-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    # One token for each form shown (invoicing.views.payment_create).
    form_token = forms.CharField(required=False, max_length=36, widget=forms.HiddenInput)

    def __init__(self, *args, invoice=None, **kwargs):
        import uuid

        super().__init__(*args, **kwargs)
        self.invoice = invoice
        if not self.is_bound:
            self.fields['form_token'].initial = str(uuid.uuid4())
        # Credit notes are issued from their own form, which numbers them.
        # Online payments come only from the provider (payments.webhooks).
        self.fields['method'].choices = [
            c for c in self.fields['method'].choices
            if c[0] not in (Payment.Method.CREDIT_NOTE, Payment.Method.ONLINE, Payment.Method.CREDIT)
        ]

    def save(self, commit=True):
        payment = super().save(commit=False)
        payment.form_token = self.cleaned_data.get('form_token') or None
        if commit:
            payment.save()
        return payment

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if self.invoice is not None and amount > self.invoice.balance_due:
            raise forms.ValidationError(
                f"Amount exceeds the outstanding balance "
                f"({gbp(self.invoice.balance_due)}). Overpayments are not "
                "supported — record up to the balance, then add the rest as "
                "credit on the client's page."
            )
        return amount


class ClientCreditForm(forms.ModelForm):
    """Money from a client that is not for one invoice (invoicing.credit)."""

    class Meta:
        model = ClientCredit
        fields = ['date', 'amount', 'reference', 'notes']
        labels = {'date': 'Date paid'}
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'amount': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'reference': forms.TextInput(attrs={'class': 'form-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }


class CreditNoteForm(forms.Form):
    """Issue a credit note against an invoice (invoicing.services)."""

    date = forms.DateField(widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}))
    amount = forms.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
        widget=MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
    )
    reason = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        help_text="Printed on the credit note, for example \"Horse away 5 days in March\".",
    )

    def __init__(self, *args, invoice, **kwargs):
        super().__init__(*args, **kwargs)
        self.invoice = invoice

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount > self.invoice.balance_due:
            raise forms.ValidationError(
                f"A credit note cannot be more than the {gbp(self.invoice.balance_due)} "
                "still owed. Refund any money already paid outside the app."
            )
        return amount


class MonthlyInvoiceForm(forms.Form):
    """Form for generating monthly invoices."""

    MONTH_CHOICES = [
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December'),
    ]

    year = forms.IntegerField(
        min_value=2020,
        max_value=2100,
        widget=forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric'}),
    )
    month = forms.ChoiceField(
        choices=MONTH_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The month just ended, as the 1st-of-month task bills. The current
        # month was the default, so a click billed days not yet lived.
        today = timezone.localdate()
        last_month = today.replace(day=1) - timedelta(days=1)
        self.fields['year'].initial = last_month.year
        self.fields['month'].initial = last_month.month

    def clean(self):
        cleaned = super().clean()
        year, month = cleaned.get('year'), cleaned.get('month')
        if year and month:
            today = timezone.localdate()
            if (int(year), int(month)) > (today.year, today.month):
                raise forms.ValidationError(
                    "That month has not started yet. Choose this month or an earlier one."
                )
        return cleaned
