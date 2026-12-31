"""The round picture beside an owner's name (docs/OWNER_PICTURES.md).

The first of these that the owner has:

1. the picture or logo that the yard added (``Owner.picture``);
2. the racing colours, when racing is on for the yard and the owner has
   colours (racing.silks.token_svg);
3. the first letter of the name, on the colour of that letter. Each letter
   always has the same colour, so all owners whose name starts with "M"
   have the same circle.

An owner with a picture and colours can show the colours in place of the
picture (``Owner.colours_as_picture``).
"""

import re
import unicodedata
from dataclasses import dataclass

from django.core.exceptions import ObjectDoesNotExist
from django.utils.safestring import mark_safe

# The colour of each letter: A and N have the first, B and O the next, and
# so on. White text on each has a contrast of 4.5:1 or more (WCAG AA).
# includes/_owner_picture.html puts the colour in a style attribute, as the
# coat colour dots do, so that styles.css needs no rule for each colour.
LETTER_COLOURS = (
    '#2F7A4F',  # A N  green
    '#A0522D',  # B O  sienna
    '#5B4E8C',  # C P  violet
    '#1F6A8A',  # D Q  blue
    '#A23B4B',  # E R  berry
    '#5A6E2A',  # F S  olive
    '#8A5A12',  # G T  ochre
    '#7A4378',  # H U  plum
    '#1D7470',  # I V  teal
    '#B0452B',  # J W  terracotta
    '#3E5BA0',  # K X  indigo
    '#6E4B3A',  # L Y  brown
    '#4A5A6A',  # M Z  slate
)
# A name that starts with a digit or another sign.
OTHER_COLOUR = '#6B7280'
OTHER = len(LETTER_COLOURS)

# Words before the first name that are not the name.
TITLES = frozenset({
    'mr', 'mrs', 'ms', 'miss', 'mx', 'dr', 'prof', 'sir', 'dame', 'lady', 'lord',
    'rev', 'revd', 'hon', 'capt', 'major', 'col', 'the',
})

_WORDS = re.compile(r"[\s,&/+()]+")


def initial(name: str) -> str:
    """The first letter of the first name: "Mrs Sophie Macpherson" gives
    "S", "The Bramble Partnership" gives "B". "?" for an empty name."""
    words = [word for word in _WORDS.split(name or '') if word]
    names = [word for word in words if word.lower().rstrip('.') not in TITLES] or words
    for word in names:
        for char in word:
            if char.isalnum():
                return char.upper()
    return '?'


def letter_colour(letter: str) -> int:
    """The number of the colour of a letter (0 to 12), or OTHER (13).
    A letter with an accent has the colour of the letter without it."""
    plain = unicodedata.normalize('NFKD', letter or '')[:1].upper()
    if 'A' <= plain <= 'Z':
        return (ord(plain) - ord('A')) % len(LETTER_COLOURS)
    return OTHER


@dataclass(frozen=True)
class Picture:
    kind: str           # 'picture', 'colours' or 'letter'
    url: str = ''
    svg: str = ''
    letter: str = ''
    colour: int = OTHER
    title: str = ''     # shown when the pointer is on it: the colours in words

    @property
    def background(self) -> str:
        """The colour behind the letter, as #RRGGBB."""
        return (*LETTER_COLOURS, OTHER_COLOUR)[self.colour]


def _colours(owner):
    """The owner's racing colours, if racing is on for the owner's yard.

    A list that selects ``racing_colours`` (core.views.owners) asks no
    query here; one owner's page asks one.
    """
    from racing.access import racing_on

    if not racing_on(owner.organisation_id):
        return None
    try:
        return owner.racing_colours
    except ObjectDoesNotExist:
        return None


def picture_of(owner) -> Picture:
    if owner.picture and not owner.colours_as_picture:
        return Picture('picture', url=owner.picture.url)
    colours = _colours(owner)
    if colours is not None:
        from racing.silks import token_svg

        silks = colours.silks
        # token_svg escapes its words and uses the listed colours only.
        return Picture('colours', svg=mark_safe(token_svg(silks)), title=colours.words)  # nosec B308 B703
    if owner.picture:  # the colours were chosen, and there are none now
        return Picture('picture', url=owner.picture.url)
    letter = initial(owner.name)
    return Picture('letter', letter=letter, colour=letter_colour(letter))
