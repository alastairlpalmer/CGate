"""The Dashboard's list of what needs doing, kept between page loads.

``attention.collect`` asks about 30 queries of the database: every kind of
record that can need doing. The Dashboard asks for it on each open, and
going back to the Dashboard from another page opens it again. So the list
is kept in the cache, for a person and a day, and used again until
something in the yard changes. It is the list of the whole yard:
``attention.at_site`` takes one site from it.

"Something changes" is the yard's *version*, a value in the cache that a
change gives a new value:

* any save or delete of a yard's record (a signal, ``bump_for``), and
* any request that may change data (not GET or HEAD) in the yard
  (``core.middleware.DashboardChangeMiddleware``), which also covers
  ``QuerySet.update`` in a view, which sends no signal.

A change made outside a request with ``QuerySet.update`` (a nightly task)
shows at the latest after ``KEEP_SECONDS``.

The cache must be one that every web process shares (Redis, CACHE_URL).
With the per-process default (local memory) a change in one process would
not reach the others, so the list is then not kept
(``settings.DASHBOARD_KEEP_SECONDS`` is 0).
"""

import uuid

from django.conf import settings
from django.core.cache import cache

# Apps whose rows never change what needs doing, and are written on every
# request or every sign-in: a change to them keeps the list.
UNRELATED_APPS = frozenset({
    'sessions', 'admin', 'axes', 'otp_totp', 'otp_static', 'django_otp',
    'notifications', 'contenttypes', 'django_celery_beat', 'django_celery_results',
})


def keep_seconds():
    return getattr(settings, 'DASHBOARD_KEEP_SECONDS', 0)


def _version_key(organisation_id):
    return f'dashboard-version:{organisation_id or "all"}'


def bump(organisation_id=None):
    """A change in the yard (``None``: a change to no yard, such as a
    person's account, which can change any yard's list)."""
    if keep_seconds():
        cache.set(_version_key(organisation_id), uuid.uuid4().hex, None)


def _versions(organisation_id):
    found = cache.get_many([_version_key(organisation_id), _version_key(None)])
    return found.get(_version_key(organisation_id), ''), found.get(_version_key(None), '')


def collect(user, *, today, horizon_days):
    """``attention.collect`` of the whole yard for the Dashboard, kept while
    nothing changes."""
    from organisations.context import current_organisation_id

    from . import attention

    seconds = keep_seconds()
    if not seconds:
        return attention.collect(user, today=today, horizon_days=horizon_days)
    organisation_id = current_organisation_id()
    key = 'dashboard-attention:{}:{}:{}:{}:{}:{}'.format(
        organisation_id, *_versions(organisation_id), user.pk, today.isoformat(), horizon_days,
    )
    items = cache.get(key)
    if items is None:
        items = attention.collect(user, today=today, horizon_days=horizon_days)
        cache.set(key, items, seconds)
    return items


def bump_for(sender, instance, **kwargs):
    """A signal receiver: a record was saved or deleted."""
    if not keep_seconds():
        return
    meta = getattr(sender, '_meta', None)
    if meta is None or meta.app_label in UNRELATED_APPS or meta.model_name.startswith('historical'):
        return
    bump(getattr(instance, 'organisation_id', None))


def bump_after_write(request):
    """After a request that may have changed data."""
    if keep_seconds() and request.method not in ('GET', 'HEAD', 'OPTIONS'):
        from organisations.context import current_organisation_id

        bump(current_organisation_id())
