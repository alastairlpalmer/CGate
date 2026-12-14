"""Template values for the yard switcher (wave 2, step 5)."""

from .models import Membership


def yards(request):
    """``current_yard``: the name of the request's yard. ``other_yards``:
    the person's other yards, as (id, name), for the switcher. Only a
    person in more than one yard sees the switcher."""
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return {}
    current = getattr(request, 'organisation_id', None)
    # The middleware keeps them (organisations/middleware.py); else one
    # query for each request, however many templates.
    rows = getattr(request, '_cgate_yards', None)
    if rows is None:
        rows = request._cgate_yards = list(
            Membership.objects.filter(user_id=user.pk)
            .order_by('pk')
            .values_list('organisation_id', 'organisation__name')
        )
    names = dict(rows)
    others = sorted(((pk, name) for pk, name in rows if pk != current), key=lambda row: row[1])
    support = getattr(request, '_cgate_support', None)
    if support is not None:
        return {'current_yard': support['yard'], 'other_yards': [], 'support_login': support}
    return {'current_yard': names.get(current, ''), 'other_yards': others}
