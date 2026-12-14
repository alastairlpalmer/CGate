"""The sections of the app that have a page of their own (docs/SECTION_DASHBOARDS_PLAN.md).

A section page is the dashboard, filtered to one sidebar group: Yard first
(Phase 1); Office and Manage follow. This table says, for each section:

- ``features``: the access areas it covers. A role that can view one of
  them sees the page.
- ``collectors``: the attention collectors (core.dashboard.attention) to
  run. The others are not run at all, which saves their queries.
- ``kinds``: the attention item kinds that belong to it. A horse's
  document is Yard; an owner's document (no horse) is not.
- ``timeline``: the access areas whose records the Timeline reads
  (core.dashboard.activity.recent ``sources``).
- ``widgets``: the dashboard parts the page shows.

The main dashboard (``section=''``) is every section at once.
"""

from __future__ import annotations

from dataclasses import dataclass

from .permissions import LEVEL_VIEW, has_feature_access


@dataclass(frozen=True)
class Section:
    key: str
    label: str
    url_name: str
    features: tuple
    collectors: frozenset
    kinds: frozenset
    timeline: frozenset
    widgets: tuple


SECTIONS = {
    'yard': Section(
        key='yard',
        label='Yard',
        url_name='yard_dashboard',
        features=('horses', 'locations', 'health', 'feed'),
        collectors=frozenset({
            'vaccination', 'farrier', 'worming', 'vet', 'egg_count', 'document',
            'departure', 'departure_expected', 'feed', 'capacity', 'calendar',
            'door_tags',
        }),
        kinds=frozenset({
            'vaccination', 'farrier', 'worming', 'vet', 'egg_count', 'document',
            'departure', 'departure_expected', 'feed', 'capacity', 'calendar',
            'door_tags',
        }),
        timeline=frozenset({'horses', 'health', 'feed'}),
        widgets=('metrics', 'upcoming', 'near_you', 'activity'),
    ),
    # Phase 2: Office holds Owners, Invoices and Charges (with Costs), and
    # its page is the Finances overview (docs/SECTION_DASHBOARDS_PLAN.md 6).
    'office': Section(
        key='office',
        label='Office',
        url_name='office_dashboard',
        # Staff and Staff hours (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1
        # and S2). Never
        # charge_requests: a groom with Request charges would see Office.
        features=('owners', 'invoices', 'charges', 'costs', 'finances', 'staff', 'staff_hours'),
        collectors=frozenset({'invoice', 'charge_request', 'certificate', 'rate', 'document', 'calendar',
                              'owner_update'}),
        kinds=frozenset({'invoice', 'charge_request', 'certificate', 'rate', 'document', 'calendar',
                         'owner_update'}),
        timeline=frozenset({'charges', 'invoices'}),
        widgets=('metrics', 'upcoming', 'activity', 'charts'),
    ),
    # Phase 3: a light page with only what the yard uses: Training,
    # Breeding, or both (docs/SECTION_DASHBOARDS_PLAN.md 7). It has its own
    # template (manage.html), not the dashboard's grid, so no widgets.
    'manage': Section(
        key='manage',
        label='Manage',
        url_name='manage_dashboard',
        features=('training', 'breeding'),
        collectors=frozenset({'training', 'breeding'}),
        kinds=frozenset({
            'training_board', 'training_unconfirmed', 'training_no_work', 'training_review',
            'foal', 'scan', 'ehv', 'foal_check', 'foal_passport', 'calendar',
        }),
        timeline=frozenset({'training'}),
        widgets=(),
    ),
}

# Parts of a section page that are not dashboard widgets, with the access
# area each needs: the Office page's revenue and capacity charts.
PAGE_PARTS = {'charts': 'finances'}

# The choices of CalendarEntry.section: where a general calendar item shows.
# Blank: on the main dashboard and every section page.
# Only a page with a calendar can show an item (the light Manage page has none).
CALENDAR_CHOICES = (('', 'Every page'),) + tuple(
    (key, s.label) for key, s in SECTIONS.items() if 'upcoming' in s.widgets)


def get(key):
    """The Section for ``key``, or None (the main dashboard, or no such section)."""
    return SECTIONS.get(key or '')


def feature_on(user, feature):
    """The role can view the area, and the area is switched on: Training
    has a yard-wide switch (TRAINING_ENABLED)."""
    if feature == 'training':
        from training.access import training_on
        if not training_on():
            return False
    return has_feature_access(user, feature, LEVEL_VIEW)


def visible_to(user, section):
    """True when the role can view at least one area of the section."""
    return any(feature_on(user, feature) for feature in section.features)


def holds(section, item):
    """True when an attention item belongs to the section's page."""
    if section is None:
        return True
    if item.kind == 'calendar':
        # A general calendar item shows where it was put, or everywhere.
        return getattr(item, 'section', '') in ('', section.key)
    if item.kind == 'document':
        # A horse's document is Yard; an owner's (no horse) is Office.
        return (item.horse_id is not None) == (section.key == 'yard')
    return item.kind in section.kinds


# ── Phase 4: the home page (docs/SECTION_DASHBOARDS_PLAN.md 8) ──

def home_section(user):
    """The one section a role can open, or None.

    A role that can see exactly one section (a bookkeeper: Office only; a
    groom: Yard only) opens on that section's page: ``/``, signing in and
    "access denied" all go there. Every other role keeps the main
    dashboard. A role without the dashboard has no section page either.
    """
    if not getattr(user, 'is_authenticated', False):
        return None
    if not has_feature_access(user, 'dashboard', LEVEL_VIEW):
        return None
    shown = [section for section in SECTIONS.values() if visible_to(user, section)]
    return shown[0] if len(shown) == 1 else None


def home_url(user):
    """The address of the person's home page: their one section's page, or
    the main dashboard."""
    from django.urls import reverse

    section = home_section(user)
    return reverse(section.url_name) if section else reverse('dashboard')
