"""
Forms for billing app.
"""

import json
from decimal import Decimal

from django import forms
from django.db import transaction
from django.db.models import Q

from core.forms import owners_for_picker
from core.images import heic_to_jpeg
from core.models import Horse, prime_current_owners
from core.widgets import MoneyInput
from organisations.forms import UniqueInYardFormMixin
from organisations.people import members

from .models import ChargeRequest, ExtraCharge, FeedOut, FeedStock, FeedType, ServiceItem, ServiceProvider, YardCost

# ─── Services directory picker ────────────────────────────────────────
#
# Every record form that can bill an owner gets a "Service" select as its
# first field. Each option carries the item's price and the record fields
# it fills (data-price / data-fill); static/js/service_picker.js copies
# them into the form on change, locks the cost behind an "Override price"
# button, and unlocks everything for "Other". The server repeats the fill
# in clean() so a form posted without JavaScript still prices correctly.

SERVICE_OTHER = 'other'


class ServicePickerSelect(forms.Select):
    """Select whose options carry the service item's price and fill values."""

    def __init__(self, attrs=None, choices=()):
        super().__init__(attrs, choices)
        self.items_by_pk = {}
        self.fill = ()
        self.show_prices = True

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex=subindex, attrs=attrs)
        item = self.items_by_pk.get(str(value))
        if item is not None:
            if self.show_prices:
                option['attrs']['data-price'] = str(item.price)
            option['attrs']['data-fill'] = json.dumps(_js_fill_values(item, self.fill))
        return option


def _js_fill_values(item, fill):
    """{form_field: value} for the browser — model instances become pks."""
    values = {}
    for form_field, attr in fill:
        value = item.fill_value(attr)
        if value is None:
            continue
        values[form_field] = getattr(value, 'pk', value)
    return values


class ServicePickerField(forms.ChoiceField):
    """Choose a priced service (or "Other") — cleans to a ServiceItem or None.

    Built per form instance so the option list always reflects the current
    directory. ``category`` limits the list (a str, or a tuple to offer
    several categories as option groups; None offers every active item).
    """

    def __init__(self, *, category=None, fill=(), **kwargs):
        kwargs.setdefault('required', False)
        kwargs.setdefault('label', 'Service')
        widget = ServicePickerSelect(attrs={'class': 'form-select', 'data-service-picker': ''})
        super().__init__(choices=(), widget=widget, **kwargs)
        self.widget.fill = tuple(fill)
        self.category = category
        self.load_items(category)

    @property
    def nothing_to_choose(self):
        """True when the list has no service: "Other" is all there is.
        The pop-up sheet then leaves the box out (PopupFormMixin)."""
        return not self.widget.items_by_pk

    def hide_prices(self):
        """Offer the services by name only, for a user who may not see money."""
        self.widget.show_prices = False
        self.load_items(self.category)

    def load_items(self, category):
        # Staff forms offer the yard's directory only, never a visiting
        # professional's own price list.
        queryset = ServiceItem.objects.yard().filter(is_active=True)
        if isinstance(category, str):
            queryset = queryset.filter(category=category)
        elif category:
            queryset = queryset.filter(category__in=category)
        items = list(queryset)
        self.widget.items_by_pk = {str(item.pk): item for item in items}

        def option(item):
            if not self.widget.show_prices:
                return (str(item.pk), item.name)
            return (str(item.pk), f"{item.name} — {item.price_label}")

        choices = [('', 'Choose a service…')]
        if isinstance(category, str) or not items:
            choices += [option(item) for item in items]
        else:
            labels = dict(ServiceItem.Category.choices)
            groups = {}
            for item in items:
                groups.setdefault(item.category, []).append(option(item))
            choices += [(labels.get(cat, cat), opts) for cat, opts in groups.items()]
        choices.append((SERVICE_OTHER, 'Other (enter details manually)'))
        self.choices = choices

    def clean(self, value):
        value = super().clean(value)
        if not value or value == SERVICE_OTHER:
            return None
        return self.widget.items_by_pk[str(value)]


