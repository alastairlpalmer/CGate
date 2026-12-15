"""The 3 groups of the sidebar: Yard, Manage and Office
(docs/SECTION_DASHBOARDS_PLAN.md, section 11).

A group has no page of its own. A click on its name opens the first page
of the group that the role can open, in the sidebar's order: Yard opens
Horses, Manage opens Training and Office opens Owners, or the next page
when the role cannot open that one. This table says, for each group:

- ``features``: the access areas it covers. A role that can view one of
  them sees the group. Charges alone gives the farrier visits, but no Yard
  group (R6).
- ``pages``: its pages in the sidebar's order, each as ``(feature,
  url name)``. Farrier is a Yard page for a role with Charges and no
  Health; with Health, Health comes first.

The sidebar (templates/includes/_sidebar.html) shows the same pages with
the same rules. Every role with the Dashboard opens on the Dashboard; a
role without it opens on its first page (``home_url``).
"""

from __future__ import annotations

from dataclasses import dataclass

from django.urls import reverse

from .permissions import LEVEL_VIEW, has_feature_access


@dataclass(frozen=True)
class Section:
    key: str
    label: str
    features: tuple
    pages: tuple


SECTIONS = {
    'yard': Section(
        key='yard',
        label='Yard',
        features=('horses', 'locations', 'health', 'feed'),
        pages=(
            ('horses', 'horse_list'),
            ('locations', 'location_list'),
            ('health', 'health_dashboard'),
            ('charges', 'farrier_list'),
            ('feed', 'feed_dashboard'),
        ),
    ),
    'manage': Section(
        key='manage',
        label='Manage',
        features=('training', 'breeding'),
        pages=(
            ('training', 'training_home'),
            ('breeding', 'breeding_list'),
        ),
    ),
    # Staff and Staff hours (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1 and
    # S2). Never charge_requests: a groom with Request charges would get an
    # Office group with no page in it. Not finances: its charts are on the
    # Dashboard now, so it has no Office page.
    'office': Section(
        key='office',
        label='Office',
        features=('owners', 'invoices', 'charges', 'costs', 'staff', 'staff_hours'),
        pages=(
            ('owners', 'owner_list'),
            ('invoices', 'invoice_list'),
            ('charges', 'charge_list'),
            ('costs', 'costs_list'),
            ('staff', 'staff_list'),
            ('staff_hours', 'staff_hours'),
        ),
    ),
}


def get(key):
    """The Section for ``key``, or None."""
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


def first_url(user, key):
    """The address that a click on the group's name opens: the first page
    of the group that the role can open, or '' when the role has no such
    group."""
    section = get(key)
    if section is None or not getattr(user, 'is_authenticated', False):
        return ''
    if not visible_to(user, section):
        return ''
    for feature, url_name in section.pages:
        if feature_on(user, feature):
            return reverse(url_name)
    return ''


def home_url(user):
    """The person's first page: the Dashboard; for a role without it, the
    first page of its first group; failing that, Settings, which always
    shows at least the Account section."""
    if has_feature_access(user, 'dashboard', LEVEL_VIEW):
        return reverse('dashboard')
    for key in SECTIONS:
        url = first_url(user, key)
        if url:
            return url
    return reverse('app_settings')
