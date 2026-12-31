"""The two-yard leak test (multi-tenancy wave 1, step 4).

Yard A has a row of each yard model, with a marker in each text field
(organisations/testing.py). The Administrator of yard B opens every page
of the app. No page may show the marker: a page that shows it shows yard
A's data to yard B.

A page with a number in its address (``/horses/<pk>/``) is opened with the
number 1: the id of yard A's row of each model (``reset_sequences``). So a
detail page of yard A's row must not open for yard B either.

The test needs no knowledge of each page: a new page is in the test on
the day it is added.
"""

import re
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.color import no_style
from django.db import connection
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver, reverse
from django.urls.converters import IntConverter

from core.models import Role
from core.roles_testutils import assign_role
from organisations.context import organisation_context
from organisations.models import Organisation
from organisations.testing import fill_yard

MARKER = 'Zqxa'
PW = 'horse-yard-2026'

# The random CSRF token in the page's hx-headers and in each form. 64
# letters and digits hold the marker's four letters by chance in about one
# run of the test in 50, and that is not yard A's data.
CSRF_TOKEN = re.compile(r'(X-CSRFToken": "|name="csrfmiddlewaretoken" value=")[A-Za-z0-9]{64}(?=")')

# Pages that end the session, or go to another site.
NOT_OPENED = {
    'logout', 'sign_out_other_devices', 'google_start', 'google_callback',
    'google_disconnect', 'mfa_disable',
}
NOT_OPENED_NAMESPACES = {'admin', 'djdt'}


def _patterns(resolver=None, namespace='', converters=None):
    """(name, converters) of each named page, with its namespace."""
    resolver = resolver or get_resolver()
    for entry in resolver.url_patterns:
        found = {**(converters or {}), **getattr(entry.pattern, 'converters', {})}
        if isinstance(entry, URLResolver):
            if entry.namespace in NOT_OPENED_NAMESPACES:
                continue
            inner = f'{namespace}{entry.namespace}:' if entry.namespace else namespace
            yield from _patterns(entry, inner, found)
        elif isinstance(entry, URLPattern) and entry.name:
            yield f'{namespace}{entry.name}', found


def pages():
    """The address of each page that takes no value, or only numbers."""
    seen = set()
    for name, converters in _patterns():
        if name.split(':')[-1] in NOT_OPENED:
            continue
        if any(not isinstance(c, IntConverter) for c in converters.values()):
            continue
        try:
            url = reverse(name, kwargs={key: 1 for key in converters})
        except Exception:
            continue  # a regex page, or one with values the route does not show
        if url not in seen:
            seen.add(url)
            yield url


def _move_id_counters_past_existing_rows():
    """``reset_sequences`` starts each id counter at 1, also for a table
    that already has rows (organisation 1 is made again after each flush).
    Postgres would then give a new row an id that is in use. SQLite needs
    nothing: it starts after the largest id."""
    statements = connection.ops.sequence_reset_sql(no_style(), apps.get_models())
    with connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)


def _body(response):
    if getattr(response, 'streaming', False):
        if getattr(response, 'file_to_stream', None) is not None:
            return ''
        return b''.join(response.streaming_content).decode('utf-8', 'ignore')
    return response.content.decode('utf-8', 'ignore')


def shows_marker(body):
    return MARKER.lower() in CSRF_TOKEN.sub(r'\1', body).lower()


class MarkerTests(SimpleTestCase):
    def test_a_csrf_token_is_not_the_marker(self):
        token = 'zQxA'.ljust(64, 'b')
        self.assertFalse(shows_marker(f'<body hx-headers=\'{{"X-CSRFToken": "{token}"}}\'>'))
        self.assertFalse(shows_marker(f'<input type="hidden" name="csrfmiddlewaretoken" value="{token}">'))

    def test_all_other_text_with_the_marker_is_found(self):
        self.assertTrue(shows_marker(f'<input name="name" value="{MARKER.ljust(64, "b")}">'))
        self.assertTrue(shows_marker(f'<td>{MARKER} horse</td>'))


@override_settings(ORGANISATION_SCOPE='quiet')
class TwoYardLeakTests(TransactionTestCase):
    # Each table starts at id 1, so yard A's row of each model is number 1.
    reset_sequences = True

    def setUp(self):
        _move_id_counters_past_existing_rows()
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name="Yard B", slug="yard-b")
        User = get_user_model()
        person_a = User.objects.create_user(
            'person-a', f'{MARKER.lower()}-person@example.com', PW, first_name=MARKER)
        with organisation_context(self.yard_a):
            self.made, self.refused = fill_yard(MARKER, person_a)
        with organisation_context(self.yard_b):
            self.admin_b = assign_role(
                User.objects.create_user('admin-b', 'admin-b@example.com', PW),
                Role.objects.create(name="Administrator of yard B", is_system=True),
            )

    def crawl(self, person, yard):
        """Open every page as ``person`` in ``yard``: (pages with the marker,
        pages that failed, how many pages answered 200)."""
        self.client.force_login(person)
        shown, errors, ok = [], [], 0
        with patch('organisations.middleware.organisation_id_for_request', return_value=yard.pk):
            for url in pages():
                try:
                    response = self.client.get(url)
                except Exception as error:  # a page that fails in this yard
                    errors.append(f'{url}: {type(error).__name__}: {error}'[:300])
                    continue
                ok += response.status_code == 200
                if shows_marker(_body(response)):
                    shown.append(f'{url} ({response.status_code})')
        return shown, errors, ok

    def test_yard_b_sees_none_of_yard_a_s_data(self):
        # Every yard model has a row in yard A: the test covers each one.
        self.assertEqual(self.refused, {})
        leaks, errors, ok = self.crawl(self.admin_b, self.yard_b)
        self.assertEqual(leaks, [])
        self.assertEqual(errors, [])
        # The pages opened, not only a sign-in page or a refusal. (A page of
        # one of yard A's rows answers 404 to yard B.)
        self.assertGreater(ok, 120)

    def test_yard_a_sees_its_own_data(self):
        # The control: the marker is found where yard A's data is shown.
        with organisation_context(self.yard_a):
            admin_a = assign_role(
                get_user_model().objects.create_user('admin-a', 'admin-a@example.com', PW),
                Role.objects.create(name="Administrator", is_system=True),
            )
        shown, errors, ok = self.crawl(admin_a, self.yard_a)
        self.assertEqual(errors, [])
        self.assertGreater(len(shown), 100)
        for url in ('/settings/audit/', '/settings/tasks/'):
            self.assertTrue(any(line.startswith(f'{url} ') for line in shown), url)
