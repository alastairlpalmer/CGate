"""
Forms for health app.
"""

from datetime import timedelta

from django import forms
from django.db import transaction
from django.db.models import Case, IntegerField, Q, When
from django.utils import timezone

from billing.forms import ServicePickerMixin
from core.forms import GroupMoveForm, MultipleFileField
from core.models import Horse, HorsePhoto
from core.widgets import MoneyInput
from pedigree.widgets import stallion_input
from .models import (
    BreedingRecord,
    Covering,
    FoalNote,
    PregnancyScan,
    FarrierVisit,
    HorseMeasurement,
    MedicalCondition,
    Treatment,
    Vaccination,
    VaccinationType,
    VetVisit,
    WormEggCount,
    WormingTreatment,
)


def hide_cost(form):
    """Take the cost (and the service prices) off a health record form.

    For a user without Full access to Charges: a cost above 0 creates a
    billable charge (health.views.sync_record_charge), so only someone who
    may add charges can set it, and a user who may not see charges does not
    see it. Without the field, a save leaves the record's cost as it was.
    """
    form.fields.pop('cost', None)
    picker = form.fields.get('service_item')
    if picker is not None:
        picker.hide_prices()
    return form


class OptionalCostMixin:
    """Make the cost field optional: blank or omitted means 0 (not billable)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cost'].required = False

    def clean_cost(self):
        from decimal import Decimal
        return self.cleaned_data.get('cost') or Decimal('0.00')


class ActiveHorseFormMixin:
    """Mixin to restrict horse/mare dropdown to active horses only.

    An existing record keeps its own horse in the list even after that
    horse has left: without it, every edit of a departed horse's record
    failed with "Select a valid choice", so its cost (and charge) could
    not be corrected.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('horse', 'mare'):
            if name not in self.fields:
                continue
            active = Q(is_active=True)
            current_id = getattr(self.instance, f'{name}_id', None) if self.instance.pk else None
            if current_id:
                active |= Q(pk=current_id)
            self.fields[name].queryset = Horse.objects.filter(active)
            self.fields[name].empty_label = 'Choose a mare…' if name == 'mare' else 'Choose a horse…'
        # Who comes first: the record is about this horse, so the pop-up
        # and the full page both ask for it before anything else (UX plan F1).
        self.order_fields([name for name in ('horse', 'mare') if name in self.fields])


class HorseOfTheFormMixin:
    """``_horse_id()``: the horse that the record of this form is about.
    For a box whose choices are records of that horse."""

    def _horse_id(self):
        """The horse that was sent, else the saved one, else the one the form opens with."""
        if self.is_bound:
            raw = self.data.get(self.add_prefix('horse'))
        elif self.instance.pk:
            raw = self.instance.horse_id
        else:
            raw = self.initial.get('horse')
        raw = getattr(raw, 'pk', raw)
        return int(raw) if str(raw or '').isdigit() else None


def quick_dates(spec, base):
    """Attributes for a date box whose date is weeks or months away.

    static/js/date_quick.js puts Yesterday, Today and Tomorrow under a
    date box. Those do not fit a next due date. With these attributes the
    box gets the buttons named in ``spec`` ("+6m +12m": "+6 months" and
    "+12 months"), counted from the date in the box named ``base`` (the
    day of the record), or from today when that box is empty
    (docs/MOBILE_APP_PLAN.md, C8).
    """
    return {'data-date-quick': spec, 'data-date-quick-from': base}


