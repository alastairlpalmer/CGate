"""What each line of a door tag says (docs/DOOR_TAGS_PLAN.md, section 4).

A line follows the horse record, unless a person typed other text for the
tag (``DoorTag.typed``). The horse record never changes from here.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.models import PRIMARY_SHARE_ORDER, Horse, OwnershipShare, StableStay
from pedigree.models import PedigreeHorse

from .door_tag_pdf import TagContent
from .models import TAG_LINES, DoorTag, DoorTagSettings, RacingColours

LABELS = {
    'name': 'Name',
    'box': 'Box',
    'breeding': 'Breeding',
    'dam_line': "Dam's sire",
    'born': 'Born',
    'owners': 'Owners',
    'colours_words': 'Colours in words',
}
# More owners than this: "A, B, C and 2 others".
MOST_OWNERS_BY_NAME = 4
NO_COLOURS = 'none'


@dataclass
class Line:
    key: str
    label: str
    record: str
    typed: str | None = None

    @property
    def value(self) -> str:
        return self.record if self.typed is None else self.typed

    @property
    def is_typed(self) -> bool:
        return self.typed is not None


# --- the record ---------------------------------------------------------------

def owners_of(horse) -> list:
    """The horse's owners, the primary owner first (core/models.py, the one rule)."""
    shares = (OwnershipShare.objects.filter(horse=horse)
              .select_related('owner').order_by(*PRIMARY_SHARE_ORDER))
    owners = [share.owner for share in shares]
    if not owners and horse.current_owner:
        owners = [horse.current_owner]
    return owners


def owners_text(names) -> str:
    """'A', 'A and B', 'A, B and C', ... 'A, B, C and 2 others'."""
    names = [name for name in names if name]
    if len(names) <= 1:
        return ''.join(names)
    if len(names) <= MOST_OWNERS_BY_NAME:
        return f"{', '.join(names[:-1])} and {names[-1]}"
    return f"{', '.join(names[:3])} and {len(names) - 3} others"


def box_text(horse) -> str:
    """'Box 12', from the stable the horse is in now."""
    stay = (horse.stable_stays.filter(end_date__isnull=True)
            .select_related('stable').order_by('-start_date').first())
    if not stay:
        return ''
    label = stay.stable.label.strip()
    return label if label.lower().startswith('box') else f'Box {label}'


def breeding_text(horse) -> tuple[str, str]:
    """('Copper Ridge (IRE) – Hedgerow Lady (GB)', 'Dam by Northern Veil (USA)').

    The pedigree record first, then the sire and dam names on the horse,
    then the first line of the free text.
    """
    record = (PedigreeHorse.objects.select_related('sire', 'dam', 'dam__sire')
              .filter(horse=horse).first())
    sire = record.sire.short_label if record and record.sire else ''
    dam = record.dam.short_label if record and record.dam else ''
    dam_sire = record.dam.sire.short_label if record and record.dam and record.dam.sire else ''
    sire = sire or horse.sire_name.strip()
    dam = dam or horse.dam_name.strip()
    if sire and dam:
        text = f'{sire} – {dam}'
    elif sire:
        text = f'By {sire}'
    elif dam:
        text = f'Out of {dam}'
    else:
        text = (horse.breeding or '').strip().splitlines()[0] if (horse.breeding or '').strip() else ''
    return text, (f'Dam by {dam_sire}' if dam_sire else '')


def born_text(horse) -> str:
    """'2022 · bay filly · 4yo'. The age goes up on 1 January (core/identity.py)."""
    parts = []
    dob = horse.date_of_birth
    if dob:
        estimated = horse.dob_precision == Horse.DobPrecision.ESTIMATED
        parts.append(f'c. {dob.year}' if estimated else str(dob.year))
    words = []
    if horse.color and horse.color != Horse.Color.OTHER:
        words.append(horse.get_color_display().lower())
    if horse.sex:
        words.append(horse.get_sex_display().lower())
    if words:
        parts.append(' '.join(words))
    age = horse.calculated_age
    if age is not None:
        parts.append('foal' if age == 0 else f'{age}yo')
    return ' · '.join(parts)


# --- the tag ------------------------------------------------------------------

def tag_of(horse) -> DoorTag:
    """The horse's saved door tag, or a new one that is all from the record,
    in the yard's size and paper (DoorTagSettings)."""
    tag = DoorTag.objects.filter(horse=horse).select_related('colours__owner').first()
    if tag is None:
        defaults = DoorTagSettings.load()
        tag = DoorTag(horse=horse, size=defaults.size, sheet=defaults.sheet)
    return tag


