from datetime import timedelta

from django import forms
from django.core.files.base import ContentFile
from django.core.validators import FileExtensionValidator
from django.utils import timezone

from core.models import Horse, HorsePhoto, validate_file_size
from core.uploads import validate_file_content

from .models import VOICE_EXTENSIONS, OwnerUpdate, RaceEntry, validate_voice_note

PHOTO_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp', 'heic', 'heif']
# The photos the edit form offers: the horse's own, from this many days back.
PHOTO_DAYS = 60
MAX_PHOTOS = 6

TEXTAREA = {'class': 'form-textarea'}


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultiplePhotoField(forms.FileField):
    """Several photos at once (a phone's camera roll)."""

    widget = MultipleFileInput

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('required', False)
        kwargs.setdefault('validators', [
            FileExtensionValidator(PHOTO_EXTENSIONS), validate_file_size, validate_file_content])
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else ([data] if data else [])
        if len(files) > MAX_PHOTOS:
            raise forms.ValidationError(f'Add {MAX_PHOTOS} photos at most.')
        return [super(MultiplePhotoField, self).clean(f, initial) for f in files]


def voice_field():
    return forms.FileField(
        required=False, label='Voice note',
        validators=[FileExtensionValidator(VOICE_EXTENSIONS), validate_voice_note],
        widget=forms.ClearableFileInput(attrs={'accept': 'audio/*', 'class': 'form-input'}),
        help_text='A short recording from your phone. 10 MB at most.',
    )


def photos_field(label='Add photos'):
    return MultiplePhotoField(
        label=label,
        widget=MultipleFileInput(attrs={'accept': 'image/*', 'class': 'form-input'}),
    )


def save_photos(horse, files, user):
    """New photos on the horse's record, for an update."""
    made = []
    for upload in files:
        upload.seek(0)
        photo = HorsePhoto(horse=horse, category=HorsePhoto.Category.OTHER, uploaded_by=user)
        photo.image.save(upload.name, ContentFile(upload.read()), save=False)
        photo.save()
        made.append(photo)
    return made


def copy_voice(update, upload):
    upload.seek(0)
    update.voice_note.save(upload.name, ContentFile(upload.read()), save=False)


class OwnerUpdateForm(forms.ModelForm):
    """The yard's part of an update: its own words, plans and photos."""

    new_photos = photos_field()
    new_voice_note = voice_field()
    remove_voice_note = forms.BooleanField(required=False, label='Remove the voice note')

    class Meta:
        model = OwnerUpdate
        fields = ['summary', 'comment', 'plans', 'photos']
        widgets = {
            'summary': forms.Textarea(attrs={**TEXTAREA, 'rows': 5}),
            'comment': forms.Textarea(attrs={**TEXTAREA, 'rows': 4,
                                             'placeholder': 'How is the horse? What do you see?'}),
            'plans': forms.Textarea(attrs={**TEXTAREA, 'rows': 2,
                                           'placeholder': 'For example: aim for Newbury in March.'}),
            'photos': forms.CheckboxSelectMultiple(attrs={'class': 'form-checkbox'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        since = timezone.now() - timedelta(days=PHOTO_DAYS)
        chosen = list(self.instance.photos.values_list('pk', flat=True)) if self.instance.pk else []
        photos = HorsePhoto.objects.filter(horse=self.instance.horse).filter(
            uploaded_at__gte=since) | HorsePhoto.objects.filter(pk__in=chosen)
        self.fields['photos'].queryset = photos.order_by('-uploaded_at')
        self.fields['photos'].required = False
        self.fields['photos'].label = 'Photos to send'
        self.fields['plans'].help_text = ''     # the placeholder says it
        if self.instance.held_for:
            self.fields['comment'].help_text = 'Needed before it can go: ' + '; '.join(self.instance.held_for) + '.'

    def clean(self):
        data = super().clean()
        chosen = list(data.get('photos') or []) + list(data.get('new_photos') or [])
        if len(chosen) > MAX_PHOTOS:
            self.add_error('new_photos', f'An update can have {MAX_PHOTOS} photos at most.')
        return data

    def save(self, commit=True):
        update = super().save(commit=False)
        if self.cleaned_data.get('remove_voice_note') and update.voice_note:
            update.voice_note.delete(save=False)
            update.voice_note = ''
        if self.cleaned_data.get('new_voice_note'):
            copy_voice(update, self.cleaned_data['new_voice_note'])
        update.save()
        self.save_m2m()
        new = save_photos(update.horse, self.cleaned_data.get('new_photos') or [], self.user)
        if new:
            update.photos.add(*new)
        return update


class QuickUpdateForm(forms.Form):
    """One message for one or many horses, from a phone."""

    horses = forms.ModelMultipleChoiceField(
        queryset=Horse.objects.none(), widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-checkbox'}),
        error_messages={'required': 'Choose at least one horse.'},
    )
    comment = forms.CharField(
        label='What do you want to tell the owners?',
        widget=forms.Textarea(attrs={**TEXTAREA, 'rows': 4}),
    )
    plans = forms.CharField(required=False, widget=forms.Textarea(attrs={**TEXTAREA, 'rows': 2}))
    photos = photos_field('Photos')
    voice_note = voice_field()

    def __init__(self, *args, horses=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['horses'].queryset = horses if horses is not None else Horse.objects.none()

    def make(self, user):
        """An update for each horse, with the same words, photos and voice note."""
        data = self.cleaned_data
        updates = []
        for horse in data['horses']:
            update = OwnerUpdate(horse=horse, kind=OwnerUpdate.Kind.QUICK, comment=data['comment'],
                                 plans=data.get('plans', ''), created_by=user)
            if data.get('voice_note'):
                copy_voice(update, data['voice_note'])
            update.save()
            update.photos.set(save_photos(horse, data.get('photos') or [], user))
            updates.append(update)
        return updates


class RaceEntryForm(forms.ModelForm):
    """A race entry. A change of status starts a draft update."""

    class Meta:
        model = RaceEntry
        fields = ['horse', 'race_date', 'course', 'race_name', 'distance', 'jockey',
                  'status', 'position', 'runners', 'notes']
        widgets = {
            'horse': forms.Select(attrs={'class': 'form-select'}),
            'race_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
            'course': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Newbury'}),
            'race_name': forms.TextInput(attrs={'class': 'form-input'}),
            'distance': forms.TextInput(attrs={'class': 'form-input'}),
            'jockey': forms.TextInput(attrs={'class': 'form-input'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'position': forms.NumberInput(attrs={'class': 'form-input', 'min': 1, 'inputmode': 'numeric'}),
            'runners': forms.NumberInput(attrs={'class': 'form-input', 'min': 1, 'inputmode': 'numeric'}),
            'notes': forms.Textarea(attrs={**TEXTAREA, 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        own = self.instance.horse_id if self.instance.pk else None
        horses = Horse.objects.filter(is_active=True)
        if own:
            horses = horses | Horse.objects.filter(pk=own)
        self.fields['horse'].queryset = horses.order_by('name')

    def clean(self):
        data = super().clean()
        position, runners = data.get('position'), data.get('runners')
        if position and data.get('status') != RaceEntry.Status.RAN:
            self.add_error('position', 'A place is for a horse that ran. Set the status to Ran.')
        if position and runners and position > runners:
            self.add_error('position', 'The place cannot be more than the number of runners.')
        return data
