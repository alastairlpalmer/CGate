"""The modules that platform staff switch on or off for each yard.

The first part of the module registry (docs/MODULES_PLAN.md, step 4).
Each module has:

- a field on ``Organisation``: on or off for that yard. Only platform staff
  change it, on the yard's page in the Django admin (Organisations). The
  yard's history keeps who changed it, and when. The yard's own people
  cannot change it.
- a server switch in settings.py: off turns the module off in every yard,
  whatever the yard's field says.

``module_on(key)`` reads the current yard's field (organisation 1's with no
current yard, as the yard settings do: organisations/yard_settings.py):

- in a request, from the yard row that the middleware loaded for the
  request (``request_yard``): no query, and a change shows on the next page;
- else (a task, a command) from the cache: the fields are cached for each
  yard for CACHE_SECONDS. A save of the yard clears its key in this process
  at once; another process sees the change when its copy runs out.
"""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache

CACHE_SECONDS = 60


@dataclass(frozen=True)
class Module:
    key: str
    name: str
    # The BooleanField on Organisation.
    field: str
    # The server switch in settings.py.
    setting: str


MODULES = (
    Module('racing', 'Racing', 'racing_enabled', 'RACING_ENABLED'),
    Module('training', 'Training', 'training_enabled', 'TRAINING_ENABLED'),
)
BY_KEY = {module.key: module for module in MODULES}

# The yard row that the request loaded (organisations/middleware.py).
_request_yard = ContextVar('cgate_request_yard', default=None)


@contextmanager
def request_yard(organisation):
    """While the block runs, ``module_on`` reads ``organisation`` (a loaded
    Organisation, or None) with no query when it is the current yard."""
    token = _request_yard.set(organisation)
    try:
        yield
    finally:
        _request_yard.reset(token)


def cache_key(organisation_id):
    """One key for each yard: yard B never gets yard A's modules."""
    return f'yard_modules:{organisation_id}'


def _fields_of(organisation_id):
    """{field: on} of the yard's modules: from the cache, or one query."""
    def load():
        from .models import Organisation

        fields = [module.field for module in MODULES]
        row = Organisation.objects.filter(pk=organisation_id).values(*fields).first()
        return row or dict.fromkeys(fields, False)
    try:
        return cache.get_or_set(cache_key(organisation_id), load, CACHE_SECONDS)
    except Exception:  # noqa: BLE001 - a cache problem must not take a page down
        return load()


def module_on(key, organisation_id=None):
    """Is the module ``key`` on for the yard (the current yard by default)?

    Both must be on: the server switch and the yard's field.
    """
    module = BY_KEY[key]
    if not getattr(settings, module.setting, False):
        return False
    if organisation_id is None:
        from .fields import yard_or_default_id

        organisation_id = yard_or_default_id()
    row = _request_yard.get()
    if row is not None and row.pk == organisation_id:
        return bool(getattr(row, module.field, False))
    return bool(_fields_of(organisation_id).get(module.field, False))


def clear_cache(organisation_id):
    cache.delete(cache_key(organisation_id))
