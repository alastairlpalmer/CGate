"""The January reminder for door tags (docs/DOOR_TAGS_PLAN.md, step 3).

Every racing age goes up by 1 on 1 January, so the tags on the doors are
then wrong. From 1 to 7 January the dashboard says so, until somebody
prints the tags of many horses (a barn, the horses ticked on a list, or
all of them). An Administrator can also dismiss it for the year.

core.dashboard.attention runs ``collect`` for a person with the Horses
feature.
"""

from datetime import date

from django.urls import reverse

from .access import racing_on
from .models import DoorTag, DoorTagSettings, RacingColours

REMINDER_DAYS = 7


def reprint_due(today) -> bool:
    """True when the yard uses door tags and has not printed them again this year."""
    if not racing_on() or today.month != 1 or today.day > REMINDER_DAYS:
        return False
    printed = DoorTagSettings.load().printed_many_on
    if printed is not None and printed >= date(today.year, 1, 1):
        return False
    return printed is not None or DoorTag.objects.exists() or RacingColours.objects.exists()


def collect(ctx):
    """One row at most: print the door tags again."""
    from core.dashboard.attention import Action, AttentionItem

    if not reprint_due(ctx.today):
        return []
    url = reverse('racing:door_tags_print') + '?all=1'
    return [AttentionItem(
        kind='door_tags', severity='info',
        title='Print the door tags again',
        detail="The ages went up on 1 January. The tags on the doors show last year's ages.",
        url=url,
        actions=[Action(label='Print', url=url, popup_title='Print door tags', style='primary')],
        key=f'door-tags-{ctx.today.year}',
    )]
