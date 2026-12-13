"""The racing colours editor (docs/DOOR_TAGS_PLAN.md, section 6)."""

from django import forms

from .models import COLOUR_CHOICES, PLAIN, RacingColours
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