def in_box_order(horses) -> list:
    """Horses in a stable first: barn by barn, in the order of its stables.
    Then the other horses, by name. The order to walk along the doors."""
    horses = list(horses)
    place = {}
    stays = (StableStay.objects.filter(horse__in=horses, end_date__isnull=True)
             .select_related('stable__location').order_by('start_date', 'pk'))
    for stay in stays:  # the newest stay last, so it wins
        place[stay.horse_id] = (stay.stable.location.name.lower(), stay.stable.location_id,
                                stay.stable.position, stay.stable_id)
    return sorted(horses, key=lambda h: (h.pk not in place, place.get(h.pk, ('', 0, 0, 0)), h.name.lower()))


class TagView:
    """A horse's door tag: each line, from the record or typed, and the colours."""

    def __init__(self, horse, tag: DoorTag | None = None):
        self.horse = horse
        self.tag = tag if tag is not None else tag_of(horse)
        self.owners = owners_of(horse)
        owner_ids = [owner.pk for owner in self.owners]
        by_owner = {c.owner_id: c for c in RacingColours.objects.filter(owner_id__in=owner_ids)
                    .select_related('owner')}
        # The colours the tag can use: each owner's, primary first.
        self.colour_options = [by_owner[pk] for pk in owner_ids if pk in by_owner]
        self.primary_colours = by_owner.get(owner_ids[0]) if owner_ids else None
        chosen = self.tag.colours if self.tag.colours_id else None
        if chosen and chosen not in self.colour_options:
            self.colour_options.append(chosen)  # an owner who has left: still offered
        if not self.tag.show_colours:
            self.colours = None
        else:
            self.colours = chosen or self.primary_colours
        self.lines = [Line(key, LABELS[key], record, self._typed(key))
                      for key, record in self.record_lines().items()]

    def _typed(self, key):
        typed = self.tag.typed if isinstance(self.tag.typed, dict) else {}
        value = typed.get(key)
        return value if isinstance(value, str) else None

    def record_lines(self) -> dict:
        breeding, dam_line = breeding_text(self.horse)
        record = {
            'name': self.horse.name,
            'box': box_text(self.horse),
            'breeding': breeding,
            'dam_line': dam_line,
            'born': born_text(self.horse),
            'owners': owners_text([owner.name for owner in self.owners]),
            'colours_words': self.colours.words if self.colours else '',
        }
        return {key: record[key] for key in TAG_LINES}

    def line(self, key) -> Line:
        return next(line for line in self.lines if line.key == key)

    def value(self, key) -> str:
        return self.line(key).value

    def words_by_choice(self) -> dict:
        """The colours in words for each value of the form's colours menu."""
        words = {'': self.primary_colours.words if self.primary_colours else '', NO_COLOURS: ''}
        words.update({str(c.pk): c.words for c in self.colour_options})
        return words

    @property
    def colours_choice(self) -> str:
        """The form's value: '' (the primary owner's), 'none', or a colours id."""
        if not self.tag.show_colours:
            return NO_COLOURS
        return str(self.tag.colours_id) if self.tag.colours_id else ''

    def content(self, qr_url='') -> TagContent:
        return TagContent(
            name=self.value('name'),
            box=self.value('box'),
            breeding=self.value('breeding'),
            dam_line=self.value('dam_line'),
            born=self.value('born'),
            owners=self.value('owners'),
            notes=self.tag.notes,
            silks=self.colours.silks if self.colours else None,
            colours_words=self.value('colours_words'),
            qr_url=qr_url,
        )


def apply_form(tag: DoorTag, cleaned: dict) -> TagView:
    """Put a form's values on ``tag`` (not saved) and give the view of it.

    A line whose text is the record's text follows the record; other text,
    empty text too, is typed for the tag.
    """
    choice = cleaned.get('colours_choice', '')
    tag.show_colours = choice != NO_COLOURS
    tag.colours = None
    if choice not in ('', NO_COLOURS):
        tag.colours = RacingColours.objects.filter(pk=choice).first()
    tag.notes = cleaned.get('notes', '')
    tag.size = cleaned.get('size') or tag.size
    tag.sheet = cleaned.get('sheet') or tag.sheet
    tag.typed = {}
    record = TagView(tag.horse, tag).record_lines()
    typed = {}
    for key in TAG_LINES:
        text = (cleaned.get(key) or '').strip()
        if text != record[key].strip():
            typed[key] = text
    tag.typed = typed
    return TagView(tag.horse, tag)