class VaccinationForm(ServicePickerMixin, OptionalCostMixin, ActiveHorseFormMixin, forms.ModelForm):
    service_category = 'vaccination'
    service_fill = (('vaccination_type', 'vaccination_type'),)

    class Meta:
        model = Vaccination
        fields = [
            'horse', 'vaccination_type', 'course_stage', 'date_given', 'next_due_date',
            'vet', 'batch_number', 'cost', 'notes'
        ]
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'vaccination_type': forms.Select(attrs={'class': 'form-select'}),
            'course_stage': forms.Select(attrs={'class': 'form-select'}),
            'date_given': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'next_due_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **quick_dates('+6m +12m', 'date_given')}),
            'vet': forms.Select(attrs={'class': 'form-select'}),
            'batch_number': forms.TextInput(attrs={'class': 'form-input'}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    # Free text for a vaccination that has no type yet. Saved as a new type
    # that repeats every 12 months (edit it in Settings to change that).
    new_type_name = forms.CharField(
        required=False,
        max_length=100,
        label='Or type a new vaccination',
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Tetanus'}),
        help_text='Leave both blank for Flu (every 12 months).',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Not required: blank means flu, or the name typed below it.
        self.fields['vaccination_type'].required = False
        self.fields['vaccination_type'].empty_label = '— Flu (every 12 months) —'
        self.fields['course_stage'].label = 'Course stage'
        self.fields['course_stage'].choices = [
            ('', '— Not part of a course —'),
            *Vaccination.CourseStage.choices,
        ]
        # Keep the free-text box directly under the type picker.
        fields = {}
        for name, field in self.fields.items():
            if name == 'new_type_name':
                continue
            fields[name] = field
            if name == 'vaccination_type':
                fields['new_type_name'] = self.fields['new_type_name']
        self.fields = fields
        # Allow blank so model.save() can auto-calculate from vaccination_type interval
        self.fields['next_due_date'].required = False
        # Active vets, and the vet that this record has: without that one, an
        # edit of anything else took the vet off the record.
        from billing.models import ServiceProvider
        vets = Q(is_active=True)
        if self.instance.pk and self.instance.vet_id:
            vets |= Q(pk=self.instance.vet_id)
        self.fields['vet'].queryset = ServiceProvider.objects.filter(vets, provider_type='vet')
        self.fields['vet'].empty_label = "Select vet..."
        # Deactivated vaccination types stay out of new records but remain
        # selectable on records that already use them.
        if 'vaccination_type' in self.fields:
            keep = Q(is_active=True)
            if self.instance.pk and self.instance.vaccination_type_id:
                keep |= Q(pk=self.instance.vaccination_type_id)
            self.fields['vaccination_type'].queryset = (
                self.fields['vaccination_type'].queryset.filter(keep)
            )

    def clean(self):
        cleaned_data = super().clean()
        # The picked type wins, then a typed name, then flu. A typed name
        # that matches an existing type reuses it instead of a duplicate.
        # A type that does not exist yet is made in save(), so a form that
        # fails validation leaves no new type behind.
        self._new_type_name = ''
        self._use_flu = False
        if not cleaned_data.get('vaccination_type'):
            name = (cleaned_data.get('new_type_name') or '').strip()
            if name:
                vax_type = (
                    VaccinationType.objects.filter(name__iexact=name)
                    .order_by('-is_active', 'pk').first()
                )
                if vax_type is None:
                    self._new_type_name = name
                else:
                    cleaned_data['vaccination_type'] = vax_type
                    self.instance.vaccination_type = vax_type
            else:
                self._use_flu = True
        date_given = cleaned_data.get('date_given')
        next_due = cleaned_data.get('next_due_date')
        if date_given and next_due and next_due <= date_given:
            self.add_error('next_due_date', "Next due date must be after the date given.")
        from django.utils import timezone
        if date_given and date_given > timezone.localdate():
            self.add_error(
                'date_given',
                "Date given cannot be in the future — a typo here silently "
                "delays the whole booster schedule.",
            )
        # Editing the date given or type without touching the stored due
        # date means the user wants it recalculated — clearing it lets
        # model.save() recompute from the (new) type interval, instead of
        # keeping a due date derived from the old values.
        if (
            self.instance.pk
            and ('date_given' in self.changed_data
                 or 'vaccination_type' in self.changed_data
                 or 'course_stage' in self.changed_data
                 or 'new_type_name' in self.changed_data)
            and 'next_due_date' not in self.changed_data
        ):
            cleaned_data['next_due_date'] = None
            self.instance.next_due_date = None
        return cleaned_data

    def save(self, commit=True):
        # A vaccination is joined only to a vet visit of its own horse
        # (health.visit_vaccinations). One that goes to another horse leaves
        # the visit of the first horse.
        visit = self.instance.vet_visit if self.instance.vet_visit_id else None
        if visit is not None and visit.horse_id != self.instance.horse_id:
            self.instance.vet_visit = None
        name = getattr(self, '_new_type_name', '')
        if getattr(self, '_use_flu', False):
            self.instance.vaccination_type = VaccinationType.default_flu()
        elif name:
            self.instance.vaccination_type = VaccinationType.objects.create(
                name=name, interval_months=12,
            )
        return super().save(commit=commit)


class FarrierProviderMixin:
    """The Farrier box lists active farriers only, not every provider.

    Before, it listed vets and physios too, so a vet could be saved as the
    farrier by mistake. A record that already has another provider keeps
    it in the list, so editing an old record does not lose it.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.db.models import Q

        from billing.models import ServiceProvider
        field = self.fields['service_provider']
        keep = Q(provider_type=ServiceProvider.ProviderType.FARRIER, is_active=True)
        current = getattr(self.instance, 'service_provider_id', None)
        if current:
            keep |= Q(pk=current)
        field.queryset = ServiceProvider.objects.filter(keep).order_by('name')
        field.label = 'Farrier'
        field.empty_label = 'Select farrier...'


class FarrierVisitForm(FarrierProviderMixin, ServicePickerMixin, ActiveHorseFormMixin, forms.ModelForm):
    service_category = 'farrier'
    service_fill = (('work_done', 'farrier_work'),)

    class Meta:
        model = FarrierVisit
        fields = [
            'horse', 'date', 'service_provider', 'work_done',
            'next_due_date', 'cost', 'notes'
        ]
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'service_provider': forms.Select(attrs={'class': 'form-select'}),
            'work_done': forms.Select(attrs={'class': 'form-select'}),
            'next_due_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **quick_dates('+6w +8w', 'date')}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def clean(self):
        cleaned_data = super().clean()
        visit_date = cleaned_data.get('date')
        next_due = cleaned_data.get('next_due_date')
        if visit_date and next_due and next_due <= visit_date:
            self.add_error('next_due_date', "Next due date must be after the visit date.")
        # Same rule as VaccinationForm: editing the visit date without
        # touching the due date means "recalculate it". FarrierVisit.save()
        # only fills next_due_date when empty, so the old value stayed
        # anchored to the old visit date and the horse showed due/overdue
        # on the wrong day.
        if (
            self.instance.pk
            and 'date' in self.changed_data
            and 'next_due_date' not in self.changed_data
        ):
            cleaned_data['next_due_date'] = None
            self.instance.next_due_date = None
        # A line of a visit the yard has paid the farrier for keeps its
        # cost. The payment is one yard cost for the visits of the month
        # (farrier_yard.record_payment); a new cost here would no longer
        # add up to it, and the statement would show the wrong amount paid.
        visit = self.instance.provider_visit if self.instance.pk else None
        if visit is not None and visit.paid_on and 'cost' in self.changed_data:
            from django.utils.formats import date_format
            self.add_error(
                'cost',
                f"The yard paid the farrier for this visit on {date_format(visit.paid_on, 'j M Y')}. "
                "The cost cannot change now.",
            )
        return cleaned_data


class VaccinationTypeForm(forms.ModelForm):
    class Meta:
        model = VaccinationType
        fields = ['name', 'interval_months', 'reminder_days_before', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'interval_months': forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric', 'min': '1'}),
            'reminder_days_before': forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric', 'min': '0'}),
            'description': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }

    def clean_interval_months(self):
        interval = self.cleaned_data['interval_months']
        if interval is not None and interval < 1:
            # interval 0 makes every record instantly overdue on creation.
            raise forms.ValidationError("Interval must be at least 1 month.")
        return interval


class WormingTreatmentForm(HorseOfTheFormMixin, ServicePickerMixin, OptionalCostMixin, ActiveHorseFormMixin, forms.ModelForm):
    service_category = 'worming'
    service_fill = (('product_name', 'name'),)

    class Meta:
        model = WormingTreatment
        fields = [
            'horse', 'date', 'product_name', 'egg_count', 'active_ingredient',
            'dose', 'administered_by', 'next_due_date', 'cost', 'notes'
        ]
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'product_name': forms.TextInput(attrs={'class': 'form-input'}),
            'egg_count': forms.Select(attrs={'class': 'form-select'}),
            'active_ingredient': forms.TextInput(attrs={'class': 'form-input'}),
            'dose': forms.TextInput(attrs={'class': 'form-input'}),
            'administered_by': forms.TextInput(attrs={'class': 'form-input'}),
            'next_due_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **quick_dates('+3m +6m', 'date')}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._set_egg_counts()

    def _set_egg_counts(self):
        """The box "For an egg count": the recent egg counts of this horse
        (health.egg_worming). With no horse yet, or a horse with no recent
        count, there is nothing to choose and the box is not there."""
        from .egg_worming import count_label, counts_to_choose

        field = self.fields['egg_count']
        field.queryset = counts_to_choose(self._horse_id(), keep=self.instance.egg_count_id)
        if not field.queryset.exists():
            del self.fields['egg_count']
            return
        field.empty_label = 'Not for an egg count'
        field.label_from_instance = count_label
        field.error_messages['invalid_choice'] = 'Choose an egg count of this horse.'
        field.help_text = 'The egg count that showed that the horse needs this dose.'

    def clean(self):
        cleaned_data = super().clean()
        dose_date = cleaned_data.get('date')
        next_due = cleaned_data.get('next_due_date')
        if dose_date and next_due and next_due <= dose_date:
            self.add_error('next_due_date', "Next due date must be after the dose date.")
        count = cleaned_data.get('egg_count')
        if count and dose_date and count.date > dose_date:
            self.add_error(
                'egg_count',
                'This egg count is after the date of the dose. Choose an egg count from before the dose, '
                'or "Not for an egg count".',
            )
        # Same rule as FarrierVisitForm: a corrected dose date with the due
        # date left alone means "recalculate it". WormingTreatment.save()
        # only fills an empty due date, so the old one stayed anchored to
        # the old dose and the horse showed due on the wrong day.
        if (
            self.instance.pk
            and 'date' in self.changed_data
            and 'next_due_date' not in self.changed_data
        ):
            cleaned_data['next_due_date'] = None
            self.instance.next_due_date = None
        return cleaned_data

    def save(self, commit=True):
        from .egg_worming import keeps_its_count

        # A dose is joined only to an egg count of its own horse that is
        # not after it. The box checks what a person chooses; this is for a
        # saved dose that goes to another horse or another date while the
        # box is not in the form.
        if not keeps_its_count(self.instance):
            self.instance.egg_count = None
        return super().save(commit=commit)


class WormEggCountForm(ServicePickerMixin, OptionalCostMixin, ActiveHorseFormMixin, forms.ModelForm):
    service_category = 'egg_count'

    class Meta:
        model = WormEggCount
        fields = ['horse', 'date', 'count', 'lab_name', 'sample_type', 'cost', 'notes']
        help_texts = {'count': WormEggCount.LEVEL_KEY}
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'count': forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric'}),
            'lab_name': forms.TextInput(attrs={'class': 'form-input'}),
            'sample_type': forms.Select(attrs={'class': 'form-select'}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def save(self, commit=True):
        count = super().save(commit=commit)
        if commit and count.pk:
            from .egg_worming import drop_doses_that_do_not_fit

            # A count that goes to another horse, or to a date after a
            # dose: that dose is not for this count now.
            drop_doses_that_do_not_fit(count)
        return count


class ConditionKindMixin:
    """The kind of a condition is a choice with a default. A form that
    sends no kind (a page drawn before the kind existed, a script) records
    Other, and is not refused."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['kind'].required = False

    def clean_kind(self):
        return self.cleaned_data.get('kind') or MedicalCondition.Kind.OTHER


class MedicalConditionForm(ConditionKindMixin, ActiveHorseFormMixin, forms.ModelForm):
    class Meta:
        model = MedicalCondition
        fields = ['horse', 'name', 'kind', 'body_part', 'diagnosed_date', 'status', 'notes']
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'kind': forms.Select(attrs={'class': 'form-select'}),
            'body_part': forms.Select(attrs={'class': 'form-select'}),
            'diagnosed_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    @transaction.atomic
    def save(self, commit=True):
        condition = super().save(commit=commit)
        if commit and condition.pk:
            # A vet visit and a treatment are joined only to a condition of
            # their own horse (health.injury_visits, health.treatments). When
            # the condition goes to another horse, those of the first horse
            # leave it.
            for model in (VetVisit, Treatment):
                model.objects.filter(condition=condition).exclude(horse_id=condition.horse_id).update(condition=None)
            # Its own photos go with it, as the photos of a vet visit do
            # (health.visit_photos): they are of the correct horse. A photo
            # in Recently Deleted also, so that it comes back to that horse.
            HorsePhoto.all_objects.filter(condition_link__condition=condition).exclude(
                horse_id=condition.horse_id).update(horse_id=condition.horse_id)
        return condition


class MeasurementForm(ActiveHorseFormMixin, forms.ModelForm):
    """Weight, height, body condition and girth on one day. Height is typed
    in hands (16.2), as on the horse's own form."""

    height = forms.CharField(
        label='Height (hh)', required=False, max_length=10,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. 16.2', 'inputmode': 'decimal'}),
        help_text='In hands: 16.2 means 16 hands and 2 inches.',
    )

    class Meta:
        model = HorseMeasurement
        fields = ['horse', 'date', 'weight_kg', 'height', 'body_condition', 'girth_cm', 'notes']
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'weight_kg': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.5', 'inputmode': 'decimal'}),
            'body_condition': forms.Select(attrs={'class': 'form-select'}),
            'girth_cm': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.5', 'inputmode': 'decimal'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }
        help_texts = {
            'weight_kg': 'From a weighbridge or a weight tape.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.height_inches:
            from core.identity import format_height
            self.initial['height'] = format_height(self.instance.height_inches).replace(' hh', '')
        self.fields['body_condition'].choices = [('', '---------')] + [
            (value, label) for value, label in HorseMeasurement.BODY_CONDITION_CHOICES]

    def clean_height(self):
        from django.core.exceptions import ValidationError

        from core.identity import parse_height
        try:
            return parse_height(self.cleaned_data.get('height'))
        except ValidationError as e:
            raise forms.ValidationError(e.messages)

    def clean_date(self):
        day = self.cleaned_data['date']
        if day and day > timezone.localdate():
            raise forms.ValidationError('A measurement cannot be in the future.')
        return day

    def clean(self):
        data = super().clean()
        if not any(data.get(f) not in (None, '') for f in ('weight_kg', 'height', 'body_condition', 'girth_cm')):
            raise forms.ValidationError('Enter at least one of weight, height, body condition or girth.')
        return data

    def save(self, commit=True):
        self.instance.height_inches = self.cleaned_data.get('height')
        return super().save(commit=commit)


# The choice in "For an injury or condition" that makes a new condition
# with the visit (docs/INJURY_CARE_PLAN.md, 2.3).
NEW_CONDITION = 'new'
NEW_CONDITION_LABEL = 'New injury or condition…'


class _ConditionsAndNew(forms.models.ModelChoiceIterator):
    """The conditions of the horse, then "New injury or condition…"."""

    def __iter__(self):
        yield from super().__iter__()
        yield (NEW_CONDITION, NEW_CONDITION_LABEL)

    def __len__(self):
        return super().__len__() + 1


class ConditionChoiceField(forms.ModelChoiceField):
    """A condition of the horse, or ``NEW_CONDITION``: the form then makes
    the condition from its "new" boxes."""

    iterator = _ConditionsAndNew

    def to_python(self, value):
        if value == NEW_CONDITION:
            return NEW_CONDITION
        return super().to_python(value)

    def validate(self, value):
        if value == NEW_CONDITION:
            return
        super().validate(value)


class VetVisitForm(HorseOfTheFormMixin, ServicePickerMixin, ActiveHorseFormMixin, forms.ModelForm):
    service_category = 'vet'
    service_fill = (('reason', 'name'),)

    # Always there: the conditions of the horse, and a new one
    # (docs/INJURY_CARE_PLAN.md, 2.3). ``_set_conditions`` gives the choices.
    condition = ConditionChoiceField(
        queryset=MedicalCondition.objects.none(), required=False, label='For an injury or condition',
        widget=forms.Select(attrs={'class': 'form-select', 'x-model': 'cond'}),
    )
    # The new condition, when "New injury or condition…" is chosen. Not
    # fields of the visit: ``save`` makes the condition from them.
    new_condition_name = forms.CharField(
        required=False, max_length=200, label='What is it?',
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'For example: cut, tendon strain, foot abscess'}),
    )
    new_condition_kind = forms.ChoiceField(
        required=False, label='Kind', initial=MedicalCondition.Kind.INJURY,
        choices=[
            (MedicalCondition.Kind.INJURY, 'Injury'),
            (MedicalCondition.Kind.ILLNESS, 'Illness'),
            (MedicalCondition.Kind.OTHER, 'Other condition'),
        ],
        widget=forms.RadioSelect,
    )
    new_condition_body_part = forms.ChoiceField(
        required=False, label='Part of the body',
        choices=[('', 'Not set')] + list(MedicalCondition.BodyPart.choices),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text='Near is the left side of the horse. Off is the right side.',
    )

    class Meta:
        model = VetVisit
        fields = [
            'horse', 'date', 'vet', 'reason', 'coggins_reason', 'dental_notes', 'condition',
            'diagnosis', 'treatment', 'follow_up_date', 'cost', 'notes'
        ]
        labels = {
            'coggins_reason': 'Reason for the Coggins test',
            'dental_notes': 'Dental notes',
        }
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'vet': forms.Select(attrs={'class': 'form-select'}),
            'reason': forms.TextInput(attrs={'class': 'form-input'}),
            'coggins_reason': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2, 'placeholder': 'For example: export, sale, a show'}),
            'dental_notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'For example: hooks rasped, wolf teeth, next check'}),
            'condition': forms.Select(attrs={'class': 'form-select'}),
            'diagnosis': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
            'treatment': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
            'follow_up_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **quick_dates('+1w +2w', 'date')}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    # The vet's vaccinations at this visit (health.visit_vaccinations). Not
    # fields of the visit: the view makes a vaccination record for each
    # type that is ticked, after it saves the visit.
    vaccinated = forms.BooleanField(
        required=False, label='The vet vaccinated the horse',
        widget=forms.CheckboxInput(attrs={'class': 'form-checkbox', 'x-model': 'vaccinated'}),
    )
    # Which dose of the course the vet gave. It sets the next due date of
    # each vaccination (Vaccination.CourseStage).
    vaccination_dose = forms.ChoiceField(
        required=False, label='Which dose?', widget=forms.RadioSelect,
        choices=[
            (Vaccination.CourseStage.BOOSTER, 'Annual booster (12 months)'),
            (Vaccination.CourseStage.BOOSTER_6M, '6 month booster'),
            (Vaccination.CourseStage.PRIMARY_1, 'Primary course 1 (V1)'),
            (Vaccination.CourseStage.PRIMARY_2, 'V2 (21-60 days after V1)'),
            (Vaccination.CourseStage.FIRST_BOOSTER, 'V3 (120-180 days after V2)'),
        ],
    )
    # Only when the yard has more than one vaccine in its list (flu,
    # tetanus): with one, that one is given, and with none, flu.
    vaccination_types = forms.ModelMultipleChoiceField(
        queryset=VaccinationType.objects.none(), required=False, label='Which vaccines?',
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-checkbox'}),
    )
    # "What did the vet do?": a tick for each check or test. The reason of
    # the visit is made from the ticks and the Reason box (``_clean_checks``).
    checks = forms.MultipleChoiceField(
        required=False, label='What did the vet do?', choices=VetVisit.CHECKS,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-checkbox'}),
    )
    # Photos of the visit (health.visit_photos). Not a field of the visit:
    # the view saves each file after it saves the visit, and each file is
    # checked by itself there, so one bad file does not stop the visit.
    images = MultipleFileField(required=False, label='Photos')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The condition that ``save`` made: the view tells the person.
        self.new_condition = None
        self._new_condition = False
        self._set_vet()
        self._set_conditions()
        self._set_vaccinations()
        self._set_checks()
        self._set_supplies()
        # A visit for an injury needs no reason: the name of the injury is
        # the reason (``clean``).
        self.fields['reason'].required = False
        self.fields['reason'].label = 'Other reason'
        self.fields['reason'].help_text = (
            'Leave this empty when a tick above or an injury or condition below says why the vet came.')

    def _set_checks(self):
        """The ticks of a saved visit. The Reason box shows only what the
        person typed: the names of the ticks are not typed twice."""
        visit = self.instance
        if not (visit.pk and visit.checks):
            return
        self.initial.setdefault('checks', list(visit.checks))
        names = ', '.join(visit.check_labels)
        reason = visit.reason or ''
        if reason == names:
            self.initial['reason'] = ''
        elif names and reason.startswith(names + ', '):
            self.initial['reason'] = reason[len(names) + 2:]

    def _set_supplies(self):
        """A number box for each item of bandaging and dressings
        (``VetVisit.SUPPLIES``). The costs come later."""
        used = self.instance.supplies or {}
        for key, label in VetVisit.SUPPLIES:
            self.fields[f'supply_{key}'] = forms.IntegerField(
                required=False, min_value=0, max_value=999, label=label, initial=used.get(key) or None,
                widget=forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric', 'min': 0, 'placeholder': '0'}),
            )

    def checks_ticked(self):
        """The keys of the ticked checks, as the form shows them now."""
        return [str(value) for value in (self['checks'].value() or [])]

    def supply_fields(self):
        """The number boxes of the bandaging and dressings, for the template."""
        return [self[f'supply_{key}'] for key, _label in VetVisit.SUPPLIES]

    def _set_vet(self):
        """The Vet box has the providers of the yard but the farriers: a
        dentist or a physio can be the one who came. The vets come first in
        it. Before, the list was in the order of the kind of provider, and
        a farrier came before the vet."""
        field = self.fields['vet']
        field.empty_label = 'Select vet...'
        # A farrier is never the one at a vet visit. A visit that has one
        # from before keeps it.
        keep = ~Q(provider_type='farrier')
        if self.instance.pk and self.instance.vet_id:
            keep |= Q(pk=self.instance.vet_id)
        field.queryset = field.queryset.filter(keep).order_by(
            Case(When(provider_type='vet', then=0), default=1, output_field=IntegerField()), 'name',
        )

    def _set_vaccinations(self):
        """The vaccines a person can tick, when the yard has more than one."""
        from .visit_vaccinations import types_to_give

        types = types_to_give()
        if types.count() < 2:
            # One vaccine or none: nothing to choose (``vaccines_given``).
            del self.fields['vaccination_types']
            return
        self.fields['vaccination_types'].queryset = types

    def vaccines_given(self):
        """The vaccines to record for a valid form: the ticked ones, else
        the one vaccine of the yard, else flu."""
        from .visit_vaccinations import types_to_give

        if not self.cleaned_data.get('vaccinated'):
            return []
        if 'vaccination_types' in self.fields:
            return list(self.cleaned_data.get('vaccination_types') or [])
        only = types_to_give().first()
        return [only or VaccinationType.default_flu()]

    def _set_conditions(self):
        """The box "For an injury or condition": the conditions of this
        horse (health.injury_visits), and "New injury or condition…". The
        box is always there: a horse with no condition, or no horse yet,
        can still get a new one (docs/INJURY_CARE_PLAN.md, 2.3)."""
        from .injury_visits import condition_label, conditions_of

        field = self.fields['condition']
        field.queryset = conditions_of(self._horse_id())
        field.empty_label = 'Not for an injury or condition'
        field.label_from_instance = condition_label
        field.error_messages['invalid_choice'] = 'Choose an injury or condition of this horse.'
        field.help_text = 'The injury shows this visit, with its photos.'

    def clean(self):
        cleaned_data = super().clean()
        visit_date = cleaned_data.get('date')
        follow_up = cleaned_data.get('follow_up_date')
        if visit_date and follow_up and follow_up <= visit_date:
            self.add_error('follow_up_date', "Follow-up date must be after the visit date.")
        if not cleaned_data.get('vaccinated'):
            # The boxes are hidden then: a tick left in them is not a vaccination.
            cleaned_data['vaccination_types'] = []
            cleaned_data['vaccination_dose'] = ''
        else:
            if 'vaccination_types' in self.fields and not cleaned_data.get('vaccination_types'):
                self.add_error('vaccination_types', 'Tick each vaccine that the vet gave.')
            if not cleaned_data.get('vaccination_dose'):
                self.add_error('vaccination_dose', 'Choose which dose the vet gave.')
            if visit_date and visit_date > timezone.localdate():
                # The same rule as the vaccination form: a date after today
                # moves the next due date, and the reminders with it.
                self.add_error('date', 'A vaccination cannot have a date after today. Record the vaccination when the vet has given it.')
        self._clean_checks(cleaned_data)
        self._clean_new_condition(cleaned_data)
        self._clean_reason(cleaned_data)
        return cleaned_data

    def _clean_checks(self, cleaned_data):
        """The ticks become the start of the reason: "Coggins (EIA), EVA",
        then what the person typed. The notes of a check that is not ticked
        are hidden, so they are not kept."""
        ticked = set(cleaned_data.get('checks') or [])
        checks = [key for key, _label in VetVisit.CHECKS if key in ticked]
        cleaned_data['checks'] = checks
        if 'coggins' not in ticked:
            cleaned_data['coggins_reason'] = ''
        if 'dental' not in ticked:
            cleaned_data['dental_notes'] = ''
        if not checks:
            return
        labels = [label for key, label in VetVisit.CHECKS if key in ticked]
        typed = (cleaned_data.get('reason') or '').strip()
        cleaned_data['reason'] = ', '.join(labels + ([typed] if typed else []))[:500]

    def _post_clean(self):
        super()._post_clean()
        # Not fields of the model form: set on the visit here, so each save
        # (and the view's save) keeps them.
        if hasattr(self, 'cleaned_data'):
            self.instance.checks = self.cleaned_data.get('checks') or []
            self.instance.supplies = {
                key: self.cleaned_data[f'supply_{key}']
                for key, _label in VetVisit.SUPPLIES
                if self.cleaned_data.get(f'supply_{key}')
            }
            if 'follow_up_date' in self.changed_data:
                # A new follow-up date is due again, also after Clear.
                self.instance.follow_up_cleared = False

    def _clean_new_condition(self, cleaned_data):
        """"New injury or condition…": its name is needed. The choice
        becomes empty here, so the model never sees it; ``save`` makes the
        condition and joins the visit to it."""
        self._new_condition = cleaned_data.get('condition') == NEW_CONDITION
        if not self._new_condition:
            # The boxes are hidden then: values left in them are not a condition.
            cleaned_data['new_condition_name'] = ''
            return
        cleaned_data['condition'] = None
        name = ' '.join((cleaned_data.get('new_condition_name') or '').split())
        cleaned_data['new_condition_name'] = name
        if not name:
            self.add_error('new_condition_name', 'Say what the injury or condition is.')

    def _clean_reason(self, cleaned_data):
        """A visit for an injury or condition can have no reason: the name
        of the injury is the reason. A visit for nothing needs one."""
        from .injury_visits import reason_for

        if (cleaned_data.get('reason') or '').strip():
            return
        condition = cleaned_data.get('condition')
        if condition is not None:
            cleaned_data['reason'] = reason_for(condition)
        elif self._new_condition and cleaned_data.get('new_condition_name'):
            cleaned_data['reason'] = reason_for(self._unsaved_condition(cleaned_data))
        elif not self._new_condition:
            self.add_error('reason', 'Tick what the vet did, say why the vet came, or choose an injury or condition.')

    def _unsaved_condition(self, cleaned_data):
        """The new condition, not saved: for its name and its reason."""
        day = cleaned_data.get('date') or timezone.localdate()
        return MedicalCondition(
            horse=cleaned_data.get('horse'), name=cleaned_data['new_condition_name'],
            kind=cleaned_data.get('new_condition_kind') or MedicalCondition.Kind.INJURY,
            body_part=cleaned_data.get('new_condition_body_part') or '',
            # An injury cannot have a date after today: a visit booked for a
            # later day is for an injury of today.
            diagnosed_date=min(day, timezone.localdate()),
            status=MedicalCondition.Status.ACTIVE,
        )

    def save(self, commit=True):
        """With "New injury or condition…": the condition and the visit in
        one save. A fault in one saves neither."""
        if not getattr(self, '_new_condition', False) or not commit:
            return super().save(commit=commit)
        with transaction.atomic():
            condition = self._unsaved_condition(self.cleaned_data)
            condition.horse = self.instance.horse
            condition.save()
            self.instance.condition = condition
            self.new_condition = condition
            return super().save(commit=commit)


