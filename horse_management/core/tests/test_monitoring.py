"""Sentry error monitoring, and what it must not send.

The app holds owner names, email addresses, postal addresses and invoice
figures. An error report that carries those copies personal data to a third
party with no record of it going, so the scrubbing here is the point of the
feature as much as the reporting is.
"""

import re

from django.test import SimpleTestCase, override_settings
from django.urls import path

from core import monitoring

FAKE_DSN = 'https://examplePublicKey@o0.ingest.sentry.io/0'

# Personal data in a request (WhatSentrySendsTests). Kept here, away from
# _failing_view: Sentry sends a few lines of source code around an error,
# and those lines must not hold the data the test looks for.
OWNER_FORM = b'name=Hannah+Ellis&email=hannah%40example.com'
PERSONAL = ('Hannah', 'hannah', '203.0.113.9', '198.51.100.7', '198.51.100.8', 's3ss10n', 'forest')


class InitTests(SimpleTestCase):
    def test_no_dsn_means_sentry_is_not_started(self):
        """Local runs and the test suite must send nothing anywhere."""
        self.assertFalse(monitoring.init(dsn=''))
        self.assertFalse(monitoring.init(dsn=None))

    def test_a_dsn_starts_sentry(self):
        self.assertTrue(monitoring.init(dsn=FAKE_DSN))
        # Leave no client behind for the rest of the suite.
        import sentry_sdk
        sentry_sdk.init(dsn='')

    def test_no_request_bodies_and_no_local_variables(self):
        from unittest import mock

        with mock.patch('sentry_sdk.init') as init:
            monitoring.init(dsn=FAKE_DSN)
        options = init.call_args.kwargs
        self.assertEqual(options['max_request_body_size'], 'never')
        collect = options['data_collection']
        self.assertFalse(collect['user_info'])
        self.assertEqual(collect['cookies'], {'mode': 'off'})
        self.assertEqual(collect['http_bodies'], [])
        self.assertEqual(collect['url_query_params'], {'mode': 'off'})
        self.assertFalse(collect['stack_frame_variables'])
        self.assertFalse(collect['database_query_data'])
        self.assertFalse(collect['queues'])
        self.assertEqual(collect['http_headers']['request']['mode'], 'allowlist')


def _failing_view(environ, start_response):
    """Fails while a local variable holds what the person typed."""
    typed = environ['QUERY_STRING']  # noqa: F841
    raise RuntimeError('boom')


def _failing_django_view(request):
    """Fails after Django has read the form that was posted."""
    posted = request.POST.dict()  # noqa: F841
    raise RuntimeError('boom')


urlpatterns = [path('owners/', _failing_django_view)]


class WhatSentrySendsTests(SimpleTestCase):
    """An error in a request, through the real SDK: the event that would
    leave this app has none of the request's personal data."""

    def capture(self, app, environ):
        import sentry_sdk
        from unittest import mock

        events = []

        class Keep(sentry_sdk.transport.Transport):
            def capture_envelope(self, envelope):
                event = envelope.get_event()
                if event is not None:
                    events.append(event)

        real_init = sentry_sdk.init
        with mock.patch('sentry_sdk.init', side_effect=lambda **kw: real_init(transport=Keep(), **kw)):
            monitoring.init(dsn=FAKE_DSN)
        try:
            try:
                app(environ, lambda *args: None)
            except RuntimeError:
                pass  # a plain WSGI app raises; Django answers with a 500
            sentry_sdk.flush()
        finally:
            sentry_sdk.init(dsn='')
        self.assertEqual(len(events), 1)
        return events[0]

    def test_an_error_in_a_request_sends_no_personal_data(self):
        import io
        import json

        from sentry_sdk.integrations.wsgi import SentryWsgiMiddleware

        body = OWNER_FORM
        event = self.capture(SentryWsgiMiddleware(_failing_view), {
            'REQUEST_METHOD': 'POST',
            'PATH_INFO': '/owners/',
            'QUERY_STRING': 'q=Hannah+Ellis',
            'SERVER_NAME': 'testserver',
            'SERVER_PORT': '80',
            'wsgi.url_scheme': 'http',
            'wsgi.input': io.BytesIO(body),
            'CONTENT_LENGTH': str(len(body)),
            'CONTENT_TYPE': 'application/x-www-form-urlencoded',
            'REMOTE_ADDR': '203.0.113.9',
            'HTTP_X_FORWARDED_FOR': '198.51.100.7',
            'HTTP_X_REAL_IP': '198.51.100.8',
            'HTTP_COOKIE': 'sessionid=s3ss10n; theme=forest',
            'HTTP_REFERER': 'http://testserver/owners/?q=Hannah+Ellis',
            'HTTP_USER_AGENT': 'TestPhone/1.0',
        })
        sent = json.dumps(event)
        for personal in PERSONAL:
            self.assertNotIn(personal, sent)
        self.assertNotIn('user', event)
        self.assertEqual(event['request']['url'], 'http://testserver/owners/')
        # An allowed header still helps to find the fault.
        self.assertEqual(event['request']['headers']['User-Agent'], 'TestPhone/1.0')
        frames = event['exception']['values'][-1]['stacktrace']['frames']
        self.assertTrue(frames)
        self.assertFalse(any('vars' in frame for frame in frames))

    @override_settings(ROOT_URLCONF='core.tests.test_monitoring', MIDDLEWARE=[])
    def test_django_does_not_send_the_posted_form(self):
        """Django's own handler reads the request body; Sentry must not."""
        import io
        import json

        from django.core.handlers.wsgi import WSGIHandler

        body = OWNER_FORM
        event = self.capture(WSGIHandler(), {
            'REQUEST_METHOD': 'POST',
            'PATH_INFO': '/owners/',
            'SERVER_NAME': 'testserver',
            'SERVER_PORT': '80',
            'wsgi.url_scheme': 'http',
            'wsgi.input': io.BytesIO(body),
            'CONTENT_LENGTH': str(len(body)),
            'CONTENT_TYPE': 'application/x-www-form-urlencoded',
            'REMOTE_ADDR': '203.0.113.9',
        })
        sent = json.dumps(event)
        for personal in PERSONAL:
            self.assertNotIn(personal, sent)
        self.assertNotIn('data', event['request'])


