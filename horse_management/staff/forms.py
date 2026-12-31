from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone

from organisations.forms import UniqueInYardFormMixin
from organisations.people import members

from .models import EMERGENCY_FIELDS, Certificate, StaffMember

DATE_WIDGET = forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'})


class StaffMemberForm(UniqueInYardFormMixin, forms.ModelForm):
    """Add or change a member of staff.

    ``can_add_rider``: offer "Also a rider" (a new person, with Training on
    and Full on Training): the person is added to Training's riders too.
    """

    sites = forms.MultipleChoiceField(
        required=False, label='Works at', widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-checkbox'}),
    )
    also_rider = forms.BooleanField(
        required=False, label='Also a rider',
        widget=forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        help_text='Adds the person to the riders in Training.',
    )

    class Meta:
        model = StaffMember
        fields = [
            'name', 'job_title', 'phone', 'email', 'sites', 'start_date', 'end_date', 'user', 'photo',
            'emergency_name', 'emergency_phone', 'emergency_relationship', 'notes',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'autocomplete': 'off'}),
            'job_title': forms.TextInput(attrs={'class': 'form-input'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'type': 'tel', 'autocomplete': 'off'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'autocomplete': 'off'}),
            'start_date': DATE_WIDGET,
            'end_date': DATE_WIDGET,
            'user': forms.Select(attrs={'class': 'form-select'}),
            'photo': forms.ClearableFileInput(attrs={'class': 'form-input', 'accept': 'image/*'}),
            'emergency_name': forms.TextInput(attrs={'class': 'form-input', 'autocomplete': 'off'}),
            'emergency_phone': forms.TextInput(attrs={'class': 'form-input', 'type': 'tel', 'autocomplete': 'off'}),
            'emergency_relationship': forms.TextInput(attrs={'class': 'form-input', 'autocomplete': 'off'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
        }
        help_texts = {
            'user': 'Optional. Logins and what they can open are in Settings, Users.',
            'notes': 'No health information here.',
        }

    def __init__(self, *args, can_add_rider=False, **kwargs):
        super().__init__(*args, **kwargs)
        from core.dashboard.board import site_names

        names = site_names()
        for name in self.instance.sites or []:
            if name not in names:
                names.append(name)
        if names:
            self.fields['sites'].choices = [(name, name) for name in names]
            self.initial.setdefault('sites', list(self.instance.sites or []))
        else:
            # A yard with one site, or no locations yet: nothing to choose.
            del self.fields['sites']

        # Logins that are not staff in this yard yet. A person who is staff
        # in another yard can be staff here too.
        taken = StaffMember.objects.exclude(user__isnull=True)
        if self.instance.pk:
            taken = taken.exclude(pk=self.instance.pk)
        # A saved person keeps their login, also when it is switched off.
        logins = Q(is_active=True)
        if self.instance.pk:
            logins |= Q(pk=self.instance.user_id)
        self.fields['user'].queryset = members(
            get_user_model().objects.filter(logins).exclude(pk__in=taken.values('user_id'))
        ).order_by('first_name', 'username')
        self.fields['user'].empty_label = 'No login'

        if not can_add_rider or self.instance.pk:
            del self.fields['also_rider']
        if not self.instance.pk:
            # A new person has not left.
            del self.fields['end_date']

    def clean_end_date(self):
        end = self.cleaned_data.get('end_date')
        if end and end > timezone.localdate():
            raise forms.ValidationError('Enter the day the person left. It cannot be after today.')
        return end

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get('start_date'), cleaned.get('end_date')
        if start and end and end < start:
            self.add_error('end_date', 'The person cannot leave before they started.')
        return cleaned

    def save(self, commit=True):
        member = super().save(commit=False)
        member.sites = list(self.cleaned_data.get('sites') or [])
        left = bool(member.end_date)
        member.is_active = not left
        if left:
            # The emergency contact is not kept after the person leaves
            # (docs/DATA_RETENTION.md).
            for name in EMERGENCY_FIELDS:
                setattr(member, name, '')
        if commit:
            member.save()
            if left:
                member.history.update(**{name: '' for name in EMERGENCY_FIELDS})
        return member


class CertificateForm(forms.ModelForm):
    class Meta:
        model = Certificate
        fields = ['kind', 'title', 'number', 'expiry_date', 'file']
        widgets = {
            'kind': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-input'}),
            'number': forms.TextInput(attrs={'class': 'form-input', 'autocomplete': 'off'}),
            'expiry_date': DATE_WIDGET,
            'file': forms.ClearableFileInput(attrs={'class': 'form-input', 'accept': '.pdf,image/*'}),
        }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('kind') == Certificate.Kind.OTHER and not (cleaned.get('title') or '').strip():
            self.add_error('title', 'Enter the name of the certificate.')
        return cleaned


DAY_NAMES = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
USUAL_FIELDS = tuple(f'usual_{day}' for day in range(7))


class StaffHoursForm(forms.ModelForm):
    """Hourly or salary, the usual week, holiday and the 48-hour opt-out
    of one person (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S2; Full on
    Staff hours). No rate, NI number or bank details: they stay in Xero."""

    class Meta:
        model = StaffMember
        fields = [
            'pay_type', 'irregular_hours', 'holiday_allowance', 'leave_year_start',
            'opted_out_48h', 'opt_out_date', 'opt_out_file',
        ]
        widgets = {
            'pay_type': forms.Select(attrs={'class': 'form-select'}),
            'irregular_hours': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'holiday_allowance': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.5', 'inputmode': 'decimal'}),
            'leave_year_start': forms.Select(attrs={'class': 'form-select'}),
            'opted_out_48h': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'opt_out_date': DATE_WIDGET,
            'opt_out_file': forms.FileInput(attrs={'class': 'form-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The usual week first: the week sheet starts from it.
        usual = {}
        for day, name in enumerate(DAY_NAMES):
            value = self.instance.usual_for(day)
            usual[f'usual_{day}'] = forms.DecimalField(
                label=name, required=False, min_value=0, max_value=24, decimal_places=2,
                initial=value.normalize() if value is not None else None,
                widget=forms.NumberInput(attrs={
                    'class': 'form-input', 'step': '0.25', 'inputmode': 'decimal', 'placeholder': '0',
                }),
            )
        usual['usual_0'].help_text = 'Hours on a usual week. Empty: no work that day.'
        self.fields['pay_type'].choices = [('', 'Not given'), *StaffMember.PayType.choices]
        self.fields = {'pay_type': self.fields.pop('pay_type'), **usual, **self.fields}

    def clean(self):
        data = super().clean()
        if data.get('opted_out_48h') and not data.get('opt_out_date'):
            self.add_error('opt_out_date', 'Give the date the person signed the opt-out.')
        if data.get('opt_out_date') and data['opt_out_date'] > timezone.localdate():
            self.add_error('opt_out_date', 'The date cannot be in the future.')
        return data

    def save(self, commit=True):
        values = []
        for day in range(7):
            hours = self.cleaned_data.get(f'usual_{day}')
            values.append(f'{hours.normalize():f}' if hours else '')
        self.instance.usual_hours = values if any(values) else []
        return super().save(commit)