class ServicePickerMixin:
    """Add the services picker to a record form and apply the chosen item.

    Subclasses set ``service_category`` (which items to offer),
    ``service_fill`` — ``((form_field, item_attr), …)`` copied onto the
    record when the form field is blank — and ``service_cost_field`` (the
    money field the price goes into, ``cost`` by default).

    Only blank fields are filled: a chosen service never overwrites a
    price or detail the user typed, which is what makes "override" work.
    """

    service_category = None
    service_fill = ()
    service_cost_field = 'cost'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        picker = ServicePickerField(category=self.service_category, fill=self.service_fill)
        cost_field = self.fields.get(self.service_cost_field)
        if cost_field is not None:
            cost_field.widget.attrs.setdefault('data-service-cost', '')
        # The picker comes straight after the horse, which the record is
        # about (UX plan F1), and before everything the service fills in:
        # choose the service, then only touch what differs.
        lead = {name: self.fields[name] for name in ('horse', 'mare') if name in self.fields}
        rest = {name: field for name, field in self.fields.items() if name not in lead}
        self.fields = {**lead, 'service_item': picker, **rest}

    def clean(self):
        cleaned_data = super().clean()
        item = cleaned_data.get('service_item')
        if item is None:
            return cleaned_data
        cost_name = self.service_cost_field
        if cost_name in self.fields:
            raw_cost = (self.data.get(self.add_prefix(cost_name)) or '').strip()
            if not raw_cost:
                cleaned_data[cost_name] = item.price
                self.errors.pop(cost_name, None)
        for form_field, attr in self.service_fill:
            if form_field not in self.fields:
                continue
            value = item.fill_value(attr)
            if value is None:
                continue
            if form_field in self.errors:
                # A required field left blank because the service was meant
                # to supply it (no JavaScript): supply it now.
                if (self.data.get(self.add_prefix(form_field)) or '').strip():
                    continue
                self.errors.pop(form_field, None)
                cleaned_data[form_field] = value
            elif not cleaned_data.get(form_field):
                cleaned_data[form_field] = value
        return cleaned_data