class PrivateLinkTests(SimpleTestCase):
    """The key in the address of a private link does not leave the app."""

    KEY = 'Ab3-_xYz' * 4

    def private_addresses(self):
        """Each address of the app with a text key or token in it. A regex
        address is not one: the search engines' key file is public."""
        from django.urls import get_resolver
        from django.urls.resolvers import RoutePattern

        def walk(resolver, before):
            for entry in resolver.url_patterns:
                address = before + str(entry.pattern)
                if hasattr(entry, 'url_patterns'):
                    if entry.app_name != 'admin':
                        yield from walk(entry, address)
                elif isinstance(entry.pattern, RoutePattern) and re.search(r'<(str:)?(key|token)>', address):
                    yield address

        return list(walk(get_resolver(), '/'))

    def test_the_key_of_each_private_address_is_masked(self):
        addresses = self.private_addresses()
        self.assertGreaterEqual(len(addresses), 12)
        for pattern in addresses:
            address = re.sub(r'<(str:)?(key|token)>', self.KEY, pattern)
            address = re.sub(r'<[^>]+>', '7', address)
            with self.subTest(address=pattern):
                event = monitoring.before_send({
                    'request': {'url': f'https://yard.example{address}?a=1'},
                    'logentry': {'message': f'Not Found: {address}'},
                    'breadcrumbs': {'values': [{'message': f'GET {address}'}]},
                }, {})
                self.assertNotIn(self.KEY, str(event))
                self.assertIn(monitoring.MASK, event['request']['url'])

    def test_other_addresses_and_patterns_stay(self):
        for text in ('https://yard.example/horses/12/edit/', '/farrier/who/', '/pay/{key}/', '/o/<str:key>/',
                     '/accounts/reset/<uidb64>/<token>/', '/accounts/reset/done/', '/app/t/views.py'):
            with self.subTest(text=text):
                self.assertEqual(monitoring._scrub(text), text)

    def sent(self, work):
        """What the real SDK sends for ``work()``: [(type, text)]."""
        import sentry_sdk
        from unittest import mock

        items = []

        class Keep(sentry_sdk.transport.Transport):
            def capture_envelope(self, envelope):
                items.extend((item.type, item.get_bytes().decode()) for item in envelope.items)

        real_init = sentry_sdk.init
        with mock.patch('sentry_sdk.init', side_effect=lambda **kw: real_init(transport=Keep(), **kw)):
            monitoring.init(dsn=FAKE_DSN, traces_sample_rate=1.0)
        try:
            work()
            sentry_sdk.flush()
        finally:
            sentry_sdk.init(dsn='')
        return items

    def test_request_timings_use_the_same_rule(self):
        import sentry_sdk

        def work():
            with sentry_sdk.traces.start_span(name=f'GET /pay/{self.KEY}/') as span:
                span.set_attribute('url.full', f'https://yard.example/o/{self.KEY}/')

        items = self.sent(work)
        self.assertEqual([kind for kind, _ in items], ['span'])
        self.assertIn('/pay/[Filtered]/', items[0][1])
        self.assertNotIn(self.KEY, items[0][1])

    def test_log_lines_are_not_sent(self):
        import logging

        log = logging.getLogger('invoicing')

        def work():
            log.info('A line for %s', 'hannah@example.com')
            log.warning('A warning')

        with self.assertLogs(log, 'INFO'):
            self.assertEqual(self.sent(work), [])

    def test_an_error_in_the_log_is_still_reported(self):
        import logging

        log = logging.getLogger('invoicing')
        with self.assertLogs(log, 'ERROR'):
            items = self.sent(lambda: log.error('A task failed'))
        self.assertEqual([kind for kind, _ in items], ['event'])
        self.assertIn('A task failed', items[0][1])


