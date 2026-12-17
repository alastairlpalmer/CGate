"""The racing colours editor (docs/DOOR_TAGS_PLAN.md, section 6)."""

from django import forms

from .door_tags import NO_COLOURS
from .models import COLOUR_CHOICES, PLAIN, TAG_LINE_MAX, TAG_LINES, DoorTag, DoorTagSettings, RacingColours
from .silks import BODY_DESIGNS, CAP_DESIGNS, SLEEVE_DESIGNS, Silks

DESIGN_FIELDS = ('body_design', 'sleeve_design', 'cap_design')


class RacingColoursForm(forms.ModelForm):
    class Meta:
        model = RacingColours
        fields = [
            'body', 'body_design', 'body_design_colour',
            'sleeves', 'sleeve_design', 'sleeve_design_colour',
            'cap', 'cap_design', 'cap_design_colour',
            'registered_words',
        ]
        labels = {
            'body': 'Colour',
            'body_design': 'Design',
            'body_design_colour': 'Colour of the design',
            'sleeves': 'Colour',
            'sleeve_design': 'Design',
            'sleeve_design_colour': 'Colour of the design',
            'cap': 'Colour',
            'cap_design': 'Design',
            'cap_design_colour': 'Colour of the design',
            'registered_words': 'Registered description',
        }
        help_texts = {'sleeves': '', 'cap': ''}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        blank = {
            'body': 'Select a colour',
            'sleeves': 'Same as the body',
            'cap': 'Same as the body',
            'body_design_colour': 'Select a colour',
            'sleeve_design_colour': 'Select a colour',
            'cap_design_colour': 'Select a colour',
        }
        for name, empty in blank.items():
            self.fields[name].choices = [('', empty)] + COLOUR_CHOICES
        for name, field in self.fields.items():
            if name == 'registered_words':
                field.widget = forms.TextInput(attrs={
                    'class': 'form-input', 'maxlength': 200,
                    'placeholder': 'Optional. Only if the registered words are not the same.',
                })
            else:
                field.widget.attrs['class'] = 'form-select'
        # Alpine shows the colour of a design only when there is a design.
        for name in DESIGN_FIELDS:
            self.fields[name].widget.attrs['x-model'] = name


def silks_from_data(data) -> Silks:
    """The silks for a preview of a form that is not saved.

    Takes only the values in the lists, so a preview never fails and never
    shows what a person typed into the request.
    """
    colours = {key for key, _label in COLOUR_CHOICES}

    def pick(name, allowed, default=''):
        value = data.get(name, default)
        return value if value in allowed else default

    return Silks(
        body=pick('body', colours),
        body_design=pick('body_design', BODY_DESIGNS, PLAIN),
        body_design_colour=pick('body_design_colour', colours),
        sleeves=pick('sleeves', colours),
        sleeve_design=pick('sleeve_design', SLEEVE_DESIGNS, PLAIN),
        sleeve_design_colour=pick('sleeve_design_colour', colours),
        cap=pick('cap', colours),
        cap_design=pick('cap_design', CAP_DESIGNS, PLAIN),
        cap_design_colour=pick('cap_design_colour', colours),
    )


class DoorTagForm(forms.Form):
    """The door tag editor (docs/DOOR_TAGS_PLAN.md, section 6).

    Each line starts with its text on the tag. Text that is not the
    record's is kept for the tag only (``door_tags.apply_form``).
    """

    name = forms.CharField(max_length=TAG_LINE_MAX, label='Name')
    box = forms.CharField(max_length=TAG_LINE_MAX, required=False, label='Box')
    breeding = forms.CharField(max_length=TAG_LINE_MAX, required=False, label='Breeding')
    dam_line = forms.CharField(max_length=TAG_LINE_MAX, required=False, label="Dam's sire")
    born = forms.CharField(max_length=TAG_LINE_MAX, required=False, label='Born')
    owners = forms.CharField(max_length=TAG_LINE_MAX, required=False, label='Owners')
    colours_choice = forms.ChoiceField(required=False, label='Colours')
    colours_words = forms.CharField(max_length=TAG_LINE_MAX, required=False, label='Colours in words')
    notes = forms.CharField(
        max_length=300, required=False, label='Notes',
        widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'maxlength': 300}),
        help_text="On the door for everyone to read. Not the horse's private notes.",
    )
    size = forms.ChoiceField(choices=DoorTag.SIZE_CHOICES, label='Size')
    sheet = forms.ChoiceField(choices=DoorTag.SHEET_CHOICES, label='Paper')

    def __init__(self, *args, view, **kwargs):
        initial = {line.key: line.value for line in view.lines}
        initial.update(colours_choice=view.colours_choice, notes=view.tag.notes,
                       size=view.tag.size, sheet=view.tag.sheet)
        kwargs.setdefault('initial', initial)
        super().__init__(*args, **kwargs)
        primary = view.primary_colours
        choices = [('', f"The primary owner's ({primary.owner.name})" if primary
                    else "The primary owner's (they have none)")]
        choices += [(str(c.pk), f"{c.owner.name}'s") for c in view.colour_options if c != primary]
        choices.append((NO_COLOURS, 'No colours'))
        self.fields['colours_choice'].choices = choices
        # The editor page (racing/door_tag_form.html) keeps each line in Alpine.
        for name in TAG_LINES:
            self.fields[name].widget.attrs.update(
                {'class': 'form-input', 'maxlength': TAG_LINE_MAX, 'x-model': f'values.{name}'})
        for name in ('colours_choice', 'size', 'sheet'):
            self.fields[name].widget.attrs['class'] = 'form-select'
        self.fields['colours_choice'].widget.attrs['x-model'] = 'choice'


class DoorTagSettingsForm(forms.ModelForm):
    """The yard's door tag defaults (Settings, Yard setup, Door tags)."""

    class Meta:
        model = DoorTagSettings
        fields = ['size', 'sheet', 'show_qr', 'guest_page', 'guest_photo']
        labels = {
            'size': 'Size', 'sheet': 'Paper', 'show_qr': 'Show a QR code',
            'guest_page': 'Show a page to visitors', 'guest_photo': "Show the horse's photo to visitors",
        }
        widgets = {
            'size': forms.Select(attrs={'class': 'form-select'}),
            'sheet': forms.Select(attrs={'class': 'form-select'}),
            'show_qr': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'guest_page': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'guest_photo': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class DoorTagsPrintForm(forms.Form):
    """The size and paper of one print of many tags. Starts with the yard's defaults."""

    size = forms.ChoiceField(choices=DoorTag.SIZE_CHOICES, label='Size',
                             widget=forms.Select(attrs={'class': 'form-select'}))
    sheet = forms.ChoiceField(choices=DoorTag.SHEET_CHOICES, label='Paper',
                              widget=forms.Select(attrs={'class': 'form-select'}))
