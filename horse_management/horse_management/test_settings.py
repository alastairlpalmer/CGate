"""Test-only settings.

Skips migrations entirely and builds tables directly from model state via
syncdb — much faster than replaying the migration history for every test
run. (A historical migration-graph issue that blocked fresh ``migrate``
runs has since been fixed; ``migrate`` from an empty DB works.)

Usage:
    DJANGO_SETTINGS_MODULE=horse_management.test_settings python manage.py test
"""

from .settings import *  # noqa: F401, F403


class _DisableMigrations(dict):
    def __contains__(self, _):
        return True

    def __getitem__(self, _):
        return None

    def setdefault(self, *args, **kwargs):
        return None


MIGRATION_MODULES = _DisableMigrations()

# In-memory DB — fast, isolated, cleaned up automatically.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Analytics must never fire from a test run, whatever is in the environment.
POSTHOG_API_KEY = ''

# The passport scan must never call the API from a test run. Its tests set a
# made-up key and replace the call (core/tests/test_passport_scan.py).
ANTHROPIC_API_KEY = ''
GROQ_API_KEY = ''

# django-axes off by default in tests.
#
# ``Client.login()`` calls ``authenticate()`` with no request object, and
# AxesStandaloneBackend refuses to run without one — that would break every
# existing test that signs a user in that way, for no security benefit.
#
# The lockout behaviour itself is covered in core/tests/test_login_lockout.py,
# which turns axes back on with @override_settings and drives the real
# sign-in *view* (which does pass a request, exactly as a browser does).
AXES_ENABLED = False

# Run queued tasks inline so the async bulk-send path is exercised without
# a broker. INVOICE_SEND_ASYNC stays on so tests cover the queued code.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
INVOICE_SEND_ASYNC = True

# Two-step sign-in is not required of administrators in tests, for the same
# reason axes is off: almost every test signs in with Client.force_login()
# and has no authenticator app. The requirement itself is covered in
# core/tests/test_account_security.py, which turns it back on.
MFA_REQUIRED_FOR_ADMINS = False

# A query on yard data with no current organisation is not logged in the
# tests: most tests read and write rows outside a request. The yard
# manager's own tests turn the log, and the strict mode, back on
# (organisations/tests/test_managers.py).
ORGANISATION_SCOPE = 'quiet'

# Barns and stables are built and tested ahead of being switched on.
BARNS_ENABLED = True

# Training is built and tested ahead of being switched on.
TRAINING_ENABLED = True

# Racing (colours, door tags) is built and tested ahead of being switched on.
RACING_ENABLED = True

# Uploads made by tests go to a temporary folder, removed when the run
# ends, never into the real media folder (pre-launch review: a test run
# left files there). Each test that needs a fixed folder still overrides it.
import atexit as _atexit
import shutil as _shutil
import tempfile as _tempfile

MEDIA_ROOT = _tempfile.mkdtemp(prefix='cgate-test-media-')
_atexit.register(_shutil.rmtree, MEDIA_ROOT, ignore_errors=True)

# The tests run in one process, so the Dashboard's kept list is right with
# the local-memory cache, and the tests check that a change shows at once.
DASHBOARD_KEEP_SECONDS = 300