class ServiceItemForm(forms.ModelForm):
    class Meta:
        model = ServiceItem
        fields = ['name', 'category', 'price', 'farrier_work', 'vaccination_type', 'sort_order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Wormer - Equimax'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'price': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0'}),
            'farrier_work': forms.Select(attrs={'class': 'form-select'}),
            'vaccination_type': forms.Select(attrs={'class': 'form-select'}),
            'sort_order': forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric', 'min': '0'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }
        labels = {'price': 'Price (£)', 'sort_order': 'Sort order'}
        help_texts = {'sort_order': 'Lower numbers list first within the category.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from health.models import VaccinationType
        # A saved service keeps its type, also when the type is not active now.
        types = Q(is_active=True)
        if self.instance.pk and self.instance.vaccination_type_id:
            types |= Q(pk=self.instance.vaccination_type_id)
        self.fields['vaccination_type'].queryset = VaccinationType.objects.filter(types)
        self.fields['vaccination_type'].required = False
        self.fields['vaccination_type'].empty_label = '— Not needed (Flu, every 12 months) —'
        self.fields['vaccination_type'].help_text = (
            "Vaccination items only. Optional: leave it blank and the record "
            "is filed as Flu (every 12 months), or pick or type another type "
            "on the record."
        )

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get('category')
        # The extra fields only mean something for their own category.
        if category != ServiceItem.Category.FARRIER:
            cleaned_data['farrier_work'] = ''
        if category != ServiceItem.Category.VACCINATION:
            cleaned_data['vaccination_type'] = None
        return cleaned_data


class ExtraChargeForm(ServicePickerMixin, forms.ModelForm):
    service_fill = (('description', 'name'), ('charge_type', 'charge_type'))
    service_cost_field = 'amount'

    class Meta:
        model = ExtraCharge
        fields = [
            'horse', 'owner', 'service_provider', 'charge_type',
            'date', 'description', 'amount', 'split_by_ownership',
            'receipt_image', 'notes'
        ]
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'owner': forms.Select(attrs={'class': 'form-select'}),
            'service_provider': forms.Select(attrs={'class': 'form-select'}),
            'charge_type': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'description': forms.TextInput(attrs={'class': 'form-input'}),
            'amount': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'split_by_ownership': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'receipt_image': forms.FileInput(attrs={'class': 'form-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Archived owners leave every picker; a charge already billed to
        # one keeps that owner in its own list so it can still be edited.
        self.fields['owner'].queryset = owners_for_picker(self.instance.owner_id)
        # A charge here is billing only. The record forms (vaccination,
        # farrier, worming, egg count, vet visit) also bill, and they keep
        # the health history and the next due date as well.
        self.fields['service_item'].help_text = (
            "Billing only. For a vaccination, farrier visit, worming, egg "
            "count or vet visit, use that record's own button: it keeps the "
            "health record and the next due date, and bills the owner too."
        )

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        with transaction.atomic():
            charge = super().save(commit=False)
            if charge.pk and 'horse' in self.changed_data:
                # The payers kept at a change of owners are the owners of
                # the horse it was for (ChargePayer).
                charge.payers.all().delete()
            if {'horse', 'owner'} & set(self.changed_data):
                charge.bill_named_owner()
            charge.save()
        return charge

    def clean_receipt_image(self):
        return heic_to_jpeg(self.cleaned_data.get('receipt_image'))


class ChargeRequestForm(ServicePickerMixin, forms.ModelForm):
    """Request a charge for one horse (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C1).

    For a person with "Request charges" and not Full on Charges. The price
    list comes first, so the amount is the Office's price unless the person
    types another. The owner is the horse's current owner; the approver can
    change it.
    """

    service_fill = (('description', 'name'), ('charge_type', 'charge_type'))
    service_cost_field = 'amount'

    class Meta:
        model = ChargeRequest
        fields = ['horse', 'charge_type', 'date', 'description', 'amount', 'receipt_image', 'notes']
        labels = {'charge_type': 'Type', 'receipt_image': 'Receipt image'}
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'charge_type': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'description': forms.TextInput(attrs={'class': 'form-input'}),
            'amount': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0.01'}),
            'receipt_image': forms.FileInput(attrs={'class': 'form-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['horse'].queryset = Horse.objects.filter(is_active=True).order_by('name')
        self.fields['service_item'].help_text = (
            "Pick a service from the price list to fill in the type, description and amount."
        )

    def clean_horse(self):
        horse = self.cleaned_data.get('horse')
        if horse is not None and horse.current_owner is None:
            raise forms.ValidationError("This horse has no current owner to bill.")
        return horse

    def clean_receipt_image(self):
        return heic_to_jpeg(self.cleaned_data.get('receipt_image'))


class MultiHorseChargeForm(ExtraChargeForm):
    """Add Charge page: tick one or more horses, one charge per horse.

    "Bill To" is optional here. Blank bills each horse's current owner
    (the bulk-charge rule); a chosen owner pays for every ticked horse.
    The view saves the charges (see ``save_charges``), not ``save()``.
    """

    horses = forms.ModelMultipleChoiceField(
        queryset=Horse.objects.filter(is_active=True),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-checkbox rounded'}),
        error_messages={'required': 'Tick at least one horse.'},
    )

    class Meta(ExtraChargeForm.Meta):
        fields = [f for f in ExtraChargeForm.Meta.fields if f != 'horse']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Horses first, then the service picker (UX plan F1).
        self.fields = {'horses': self.fields.pop('horses'), **self.fields}
        owner = self.fields['owner']
        owner.required = False
        owner.empty_label = "Each horse's current owner"
        self.fields['amount'].label = 'Amount per horse'

    def clean(self):
        cleaned_data = super().clean()
        horses = list(cleaned_data.get('horses') or [])
        if horses and not cleaned_data.get('owner'):
            prime_current_owners(horses)
            no_owner = [h.name for h in horses if not h.current_owner]
            if no_owner:
                self.add_error('owner', (
                    f"No current owner to bill for: {', '.join(no_owner)}. "
                    "Choose who pays in Bill To, or untick those horses."
                ))
        cleaned_data['horses'] = horses
        return cleaned_data

    def save_charges(self):
        """Create one charge per ticked horse and return them."""
        owner = self.cleaned_data.get('owner')
        charges = []
        with transaction.atomic():
            for horse in self.cleaned_data['horses']:
                charge = self.save(commit=False)
                charge.pk = None
                charge._state.adding = True
                charge.horse = horse
                charge.owner = owner or horse.current_owner
                charge.split_by_ownership = self.cleaned_data.get('split_by_ownership', False)
                charge.bill_named_owner()
                charge.save()
                charges.append(charge)
        return charges


class BulkChargeForm(ServicePickerMixin, forms.ModelForm):
    """One charge per selected horse (transport, worm test, anything priced).

    Rendered by the bulk-actions sheet; health.views.bulk_health_apply bills
    each horse's current owner, so there is no horse or owner field here.
    """

    service_fill = (('description', 'name'), ('charge_type', 'charge_type'))
    service_cost_field = 'amount'

    class Meta:
        model = ExtraCharge
        fields = ['date', 'charge_type', 'description', 'amount', 'service_provider', 'notes']
        labels = {'amount': 'Amount per horse (£)'}
        help_texts = {'amount': 'Charged in full to each selected horse’s owner.'}
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'charge_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.TextInput(attrs={'class': 'form-input'}),
            'amount': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0'}),
            'service_provider': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].required = False

    def clean_amount(self):
        # Blank means "use the service price" (filled in by the mixin); with
        # no service chosen a charge still needs a real amount.
        return self.cleaned_data.get('amount')

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('amount') is None and 'amount' not in self.errors:
            self.add_error('amount', 'Enter an amount, or choose a service with a set price.')
        return cleaned_data


class YardCostForm(forms.ModelForm):
    class Meta:
        model = YardCost
        fields = [
            'category', 'date', 'supplier', 'description',
            'amount', 'vat_amount', 'is_recurring', 'recurrence_interval', 'recurrence_end_date',
            'receipt_image', 'notes', 'staff',
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'staff': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'supplier': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Local Hay Merchant'}),
            'description': forms.TextInput(attrs={'class': 'form-input'}),
            'amount': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'vat_amount': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            # x-model: the box and the Recurrence fields stay in step,
            # whether the box or its label is clicked.
            'is_recurring': forms.CheckboxInput(attrs={'class': 'form-checkbox', 'x-model': 'isRecurring'}),
            'recurrence_interval': forms.Select(attrs={'class': 'form-select'}),
            'recurrence_end_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'receipt_image': forms.FileInput(attrs={'class': 'form-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def __init__(self, *args, show_staff=False, **kwargs):
        super().__init__(*args, **kwargs)
        # "Paid to": only for Full on Staff hours and pay. Without it the
        # link is not in the form, so a save keeps it as it is.
        if not show_staff:
            del self.fields['staff']
            return
        from staff.models import StaffMember
        current = self.instance.staff_id if self.instance.pk else None
        people = StaffMember.objects.filter(Q(is_active=True) | Q(pk=current)).order_by('name')
        if not people.exists():
            del self.fields['staff']
            return
        self.fields['staff'].queryset = people
        self.fields['staff'].empty_label = 'Nobody'
        self.fields['staff'].help_text = 'For a Staff/Wages cost: the person paid. It shows on their page.'

    def clean_receipt_image(self):
        return heic_to_jpeg(self.cleaned_data.get('receipt_image'))

    def clean(self):
        data = super().clean()
        if data.get('staff') and data.get('category') != YardCost.CostCategory.STAFF:
            self.add_error('staff', 'Only a Staff/Wages cost can have a person. Change the category, or choose Nobody.')
        if data.get('is_recurring'):
            if not data.get('recurrence_interval'):
                self.add_error('recurrence_interval', 'Choose how often the cost repeats.')
            end, start = data.get('recurrence_end_date'), data.get('date')
            if end and start and end < start:
                self.add_error('recurrence_end_date', 'The end date cannot be before the date of the cost.')
        return data


class FeedTypeForm(forms.ModelForm):
    """A yard's feed type (Settings, Feed Types)."""

    class Meta:
        model = FeedType
        fields = ['name', 'cost_category', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Straw, Shavings, Chaff'}),
            'cost_category': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }
        help_texts = {
            'cost_category': 'Where the cost of a delivery goes in Costs.',
            'is_active': 'A type that is not in use is not in the lists of the feed forms. Its records stay.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk is None:
            # A new type is in use. The add page has no "In use" box, and
            # a box that is not sent reads as off.
            del self.fields['is_active']

    def clean_name(self):
        name = ' '.join((self.cleaned_data.get('name') or '').split())
        if not name:
            raise forms.ValidationError('Enter a name.')
        # The model's rule is for the yard, and the form has no yard field,
        # so Django does not check it: this check does.
        others = FeedType.objects.filter(name__iexact=name)
        if self.instance.pk:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise forms.ValidationError('Your yard has a feed type with this name.')
        return name


def limit_feed_types(form):
    """Only the yard's types in use, and the record's own type if it was removed."""
    field = form.fields.get('feed_type')
    if field is None:
        return
    FeedType.ensure_defaults()
    current = getattr(form.instance, 'feed_type_id', None)
    field.queryset = FeedType.objects.filter(Q(is_active=True) | Q(pk=current)).order_by('name')
    field.empty_label = 'Select a feed type'


class FeedOutForm(forms.ModelForm):
    class Meta:
        model = FeedOut
        fields = ['date', 'feed_type', 'quantity_numeric', 'unit', 'quantity', 'total_cost', 'is_recharged', 'notes']
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'feed_type': forms.Select(attrs={'class': 'form-select'}),
            'quantity_numeric': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'placeholder': 'e.g. 3'}),
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Description (e.g. 2 round bales)'}),
            'total_cost': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'placeholder': 'Auto-calculated if left blank'}),
            # x-model keeps the template's recharge panel in step with the box
            # itself, not only with a click on its label.
            'is_recharged': forms.CheckboxInput(attrs={'class': 'form-checkbox', 'x-model': 'isRecharged'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['total_cost'].required = False
        limit_feed_types(self)


    def clean_quantity_numeric(self):
        # A negative feed-out made a negative auto-cost (a 500 on the
        # cost rule) or put stock back on the dashboard.
        quantity = self.cleaned_data.get('quantity_numeric')
        if quantity is not None and quantity <= 0:
            raise forms.ValidationError('Enter a quantity above 0, or leave it blank.')
        return quantity

class FeedStockForm(forms.ModelForm):
    class Meta:
        model = FeedStock
        fields = ['site', 'feed_type', 'date', 'quantity', 'unit', 'entry_type', 'supplier', 'cost', 'notes']
        widgets = {
            'site': forms.Select(attrs={'class': 'form-select'}),
            'feed_type': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'entry_type': forms.Select(attrs={'class': 'form-select'}),
            'supplier': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Local Hay Merchant'}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from core.models import Location
        # Sites that still have a field in use — nothing new is booked
        # against a site whose fields are all archived.
        sites = Location.objects.active().values_list(
            'site', flat=True
        ).distinct().order_by('site')
        self.fields['site'].widget = forms.Select(
            attrs={'class': 'form-select'},
            choices=[('', '---------')] + [(s, s) for s in sites],
        )
        # The adjust page has no cost field: a required cost meant it could
        # never save (and showed no error).
        self.fields['cost'].required = False
        limit_feed_types(self)

    def clean_cost(self):
        return self.cleaned_data.get('cost') or Decimal('0.00')

    def clean(self):
        cleaned = super().clean()
        quantity = cleaned.get('quantity')
        entry_type = cleaned.get('entry_type')
        if quantity is None:
            return cleaned
        if quantity == 0:
            self.add_error('quantity', 'Enter a quantity other than 0.')
        elif entry_type == FeedStock.EntryType.WASTE:
            # Waste always reduces stock, whichever form logs it.
            cleaned['quantity'] = -abs(quantity)
        elif entry_type == FeedStock.EntryType.DELIVERY and quantity < 0:
            self.add_error('quantity', 'A delivery adds stock: enter a positive quantity.')
        return cleaned


class ServiceProviderForm(UniqueInYardFormMixin, forms.ModelForm):
    """A provider, and (for a farrier) the login that opens their own page.

    The login list offers only Farrier-role logins (docs/FARRIER_PAGE_PLAN.md)
    that no other provider has, so a staff account can never be linked by
    mistake and two providers never share one login.
    """

    class Meta:
        model = ServiceProvider
        fields = ['name', 'provider_type', 'phone', 'email', 'address', 'notes', 'is_active', 'user']
        labels = {'user': 'Farrier page login'}
        help_texts = {
            'user': "The login this farrier uses for their phone page. Leave it empty: the login is "
                    "made the first time the farrier picks their name from the yard QR code. "
                    "The visit summary goes to the email above.",
        }
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'provider_type': forms.Select(attrs={'class': 'form-select'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'type': 'tel', 'autocomplete': 'tel'}),
            'email': forms.EmailInput(attrs={'class': 'form-input'}),
            'address': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'user': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.contrib.auth import get_user_model

        from core.permissions import is_provider_only
        from organisations.roles import remember_roles

        taken = ServiceProvider.objects.exclude(user__isnull=True)
        if self.instance.pk:
            taken = taken.exclude(pk=self.instance.pk)
        candidates = remember_roles(
            members(get_user_model().objects.filter(is_active=True))
            .exclude(pk__in=taken.values('user_id'))
            .order_by('username')
        )
        allowed = [u.pk for u in candidates if is_provider_only(u)]
        self.fields['user'].queryset = get_user_model().objects.filter(pk__in=allowed).order_by('username')
        self.fields['user'].required = False
        self.fields['user'].empty_label = 'No login (the yard records this provider\'s work)'


class ChargeRequestApproveForm(forms.Form):
    """Approve a charge request (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C2).

    The approver chooses who pays: the owner (a charge is made) or the yard
    (no charge; optionally a yard cost). The approver can change the amount
    and the owner first. Both start as the request has them.
    """

    BILL = 'bill'
    ABSORB = 'absorb'

    outcome = forms.ChoiceField(
        label='Who pays',
        choices=[(BILL, 'Bill the owner'), (ABSORB, 'The yard pays (no charge to the owner)')],
        initial=BILL, widget=forms.RadioSelect,
    )
    amount = forms.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
        widget=MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0.01'}),
    )
    owner = forms.ModelChoiceField(
        queryset=None, label='Bill to (owner)', required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    add_yard_cost = forms.BooleanField(
        required=False, label="Add it to the yard's costs",
        widget=forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        help_text="Tick it when the yard paid someone for it, for example the vet.",
    )
    note = forms.CharField(
        required=False, max_length=500,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        help_text="Optional. The person who asked sees it.",
    )

    def __init__(self, *args, charge_request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['owner'].queryset = owners_for_picker(charge_request.owner_id if charge_request else None)
        self.fields['owner'].help_text = (
            "Keep the owner to bill the horse's owners by their shares. "
            "Choose another owner to bill all of it to that owner."
        )
        if charge_request is not None and charge_request.feed_out_id is not None:
            # The feed-out is a yard cost already: a second one counts it twice.
            del self.fields['add_yard_cost']

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('outcome') == self.BILL and not cleaned.get('owner'):
            self.add_error('owner', "Choose the owner to bill.")
        return cleaned


class ChargeRequestRefuseForm(forms.Form):
    """Refuse a charge request, with the reason the requester sees."""

    reason = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
        help_text="The person who asked sees this in My charge requests.",
    )