class SensitiveKeyTests(SimpleTestCase):
    def test_this_apps_own_secrets_are_recognised(self):
        for key in (
            'SECRET_KEY', 'FIELD_ENCRYPTION_KEYS', 'DATABASE_URL',
            'XERO_CLIENT_SECRET', 'EMAIL_HOST_PASSWORD', 'access_token',
            'refresh_token', 'oauth_state', 'CELERY_BROKER_URL',
        ):
            with self.subTest(key=key):
                self.assertTrue(monitoring._is_sensitive(key))

    def test_variants_the_exact_list_would_miss(self):
        for key in (
            'xero_refresh_token', 'db_password', 'MY_API_KEY',
            'stripe_secret', 'Authorization',
        ):
            with self.subTest(key=key):
                self.assertTrue(monitoring._is_sensitive(key))

    def test_ordinary_keys_are_left_alone(self):
        """Over-scrubbing makes a report useless to debug from."""
        for key in ('horse_id', 'invoice_number', 'url', 'status_code'):
            with self.subTest(key=key):
                self.assertFalse(monitoring._is_sensitive(key))

    def test_a_non_string_key_does_not_raise(self):
        self.assertFalse(monitoring._is_sensitive(3))
        self.assertFalse(monitoring._is_sensitive(None))


class ScrubTests(SimpleTestCase):
    def test_secrets_are_masked_at_any_depth(self):
        """A traceback frame holds local variables, so a secret can sit
        several levels inside the event structure."""
        event = {
            'exception': {'values': [{'stacktrace': {'frames': [{
                'vars': {
                    'SECRET_KEY': 'the-real-key',
                    'horse_name': 'Dobbin',
                },
            }]}}]},
        }
        scrubbed = monitoring._scrub(event)
        frame = scrubbed['exception']['values'][0]['stacktrace']['frames'][0]
        self.assertEqual(frame['vars']['SECRET_KEY'], monitoring.MASK)
        self.assertEqual(frame['vars']['horse_name'], 'Dobbin')

    def test_lists_and_tuples_are_walked(self):
        event = {'extra': [{'refresh_token': 'abc'}, ('x', {'password': 'p'})]}
        scrubbed = monitoring._scrub(event)
        self.assertEqual(scrubbed['extra'][0]['refresh_token'], monitoring.MASK)
        self.assertEqual(scrubbed['extra'][1][1]['password'], monitoring.MASK)

    def test_a_deeply_nested_structure_terminates(self):
        """Depth limit: a self-referencing repr must not hang the process
        that is already handling an error."""
        event = current = {}
        for _ in range(200):
            current['next'] = {}
            current = current['next']
        monitoring._scrub(event)  # must return, not recurse forever


class QueryStringTests(SimpleTestCase):
    def test_the_query_string_is_dropped_from_the_url(self):
        """The search box puts owner and horse names into ?q=."""
        event = {'request': {
            'url': 'https://yardway.example/horses/?q=Jane+Smith',
            'query_string': 'q=Jane+Smith',
        }}
        cleaned = monitoring._strip_query_string(event)
        self.assertEqual(cleaned['request']['url'], 'https://yardway.example/horses/')
        self.assertNotIn('query_string', cleaned['request'])

    def test_a_url_without_a_query_string_is_unchanged(self):
        event = {'request': {'url': 'https://yardway.example/horses/'}}
        self.assertEqual(
            monitoring._strip_query_string(event)['request']['url'],
            'https://yardway.example/horses/',
        )

    def test_an_event_with_no_request_is_fine(self):
        self.assertEqual(monitoring._strip_query_string({}), {})


class BeforeSendTests(SimpleTestCase):
    def test_it_scrubs_and_strips_in_one_pass(self):
        event = {
            'request': {'url': 'https://yardway.example/search/?q=Dobbin'},
            'extra': {'DATABASE_URL': 'postgres://user:pass@host/db'},
        }
        sent = monitoring.before_send(event, hint={})
        self.assertEqual(sent['request']['url'], 'https://yardway.example/search/')
        self.assertEqual(sent['extra']['DATABASE_URL'], monitoring.MASK)

    def test_a_failure_inside_scrubbing_drops_the_event(self):
        """Dropping one report loses information. Sending an unscrubbed one
        could leak a live credential, so the failure must fail closed."""
        original = monitoring._scrub
        monitoring._scrub = lambda *a, **kw: (_ for _ in ()).throw(RuntimeError('boom'))
        try:
            with self.assertLogs('core.monitoring', level='ERROR'):
                self.assertIsNone(monitoring.before_send({'a': 1}, hint={}))
        finally:
            monitoring._scrub = original
