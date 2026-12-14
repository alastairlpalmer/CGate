"""Which page of the app an address is on: the one table of nav links.

The desktop sidebar (templates/includes/_sidebar.html), the phone's tab bar
and More sheet (templates/base.html) and the browser's ``syncNav`` all
read this table, so they cannot disagree (docs/SECTION_DASHBOARDS_PLAN.md,
0.1). Before, the same rules were written in five places and did not
match: a help page such as /help/horses/ marked Horses as active.

Each link has a key (the ``data-nav`` value of its <a>), the sidebar
section that holds it, and the address prefixes that belong to it. The
rule: the longest prefix that the address starts with wins, so
/health/breeding/ is Breeding, not Health. The Dashboard is active on
``/`` only.
"""

from __future__ import annotations

# (key, section, prefixes). The order does not change the result; it is
# the order of the sidebar, for reading.
NAV_LINKS = (
    ('dashboard', '', ('/',)),
    ('yard', 'yard', ('/yard/',)),
    ('horses', 'yard', ('/horses/',)),
    ('locations', 'yard', ('/locations/', '/placements/')),
    ('health', 'yard', ('/health/',)),
    ('farrier', 'yard', ('/health/farrier',)),
    ('vet', 'yard', ('/health/vet/', '/health/vet-visits/', '/health/vaccinations/',
                     '/health/vaccination-types/')),
    ('conditions', 'yard', ('/health/conditions-and-worming/', '/health/conditions/',
                            '/health/worming/', '/health/egg-counts/')),
    ('feed', 'yard', ('/billing/feed',)),
    ('manage', 'manage', ('/manage/',)),
    ('training', 'manage', ('/training/',)),
    ('breeding', 'manage', ('/health/breeding/',)),
    # Office (docs/SECTION_DASHBOARDS_PLAN.md 6): /finances/ is the old
    # address of the Office page; Charges holds Costs and the providers.
    ('office', 'office', ('/office/', '/finances/')),
    # Owner updates (docs/OWNER_UPDATES.md) are the Updates view of the
    # Owners page; the owner's own page is /o/.
    ('owners', 'office', ('/owners/', '/updates/')),
    ('invoices', 'office', ('/invoicing/',)),
    ('charges', 'office', ('/billing/charges/', '/billing/costs/', '/billing/providers/')),
    ('staff', 'office', ('/staff/',)),
    ('settings', '', ('/settings/',)),
    ('support', '', ('/help/',)),
    ('account', '', ('/accounts/',)),
)

SECTION_OF = {key: section for key, section, _prefixes in NAV_LINKS}
PREFIXES_OF = {key: prefixes for key, _section, prefixes in NAV_LINKS}

# The pages that the Health hubs and their links know about
# (health.views.HEALTH_HUBS). Breeding and Feed are counted, so that
# ``health_area`` keeps the answers it gave before this table.
HEALTH_KEYS = frozenset({'health', 'farrier', 'vet', 'conditions', 'feed', 'breeding'})


def active_key(path):
    """'/health/worming/12/' -> 'conditions': the nav link of an address.

    The longest matching prefix wins. ``/`` is the Dashboard only when
    the address is ``/`` itself. '' when no link holds the address.
    """
    path = path or ''
    if path == '/':
        return 'dashboard'
    best, length = '', 0
    for key, _section, prefixes in NAV_LINKS:
        for prefix in prefixes:
            if prefix != '/' and path.startswith(prefix) and len(prefix) > length:
                best, length = key, len(prefix)
    return best


def section_of(path):
    """'/health/farrier/' -> 'yard': the sidebar group that holds a page."""
    return SECTION_OF.get(active_key(path), '')


def table():
    """The table for the browser's ``syncNav``: ``[[key, [prefix, ...]], ...]``."""
    return [[key, list(prefixes)] for key, _section, prefixes in NAV_LINKS]
