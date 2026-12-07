"""The one site choice of a person (docs/SECTION_DASHBOARDS_PLAN.md 0.2).

The dashboard and the Locations page read and write the same value, on the
person's preference (``DashboardPreference.site``). Before, the dashboard
kept it there and Locations kept its own in the session, so after the first
choice a change on one page did not change the other.

The values:

- ``''``: no choice yet. Each page has its own default: the dashboard
  shows every site, Locations shows the yard's default site.
- ``ALL``: All sites.
- ``NONE``: the locations with no site. Only Locations offers it; the
  dashboard shows every site for it.
- a site name: that site.

No site name starts with "_" (core.views.locations.LocationListView), so
the two markers cannot be a site.
"""

ALL = '_all'
NONE = '_none'


def saved(user):
    """The person's saved choice, or '' when there is none. Reads only: a
    person with no preference row yet does not get one here."""
    from .models import DashboardPreference

    pref = DashboardPreference.objects.filter(user=user).only('site').first()
    return pref.site if pref else ''


def save(user, value, pref=None):
    """Save ``value`` (a site name, ``ALL`` or ``NONE``) as the choice.
    ``pref`` saves a query for a caller that has the row already."""
    from .models import DashboardPreference

    if pref is None:
        pref = DashboardPreference.get_for(user)
    if pref.site != value:
        pref.site = value
        pref.save(update_fields=['site', 'updated_at'])
    return pref
