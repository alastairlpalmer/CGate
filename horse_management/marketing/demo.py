"""The example yard on the Home page: the data of the feature tiles'
demos (door tags, feed, the rota). Every name and number is made up, and
the dates move with today, so the page never looks old.

GRANDPARENTS is for tools/demo_videos/seed_demo.py: the pedigrees of the
demo videos' yard.
"""

from datetime import timedelta
from decimal import Decimal

# The pedigree of each horse: sire, dam, then the sire's sire and dam and
# the dam's sire and dam.
GRANDPARENTS = {
    'bramble': ('Brigadoon', 'Hazel Wood', 'Highland Mist', 'Glen Rosa', 'Oak Ridge', 'Fern Hollow'),
    'duke': ('Silver Duke', 'Moonlight', 'Grey Baron', 'Duchess Ann', 'Night Owl', 'Luna Bay'),
    'pip': ('Dun Harley', 'Mistral Lady', 'Harley Star', 'Dunmore Belle', 'West Wind', 'Lady Grace'),
    'maple': ('Golden Oak', 'Sycamore', 'Sunny Acre', 'Goldie', 'Woodland Way', 'Silver Birch'),
    'otis': ('Night Watch', 'Ebony Rose', 'Dark Knight', 'Watchful', 'Black Tulip', 'Rosebay'),
}


def door_tag(today, owners=None):
    """The racing page's example door tag (content.DOOR_TAG), drawn by the
    app's own tag code: the same lines, sizes and silks as the editor's
    preview (racing/door_tag_pdf.py, layout; templates/racing/_door_tag_preview.html).
    Her age goes up on 1 January, as on a real tag. "owners" is a line typed
    for the tag only, in place of the record's."""
    from racing.door_tag_pdf import SIZES, TagContent, layout_for_size
    from racing.silks import Silks

    from .content import DOOR_TAG

    example = DOOR_TAG['tag']
    content = TagContent(
        name=example['name'], box=example['box'], breeding=example['breeding'], dam_line=example['dam_line'],
        born=tag_born(today), owners=owners or example['owners'], notes=example['notes'],
        silks=Silks(**DOOR_TAG['colours']),
    )
    label, width, height = SIZES['C6']
    return {'content': content, 'tag': layout_for_size(content, 'C6'), 'size_label': label,
            'width_mm': width, 'height_mm': height}


def owner_silks():
    """Olivia Reed's racing colours, as the app shows an owner with colours
    (content.DOOR_TAG): one for the list and one for her panel in the Owner
    updates demo (see_it/_updates.html). Each drawing has its own ids."""
    from django.utils.safestring import mark_safe
    from racing.silks import Silks, token_svg

    from .content import DOOR_TAG

    silks = Silks(**DOOR_TAG['colours'])
    return {part: mark_safe(token_svg(silks, prefix=f'sdu-{part}'))  # nosec B308 B703
            for part in ('list', 'panel')}


def tag_born(today):
    """The example tag's Born line: her year, in words, and her age."""
    from .content import DOOR_TAG

    example = DOOR_TAG['tag']
    return f'{example["born_year"]} · {example["born_words"]} · {today.year - example["born_year"]}yo'


# The owners line, typed shorter for the tag only, in the Door tags demo.
TYPED_OWNERS = 'O. Reed and J. Whitlock'


def door_tags(today):
    """The Door tags demo (templates/marketing/see_it/_doortags.html): the
    tag from the record, and the same tag with its owners line typed for
    the tag only. Each is drawn by the app's own tag code (door_tag)."""
    return {'record': door_tag(today), 'typed': door_tag(today, owners=TYPED_OWNERS),
            'born': tag_born(today), 'typed_owners': TYPED_OWNERS}


def feed(today):
    """The Feed and hay demo (templates/marketing/see_it/_feed.html): Top
    Field's horses, the feed out, and the field's feed history. The cost is
    split equally between the ticked horses, as the app does
    (billing/views.py, feed_out_create)."""
    horses = [('Bramble', '12yo Chestnut Gelding', 'Tom Hart'), ('Maple', '6yo Dun Mare', 'Raj Patel'),
              ('Flint', '10yo Grey Gelding', 'Mark Ellis'), ('Hazel', '5yo Roan Mare', 'Sarah Jones')]
    total = Decimal('70.00')
    return {
        'horses': horses,
        'total': total,
        'each': (total / len(horses)).quantize(Decimal('0.01')),
        'today': today,
        'history': [(today - timedelta(days=4), 'Haylage', '1 round bale', Decimal('38.00'), True),
                    (today - timedelta(days=7), 'Hard Feed', '2 bags', Decimal('24.00'), False)],
    }


def rota(today):
    """The Staff and the rota demo (templates/marketing/see_it/_rota.html):
    this week's rota and hours, and the month before for payroll. All day
    is a usual day of 8 hours, and a morning is half of it, as the hours
    start from the rota (staff/rota.py, hours_for). Josh Reed is put on all
    day on Saturday, and Ella Hughes has a day of holiday on Friday."""
    monday = today - timedelta(days=today.weekday())
    days = [monday + timedelta(days=n) for n in range(7)]
    plan = {
        'Ella Hughes': ('Groom', ['all', 'am', 'all', 'am', 'all', 'am', '']),
        'Josh Reed': ('Rider', ['am', 'am', 'am', 'am', 'am', '', '']),
        'Sam Carter': ('Yard manager', ['', '', 'all', 'all', 'all', '', '']),
    }
    words = {'all': 'All day', 'am': 'Morning', '': '–'}
    hours = {'all': 8, 'am': 4, '': None}
    people = []
    for name, (role, parts) in plan.items():
        cells = []
        for n, part in enumerate(parts):
            picked = name == 'Josh Reed' and n == 5
            holiday = name == 'Ella Hughes' and n == 4
            cells.append({'word': words[part], 'hours': hours[part], 'picked': picked, 'holiday': holiday})
        # From the rota (with Saturday picked), then with Friday's holiday.
        filled = sum(c['hours'] or 0 for c in cells) + (8 if name == 'Josh Reed' else 0)
        final = filled - (8 if name == 'Ella Hughes' else 0)
        people.append({'name': name, 'role': role, 'cells': cells, 'total': filled, 'final': final})
    # Each day, with how many are on: one more on Saturday once Josh Reed is picked.
    cols = []
    for n, day in enumerate(days):
        on = sum(1 for _role, parts in plan.values() if parts[n])
        cols.append({'day': day, 'on': on, 'after': on + (1 if n == 5 else 0)})
    this_month = today.replace(day=1)
    last_month = (this_month - timedelta(days=1)).replace(day=1)
    return {
        'days': days, 'cols': cols, 'people': people,
        'total': sum(p['total'] for p in people), 'final': sum(p['final'] for p in people),
        'this_month': this_month, 'last_month': last_month,
        # The Month tab: each person's hours and holiday this month so far, then in the month before, which is over
        # and can go to payroll (invented).
        'month': [('Ella Hughes', '60', '1 d', '148', '2 d'), ('Josh Reed', '56', '0', '124', '0'),
                  ('Sam Carter', '48', '0', '136', '1 d')],
        'month_total': ('164', '408'),
    }
