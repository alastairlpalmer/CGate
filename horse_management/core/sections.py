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
        }),
        kinds=frozenset({
            'vaccination', 'farrier', 'worming', 'vet', 'egg_count', 'document',
            'departure', 'departure_expected', 'feed', 'capacity', 'calendar',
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
        features=('owners', 'invoices', 'charges', 'costs', 'finances'),
        collectors=frozenset({'invoice', 'rate', 'document', 'calendar'}),
        kinds=frozenset({'invoice', 'rate', 'document', 'calendar'}),
        timeline=frozenset({'charges', 'invoices'}),
        widgets=('metrics', 'upcoming', 'activity', 'charts'),
    ),
}

# Parts of a section page that are not dashboard widgets, with the access
# area each needs: the Office page's revenue and capacity charts.
PAGE_PARTS = {'charts': 'finances'}

# The choices of CalendarEntry.section: where a general calendar item shows.
# Blank: on the main dashboard and every section page.
CALENDAR_CHOICES = (('', 'Every page'),) + tuple((key, s.label) for key, s in SECTIONS.items())


def get(key):
    """The Section for ``key``, or None (the main dashboard, or no such section)."""
    return SECTIONS.get(key or '')


def visible_to(user, section):
    """True when the role can view at least one area of the section."""
    return any(has_feature_access(user, feature, LEVEL_VIEW) for feature in section.features)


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
