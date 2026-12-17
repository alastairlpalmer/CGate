"""Racing: an owner's racing colours and a horse's door tag (docs/DOOR_TAGS_PLAN.md)."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from organisations.fields import organisation_key
from organisations.managers import OrgScopedManager
from organisations.yard_settings import OneRowForEachYard, one_row_for_each_organisation

from .door_tag_pdf import DEFAULT_SHEET, DEFAULT_SIZE, SHEETS, SIZES
from .silks import BODY_DESIGNS, CAP_DESIGNS, COLOURS, SLEEVE_DESIGNS, Silks

COLOUR_CHOICES = [(key, label) for key, (label, _hex) in COLOURS.items()]
BODY_DESIGN_CHOICES = list(BODY_DESIGNS.items())
SLEEVE_DESIGN_CHOICES = list(SLEEVE_DESIGNS.items())
CAP_DESIGN_CHOICES = list(CAP_DESIGNS.items())
PLAIN = 'plain'

# (design field, its colour field, the colour it goes on, the part's name)
PARTS = (
    ('body_design', 'body_design_colour', 'body', 'body'),
    ('sleeve_design', 'sleeve_design_colour', 'sleeves_colour', 'sleeves'),
    ('cap_design', 'cap_design_colour', 'cap_colour', 'cap'),
)


class RacingColours(models.Model):
    """The colours an owner registers for racing, as fields.

    One set for each owner. A partnership, syndicate or company is an
    owner record, so it can have colours too. Ownership groups (roadmap
    R.6) get a link here when they are built.

    Each part (body, sleeves, cap) has a colour, a design and the colour
    of the design. Empty sleeves or cap colour: the body colour.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    owner = models.OneToOneField(
        'core.Owner', on_delete=models.CASCADE, related_name='racing_colours',
    )
    body = models.CharField('body colour', max_length=20, choices=COLOUR_CHOICES)
    body_design = models.CharField(max_length=20, choices=BODY_DESIGN_CHOICES, default=PLAIN)
    body_design_colour = models.CharField(
        'colour of the body design', max_length=20, choices=COLOUR_CHOICES, blank=True,
    )
    sleeves = models.CharField(
        'sleeves colour', max_length=20, choices=COLOUR_CHOICES, blank=True,
        help_text="Empty: the same as the body.",
    )
    sleeve_design = models.CharField(max_length=20, choices=SLEEVE_DESIGN_CHOICES, default=PLAIN)
    sleeve_design_colour = models.CharField(
        'colour of the sleeve design', max_length=20, choices=COLOUR_CHOICES, blank=True,
    )
    cap = models.CharField(
        'cap colour', max_length=20, choices=COLOUR_CHOICES, blank=True,
        help_text="Empty: the same as the body.",
    )
    cap_design = models.CharField(max_length=20, choices=CAP_DESIGN_CHOICES, default=PLAIN)
    cap_design_colour = models.CharField(
        'colour of the cap design', max_length=20, choices=COLOUR_CHOICES, blank=True,
    )
    registered_words = models.CharField(
        'registered description', max_length=200, blank=True,
        help_text="The words as registered, if they are not the same as the words the app makes. "
                  "The drawing does not change.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'racing colours'
        verbose_name_plural = 'racing colours'

    def __str__(self):
        return f"{self.owner}: {self.words}"

    @property
    def silks(self) -> Silks:
        return Silks(
            body=self.body, body_design=self.body_design, body_design_colour=self.body_design_colour,
            sleeves=self.sleeves, sleeve_design=self.sleeve_design,
            sleeve_design_colour=self.sleeve_design_colour,
            cap=self.cap, cap_design=self.cap_design, cap_design_colour=self.cap_design_colour,
        )

    @property
    def made_words(self) -> str:
        """The colours in words, made from the fields."""
        return self.silks.description()

    @property
    def words(self) -> str:
        """The words to show: the registered words, else the made words."""
        return self.registered_words.strip() or self.made_words

    def clean(self):
        super().clean()
        silks = self.silks
        errors = {}
        for design_field, colour_field, on_field, part in PARTS:
            if getattr(self, design_field) == PLAIN:
                continue
            colour = getattr(self, colour_field)
            if not colour:
                errors[colour_field] = f"Select the colour of the {part} design."
            elif colour == getattr(silks, on_field):
                errors[colour_field] = (
                    f"Select a colour that is not the {part} colour, or the design does not show."
                )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        # A plain part has no design colour: none is kept that nobody sees.
        for design_field, colour_field, _on, _part in PARTS:
            if getattr(self, design_field) == PLAIN:
                setattr(self, colour_field, '')
        self.registered_words = self.registered_words.strip()
        super().save(*args, **kwargs)


# The lines of a door tag that the app fills from the record, and that a
# person can change on the tag only (docs/DOOR_TAGS_PLAN.md, section 4).
TAG_LINES = ('name', 'box', 'breeding', 'dam_line', 'born', 'owners', 'colours_words')
TAG_LINE_MAX = 200


class DoorTag(models.Model):
    """What a person changed on a horse's door tag. The rest is the record.

    ``typed`` holds a line only when it is not the record's text. Empty
    text in it leaves the line off the tag. With no row, the tag is all
    from the record (racing/door_tags.py), so a barn print works for a
    horse that nobody edited.
    """

    SIZE_CHOICES = [(key, label) for key, (label, _w, _h) in SIZES.items()]
    SHEET_CHOICES = list(SHEETS.items())

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.OneToOneField('core.Horse', on_delete=models.CASCADE, related_name='door_tag')
    typed = models.JSONField(default=dict, blank=True)
    show_colours = models.BooleanField(default=True)
    # Empty: the primary owner's colours.
    colours = models.ForeignKey(
        RacingColours, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    notes = models.TextField(blank=True, max_length=300)
    size = models.CharField(max_length=4, choices=SIZE_CHOICES, default=DEFAULT_SIZE)
    sheet = models.CharField(max_length=4, choices=SHEET_CHOICES, default=DEFAULT_SHEET)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'door tag'

    def __str__(self):
        return f"Door tag: {self.horse}"

    def clean(self):
        super().clean()
        if not isinstance(self.typed, dict):
            raise ValidationError({'typed': "Expected the typed lines."})
        unknown = set(self.typed) - set(TAG_LINES)
        if unknown:
            raise ValidationError({'typed': f"Not a line of the tag: {', '.join(sorted(unknown))}."})
        for key, text in self.typed.items():
            if not isinstance(text, str) or len(text) > TAG_LINE_MAX:
                raise ValidationError({'typed': f"The {key} line must be text of {TAG_LINE_MAX} characters or fewer."})


class DoorTagSettings(OneRowForEachYard, models.Model):
    """The yard's door tag defaults (docs/DOOR_TAGS_PLAN.md, step 3).

    One row for each yard (organisations/yard_settings.py). Read it with
    ``DoorTagSettings.load()``: it gives the defaults when the yard has no
    row, and never writes.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    size = models.CharField(
        max_length=4, choices=DoorTag.SIZE_CHOICES, default=DEFAULT_SIZE,
        help_text="The size of a new tag, and of a print of many tags.",
    )
    sheet = models.CharField(
        max_length=4, choices=DoorTag.SHEET_CHOICES, default=DEFAULT_SHEET, verbose_name='Paper',
    )
    show_qr = models.BooleanField(
        default=False, verbose_name='QR code',
        help_text="A QR code on each tag. Your staff scan it to open the horse's page in the app. "
                  "Only on tags 100 mm high or more: A6, C6, DL and A5.",
    )
    # What a person with no login sees when they scan the code
    # (docs/DOOR_TAG_QR_PLAN.md, section 5).
    guest_page = models.BooleanField(
        default=True, verbose_name='Page for visitors',
        help_text="A visitor who scans the code (a vet, a farrier, a buyer) sees the facts on the tag "
                  "and can call the yard. Off: they see only the yard's name and phone.",
    )
    guest_photo = models.BooleanField(
        default=False, verbose_name="Horse's photo for visitors",
        help_text="Show the horse's profile photo on the page for visitors.",
    )
    # The last print of many tags (a barn, the horses ticked on a list, or
    # all the horses). The January reminder stops when there is one this year.
    printed_many_on = models.DateField(null=True, blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'door tag settings'
        verbose_name_plural = 'door tag settings'
        constraints = [one_row_for_each_organisation('doortagsettings')]

    def __str__(self):
        return 'Door tag settings'

    @classmethod
    def load(cls):
        return cls.current_or_defaults()