# ─── Bulk Forms (no horse field) ──────────────────────────────────────

class BulkDateChecksMixin:
    """The date checks of the single-horse forms (pre-launch review: the
    bulk forms skipped them, so one typo went on every selected horse).

    ``date_field`` is the day of the work; ``next_field`` the next one.
    """

    date_field = 'date'
    next_field = 'next_due_date'
    next_message = 'Next due date must be after the visit date.'
    no_future = False

    def clean(self):
        from django.utils import timezone

        cleaned_data = super().clean()
        when = cleaned_data.get(self.date_field)
        following = cleaned_data.get(self.next_field)
        if when and following and following <= when:
            self.add_error(self.next_field, self.next_message)
        if self.no_future and when and when > timezone.localdate():
            self.add_error(self.date_field, 'This date cannot be in the future.')
        return cleaned_data


class BulkVaccinationForm(BulkDateChecksMixin, ServicePickerMixin, OptionalCostMixin, forms.ModelForm):
    date_field = 'date_given'
    next_message = 'Next due date must be after the date given.'
    no_future = True
    service_category = 'vaccination'
    service_fill = (('vaccination_type', 'vaccination_type'),)

    class Meta:
        model = Vaccination
        fields = ['vaccination_type', 'date_given', 'next_due_date', 'vet', 'batch_number', 'cost', 'notes']
        labels = {'cost': 'Cost per horse (£)'}
        help_texts = {'cost': 'Charged in full to each selected horse’s owner.'}
        widgets = {
            'vaccination_type': forms.Select(attrs={'class': 'form-select'}),
            'date_given': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'next_due_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **quick_dates('+6m +12m', 'date_given')}),
            'vet': forms.Select(attrs={'class': 'form-select'}),
            'batch_number': forms.TextInput(attrs={'class': 'form-input'}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['next_due_date'].required = False
        from billing.models import ServiceProvider
        self.fields['vet'].queryset = ServiceProvider.objects.filter(
            provider_type='vet', is_active=True
        )
        self.fields['vet'].empty_label = "Select vet..."


class BulkFarrierVisitForm(BulkDateChecksMixin, FarrierProviderMixin, ServicePickerMixin, forms.ModelForm):
    service_category = 'farrier'
    service_fill = (('work_done', 'farrier_work'),)

    class Meta:
        model = FarrierVisit
        fields = ['date', 'service_provider', 'work_done', 'next_due_date', 'cost', 'notes']
        # The bulk action creates one record — and one charge — per selected
        # horse, so an ambiguous "Cost" label invites entering the whole
        # visit's total and billing it N times over.
        labels = {'cost': 'Cost per horse (£)'}
        help_texts = {'cost': 'Charged in full to each selected horse’s owner.'}
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'service_provider': forms.Select(attrs={'class': 'form-select'}),
            'work_done': forms.Select(attrs={'class': 'form-select'}),
            'next_due_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **quick_dates('+6w +8w', 'date')}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }


class BulkWormingTreatmentForm(ServicePickerMixin, OptionalCostMixin, forms.ModelForm):
    service_category = 'worming'
    service_fill = (('product_name', 'name'),)

    class Meta:
        model = WormingTreatment
        fields = ['date', 'product_name', 'active_ingredient', 'dose', 'administered_by', 'cost', 'notes']
        labels = {'cost': 'Cost per horse (£)'}
        help_texts = {'cost': 'Charged in full to each selected horse’s owner.'}
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'product_name': forms.TextInput(attrs={'class': 'form-input'}),
            'active_ingredient': forms.TextInput(attrs={'class': 'form-input'}),
            'dose': forms.TextInput(attrs={'class': 'form-input'}),
            'administered_by': forms.TextInput(attrs={'class': 'form-input'}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }


class BulkWormEggCountForm(ServicePickerMixin, OptionalCostMixin, forms.ModelForm):
    service_category = 'egg_count'

    class Meta:
        model = WormEggCount
        fields = ['date', 'count', 'lab_name', 'sample_type', 'cost', 'notes']
        labels = {'cost': 'Cost per horse (£)'}
        help_texts = {
            'count': WormEggCount.LEVEL_KEY,
            'cost': 'Charged in full to each selected horse’s owner.',
        }
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'count': forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric'}),
            'lab_name': forms.TextInput(attrs={'class': 'form-input'}),
            'sample_type': forms.Select(attrs={'class': 'form-select'}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }


class BulkVetVisitForm(BulkDateChecksMixin, ServicePickerMixin, forms.ModelForm):
    next_field = 'follow_up_date'
    next_message = 'Follow-up date must be after the visit date.'
    service_category = 'vet'
    service_fill = (('reason', 'name'),)

    class Meta:
        model = VetVisit
        fields = ['date', 'vet', 'reason', 'diagnosis', 'treatment', 'follow_up_date', 'cost', 'notes']
        # See BulkFarrierVisitForm: one charge per selected horse.
        labels = {'cost': 'Cost per horse (£)'}
        help_texts = {'cost': 'Charged in full to each selected horse’s owner.'}
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'vet': forms.Select(attrs={'class': 'form-select'}),
            'reason': forms.TextInput(attrs={'class': 'form-input'}),
            'diagnosis': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
            'treatment': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
            'follow_up_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **quick_dates('+1w +2w', 'date')}),
            'cost': MoneyInput(attrs={'class': 'form-input', 'step': '0.01', 'inputmode': 'decimal'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }


# ─── Bulk Departure Forms ────────────────────────────────────────────

class BulkExpectedDepartureForm(forms.Form):
    date = forms.DateField(
        label='Expected Departure Date',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
    )


class BulkActualDepartureForm(forms.Form):
    date = forms.DateField(
        label='Departure Date',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
    )


class BulkMoveForm(GroupMoveForm):
    """Bulk action: move the selected horses to a new location. The form
    is core.forms.GroupMoveForm; "Move horses" on a location uses it too."""


class BulkRestoreForm(forms.Form):
    """Bulk action: undo departures logged by mistake.

    No inputs — each selected horse's most recent stay is re-opened exactly
    as it was; the confirmation text in the modal is the whole UI.
    """


class BulkMedicalConditionForm(ConditionKindMixin, forms.ModelForm):
    class Meta:
        model = MedicalCondition
        fields = ['name', 'kind', 'body_part', 'diagnosed_date', 'status', 'notes']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'kind': forms.Select(attrs={'class': 'form-select'}),
            'body_part': forms.Select(attrs={'class': 'form-select'}),
            'diagnosed_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        }


class BreedingRecordForm(ActiveHorseFormMixin, forms.ModelForm):
    class Meta:
        model = BreedingRecord
        fields = [
            'mare', 'stallion_name', 'date_covered', 'status',
            'date_scanned_14_days', 'date_scanned_heartbeat', 'date_foal_due',
            'foal', 'foal_dob', 'foal_sex', 'foal_colour', 'foal_microchip',
            'foaling_notes',
        ]
        labels = {
            'date_scanned_14_days': '14-day scan',
            'date_scanned_heartbeat': 'Heartbeat scan',
            'date_foal_due': 'Foal due',
            'foal': 'Foal (existing record)',
            'foal_dob': 'Foal date of birth',
        }
        help_texts = {
            'date_covered': 'The latest covering. Foal due is worked out as 340 days '
                            'from it unless you type a due date.',
            'foal': 'Only foals are listed. Use "Record foaling" to create the '
                    'foal and link it in one step.',
        }
        widgets = {
            'mare': forms.Select(attrs={'class': 'form-select'}),
            'stallion_name': stallion_input(attrs={'class': 'form-input'}),
            'date_covered': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'date_scanned_14_days': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'date_scanned_heartbeat': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'date_foal_due': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'foal': forms.Select(attrs={'class': 'form-select'}),
            'foal_dob': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'foal_sex': forms.Select(attrs={'class': 'form-select'}),
            'foal_colour': forms.Select(attrs={'class': 'form-select'}),
            'foal_microchip': forms.TextInput(attrs={'class': 'form-input'}),
            'foaling_notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The mare picker lists mares only (the model says so too, but the
        # ActiveHorseFormMixin reset the queryset to every active horse). A
        # saved record keeps its mare, also after she has left.
        mares = Q(is_active=True, sex=Horse.Sex.MARE)
        if self.instance.pk:
            mares |= Q(pk=self.instance.mare_id)
        self.fields['mare'].queryset = Horse.objects.filter(mares).order_by('name')
        # The foal picker used to list every horse on the yard; a foal is
        # a colt/filly, a horse with a dam on record, or the one already
        # linked here.
        current_foal = getattr(self.instance, 'foal_id', None)
        foal_q = Q(sex__in=(Horse.Sex.COLT, Horse.Sex.FILLY)) | Q(dam__isnull=False)
        if current_foal:
            foal_q |= Q(pk=current_foal)
        # A foal already linked to another breeding record is not offered:
        # one foal on two records made the foal page pick one at random.
        self.fields['foal'].queryset = Horse.objects.filter(foal_q).exclude(
            Q(birth_record__isnull=False) & ~Q(birth_record=self.instance.pk or 0)
        ).distinct().order_by('-date_of_birth', 'name')
        self.fields['foal'].required = False
        # With several coverings the date follows the latest covering (see
        # BreedingRecord.sync_from_coverings): typed here, it moved no
        # covering and the next covering change put it back. Change the
        # coverings instead.
        if self.instance.pk and self.instance.coverings.count() > 1:
            self.fields['date_covered'].disabled = True
            self.fields['date_covered'].help_text = (
                'This record has several coverings: the date is the latest one. '
                'Add or remove a covering to change it.'
            )

    def clean(self):
        cleaned_data = super().clean()
        date_covered = cleaned_data.get('date_covered')
        date_foal_due = cleaned_data.get('date_foal_due')
        # Auto-calculate foal due date if not provided
        if date_covered and not date_foal_due:
            cleaned_data['date_foal_due'] = date_covered + timedelta(days=340)
        # A due date typed in this form that is not 340 days from covering
        # is kept as is; a blank or matching one follows the latest
        # covering. Only a change to the due date field counts: the edit
        # form sends the stored date back, so comparing it with the new
        # covering date marked every corrected covering as 'typed in' and
        # the due date (and its reminders) stayed on the old covering.
        if date_covered and 'date_foal_due' in self.changed_data:
            auto_due = date_covered + timedelta(days=BreedingRecord.GESTATION_DAYS)
            self.instance.due_date_is_manual = bool(date_foal_due) and date_foal_due != auto_due
        mare = cleaned_data.get('mare')
        foal = cleaned_data.get('foal')
        status = cleaned_data.get('status')
        if mare and status in BreedingRecord.ACTIVE_STATUSES:
            open_elsewhere = BreedingRecord.objects.filter(
                mare=mare, status__in=BreedingRecord.ACTIVE_STATUSES,
            ).exclude(pk=self.instance.pk)
            if open_elsewhere.exists():
                # Two open records meant two sets of reminders and two
                # foaling-watch rows, while the mare page showed one.
                self.add_error(
                    'mare',
                    f'{mare.name} already has an open breeding record. Add a covering '
                    'to it, or close it first.',
                )
        if mare and foal and foal.pk == mare.pk:
            self.add_error('foal', 'The foal cannot be the mare herself.')
        foal_dob = cleaned_data.get('foal_dob')
        if date_covered and foal_dob and foal_dob < date_covered:
            self.add_error('foal_dob', 'The foal cannot be born before the mare was covered.')
        if status == BreedingRecord.Status.BORN and not (foal or foal_dob):
            self.add_error(
                'status',
                'Add the foal\'s date of birth (or use Record foaling) before marking this as Born.',
            )
        return cleaned_data


class FoalingForm(forms.Form):
    """Record a foaling on an open breeding record.

    Creates the foal's horse record (linked to the mare as dam, the stallion
    as sire, and the mare's owners as owners) and closes the breeding record
    as Born. Pick an existing horse instead when the foal was already added.
    """

    foal_dob = forms.DateField(
        label='Date of birth',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
    )
    foal_name = forms.CharField(
        label='Foal name', max_length=200, required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Vivian 2026 foal'}),
    )
    foal_sex = forms.ChoiceField(
        label='Sex', choices=BreedingRecord.FoalSex.choices,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    foal_colour = forms.ChoiceField(
        label='Colour', required=False,
        choices=[('', '— not yet known —')] + list(BreedingRecord.FoalColour.choices),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    foal_microchip = forms.CharField(
        label='Microchip', max_length=100, required=False,
        widget=forms.TextInput(attrs={'class': 'form-input'}),
    )
    existing_foal = forms.ModelChoiceField(
        label='Or link a horse already on the system', required=False,
        queryset=Horse.objects.none(), empty_label='— create a new horse record —',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    foaling_notes = forms.CharField(
        label='Foaling notes', required=False,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3,
                                     'placeholder': 'Foaling ease, time of birth, vet attendance…'}),
    )

    # Yard and billing: what happens on the board and the invoice from the
    # date of birth. Both default to "no change" so a back-dated foaling on
    # an old record never rewrites placement history by accident.
    mare_rate_type = forms.ModelChoiceField(
        label="Mare's rate from foaling", required=False, queryset=None,
        empty_label='Keep the current rate',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    place_foal = forms.BooleanField(
        label='Place the foal with the mare on the yard board', required=False,
    )
    foal_rate_type = forms.ModelChoiceField(
        label="Foal's rate", required=False, queryset=None,
        empty_label='— choose a rate —',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, *args, record, **kwargs):
        super().__init__(*args, **kwargs)
        self.record = record
        # Horses that could be this foal: colts/fillies (or anything with a
        # dam on record) not already linked to another breeding record.
        self.fields['existing_foal'].queryset = Horse.objects.filter(
            Q(sex__in=(Horse.Sex.COLT, Horse.Sex.FILLY)) | Q(dam=record.mare_id),
        ).exclude(pk=record.mare_id).filter(birth_record__isnull=True).order_by('-date_of_birth', 'name')
        from core.models import RateType
        rates = RateType.objects.filter(is_active=True).order_by('name')
        self.fields['mare_rate_type'].queryset = rates
        self.fields['foal_rate_type'].queryset = rates
        self.mare_placement = record.mare.current_placement
        if not self.mare_placement:
            # Nothing on the board to switch or place beside.
            self.fields['mare_rate_type'].disabled = True
            self.fields['place_foal'].disabled = True
            self.fields['foal_rate_type'].disabled = True

    @property
    def suggested_mare_rate(self):
        """A rate whose name mentions the mare and foal together, if the
        yard has one; else any rate that mentions a foal."""
        rates = self.fields['mare_rate_type'].queryset
        return (
            rates.filter(name__icontains='mare', name__regex=r'(?i)foal').first()
            or rates.filter(name__icontains='foal').first()
        )

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('existing_foal') and not (cleaned.get('foal_name') or '').strip():
            self.add_error('foal_name', 'Give the foal a name, or pick an existing horse record.')
        if cleaned.get('place_foal') and not cleaned.get('foal_rate_type'):
            self.add_error('foal_rate_type', 'Pick the rate the foal is charged at.')
        if (cleaned.get('mare_rate_type') or cleaned.get('place_foal')) and self.mare_placement \
                and cleaned.get('foal_dob') and cleaned['foal_dob'] <= self.mare_placement.start_date:
            self.add_error(
                'foal_dob',
                f"The mare's current placement started {self.mare_placement.start_date:%d %b %Y}; "
                "a rate change or foal placement must start after that. Leave both "
                "unset to record the foaling only.",
            )
        return cleaned

    def clean_foal_dob(self):
        dob = self.cleaned_data['foal_dob']
        if self.record.date_covered and dob < self.record.date_covered:
            raise forms.ValidationError('The foal cannot be born before the mare was covered.')
        if dob > timezone.localdate():
            raise forms.ValidationError('The date of birth cannot be in the future.')
        return dob



class ScanResultForm(forms.Form):
    """Record a pregnancy scan on an open breeding record.

    In foal (or twins) confirms the pregnancy. Not in foal closes the record
    as Barren on the 14-day scan (add a covering to try again) or Lost on a
    later scan. Any date back to the covering is accepted, so old seasons
    can be reconciled.
    """

    SCAN_14 = PregnancyScan.ScanType.DAY_14
    SCAN_HEARTBEAT = PregnancyScan.ScanType.HEARTBEAT

    scan_type = forms.ChoiceField(
        label='Scan', choices=PregnancyScan.ScanType.choices,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    scan_date = forms.DateField(
        label='Scan date',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
    )
    result = forms.ChoiceField(
        label='Result', choices=PregnancyScan.Result.choices, widget=forms.RadioSelect,
    )
    vet = forms.ModelChoiceField(
        label='Vet', required=False, queryset=None, empty_label='— not recorded —',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    notes = forms.CharField(
        label='Notes', required=False,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2,
                                     'placeholder': 'Twin check, anything to remember…'}),
    )

    def __init__(self, *args, record, **kwargs):
        super().__init__(*args, **kwargs)
        self.record = record
        from billing.models import ServiceProvider
        self.fields['vet'].queryset = ServiceProvider.objects.filter(
            provider_type='vet', is_active=True,
        ).order_by('name')

    def clean_scan_date(self):
        scan_date = self.cleaned_data['scan_date']
        if self.record.date_covered and scan_date < self.record.first_covering_date:
            raise forms.ValidationError('The scan cannot be before the mare was first covered.')
        if scan_date > timezone.localdate():
            raise forms.ValidationError('The scan date cannot be in the future.')
        return scan_date


class CoveringForm(forms.Form):
    """Add a covering to a breeding record (first, repeat, or re-cover)."""

    date = forms.DateField(
        label='Date covered',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
    )
    method = forms.ChoiceField(
        label='Method', required=False, choices=Covering.Method.choices,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    stallion_name = forms.CharField(
        label='Stallion', max_length=200, required=False,
        widget=stallion_input(attrs={'class': 'form-input'}),
        help_text="Leave as is unless a different stallion was used",
    )
    vet = forms.ModelChoiceField(
        label='Vet / technician', required=False, queryset=None, empty_label='— not recorded —',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    notes = forms.CharField(
        label='Notes', required=False,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
    )

    def __init__(self, *args, record, **kwargs):
        super().__init__(*args, **kwargs)
        self.record = record
        from billing.models import ServiceProvider
        self.fields['vet'].queryset = ServiceProvider.objects.filter(
            provider_type='vet', is_active=True,
        ).order_by('name')

    def clean_date(self):
        covered = self.cleaned_data['date']
        if covered > timezone.localdate():
            raise forms.ValidationError('The covering date cannot be in the future.')
        if self.record.coverings.filter(date=covered).exists():
            raise forms.ValidationError('A covering on this date is already recorded.')
        return covered


class FoalDetailsForm(forms.Form):
    """Edit the foal's birth details in one place: the breeding record and
    the foal's horse record are kept in step."""

    foal_name = forms.CharField(
        label='Name', max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-input'}),
    )
    foal_dob = forms.DateField(
        label='Date foaled',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
    )
    foal_sex = forms.ChoiceField(
        label='Sex', choices=BreedingRecord.FoalSex.choices,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    foal_colour = forms.ChoiceField(
        label='Colour', required=False,
        choices=[('', '— not yet known —')] + list(BreedingRecord.FoalColour.choices),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    foal_microchip = forms.CharField(
        label='Microchip', max_length=100, required=False,
        widget=forms.TextInput(attrs={'class': 'form-input'}),
    )
    foaling_notes = forms.CharField(
        label='Foaling notes', required=False,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
        help_text='How the foaling went: ease, time, vet attendance, placenta passed.',
    )

    def __init__(self, *args, record, **kwargs):
        super().__init__(*args, **kwargs)
        self.record = record

    def clean_foal_dob(self):
        dob = self.cleaned_data['foal_dob']
        if self.record.date_covered and dob < self.record.date_covered:
            raise forms.ValidationError('The foal cannot be born before the mare was covered.')
        if dob > timezone.localdate():
            raise forms.ValidationError('The date cannot be in the future.')
        if self.record.weaned_date and dob > self.record.weaned_date:
            raise forms.ValidationError('The foal was weaned before this date; fix the weaning date first.')
        return dob


class WeaningForm(forms.Form):
    """Wean the foal: the date, and optionally where the foal goes and
    what the mare and foal are charged at afterwards."""

    weaned_date = forms.DateField(
        label='Weaning date',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
    )
    foal_location = forms.ModelChoiceField(
        label='Move the foal to', required=False, queryset=None,
        empty_label='— choose a location —',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    foal_rate_type = forms.ModelChoiceField(
        label="Foal's rate from weaning", required=False, queryset=None,
        empty_label='Keep the current rate',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    mare_rate_type = forms.ModelChoiceField(
        label="Mare's rate from weaning", required=False, queryset=None,
        empty_label='Keep the current rate',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    weaning_notes = forms.CharField(
        label='Notes', required=False,
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2,
                                     'placeholder': 'Method, how the foal settled, anything to watch…'}),
    )

    def __init__(self, *args, record, **kwargs):
        super().__init__(*args, **kwargs)
        self.record = record
        from core.models import Location, RateType
        rates = RateType.objects.filter(is_active=True).order_by('name')
        self.fields['foal_rate_type'].queryset = rates
        self.fields['mare_rate_type'].queryset = rates
        self.fields['foal_location'].queryset = Location.objects.filter(is_archived=False).order_by('site', 'name')
        self.foal = record.foal
        self.foal_placement = self.foal.current_placement if self.foal else None
        self.mare_placement = record.mare.current_placement
        # A foal with no stay yet can still be placed at weaning: it then
        # needs a rate, so the field stays open (disabled, the rate posted
        # was ignored and "Pick the rate" could never be met).
        if not self.foal:
            self.fields['foal_rate_type'].disabled = True
        if not self.mare_placement:
            self.fields['mare_rate_type'].disabled = True

    @property
    def suggested_mare_rate(self):
        """A rate that does not mention a foal, for the mare on her own."""
        return self.fields['mare_rate_type'].queryset.exclude(name__icontains='foal').first()

    def clean_weaned_date(self):
        day = self.cleaned_data['weaned_date']
        if self.record.foal_dob and day < self.record.foal_dob:
            raise forms.ValidationError('Weaning cannot be before the foal was born.')
        if day > timezone.localdate():
            raise forms.ValidationError('The date cannot be in the future.')
        return day

    def clean(self):
        cleaned = super().clean()
        day = cleaned.get('weaned_date')
        if not day:
            return cleaned
        if cleaned.get('foal_location') and not self.foal:
            self.add_error('foal_location', 'The foal has no horse record to move. Link one first.')
        if (cleaned.get('foal_location') or cleaned.get('foal_rate_type')) and self.foal_placement \
                and day <= self.foal_placement.start_date:
            self.add_error(
                'weaned_date',
                f"The foal's current placement started {self.foal_placement.start_date:%d %b %Y}; "
                "a move or rate change must be after that.",
            )
        if cleaned.get('foal_location') and not self.foal_placement and not cleaned.get('foal_rate_type'):
            self.add_error('foal_rate_type', 'Pick the rate for the foal at its new location.')
        if cleaned.get('mare_rate_type') and self.mare_placement and day <= self.mare_placement.start_date:
            self.add_error(
                'weaned_date',
                f"The mare's current placement started {self.mare_placement.start_date:%d %b %Y}; "
                "a rate change must be after that.",
            )
        return cleaned


class FoalNoteForm(forms.ModelForm):
    class Meta:
        model = FoalNote
        fields = ['date', 'note']
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input !mt-0 text-sm', 'type': 'date'}),
            'note': forms.TextInput(attrs={'class': 'form-input !mt-0 text-sm',
                                           'placeholder': 'Nursing well, turned out with the mare…'}),
        }

    def clean_date(self):
        day = self.cleaned_data['date']
        if day > timezone.localdate():
            raise forms.ValidationError('The date cannot be in the future.')
        return day
