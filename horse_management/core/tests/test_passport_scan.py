"""The passport scan on Add horse (core/passport_scan.py, docs/PASSPORT_SCAN.md).

The horse here is made up. No test calls the API: the client gets a stand-in
for the network, so the request is still built and checked by the SDK.
"""

import io
import json
from datetime import date
from unittest import mock

import anthropic
import httpx2
import requests
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core import passport_scan
from core.models import BusinessSettings, Document, Horse
from core.roles_testutils import make_superuser, make_user_with_access

TODAY = date(2026, 12, 26)
KEY = override_settings(ANTHROPIC_API_KEY='test-key')
GROQ = override_settings(GROQ_API_KEY='groq-key')


def answer(**changes):
    """What the model says about a Weatherbys page: a colt that was gelded."""
    data = {
        'is_horse_passport': True,
        'registered_name': 'COPPER RIDGE (GB)', 'country_of_birth': 'GB',
        'sire_name': 'HIGHLAND STAR (IRE)', 'dam_name': 'STARLIT ROSE (GB)',
        'sex': 'gelding', 'sex_first_printed': 'colt',
        'colour': 'bay', 'colour_as_printed': 'Bay',
        'date_of_birth': '2019-04-12', 'ueln': '8260GB45000001T',
        'microchip': '985 101 045 000 001', 'passport_number': '',
        'passport_issuer': 'WEATHERBYS', 'breed': '', 'breeder': '',
        'markings': {
            'head': 'Whorl at eye level.', 'left_fore': 'None.', 'right_fore': 'None.',
            'left_hind': 'White to fetlock.', 'right_hind': 'None.', 'body': '', 'other': '',
        },
        'unsure': [],
    }
    data.update(changes)
    return data


def photo(name='passport.jpg', size=(60, 40), exif=None):
    out = io.BytesIO()
    extra = {'exif': exif} if exif else {}
    Image.new('RGB', size, (240, 240, 235)).save(out, 'JPEG', **extra)
    return SimpleUploadedFile(name, out.getvalue(), content_type='image/jpeg')


class FormValuesTests(SimpleTestCase):

    def read(self, **changes):
        return passport_scan.form_values(answer(**changes), today=TODAY)

    def test_a_front_page_fills_the_form(self):
        self.assertEqual(self.read()['values'], {
            'name': 'Copper Ridge', 'registered_name': 'Copper Ridge', 'country_of_birth': 'GB',
            'sire_name': 'Highland Star (IRE)', 'dam_name': 'Starlit Rose (GB)',
            'sex': 'gelding', 'color': 'bay', 'date_of_birth': '2019-04-12',
            'ueln': '8260GB45000001T', 'microchip': '985101045000001', 'passport_issuer': 'Weatherbys',
            'markings': 'Head: Whorl at eye level.\nLeft fore: None.\nRight fore: None.\n'
                        'Left hind: White to fetlock.\nRight hind: None.',
        })

    def test_a_changed_sex_is_a_check(self):
        self.assertEqual(self.read()['checks'],
                         {'sex': 'The passport was printed with Colt and changed to Gelding.'})

    def test_an_old_colt_or_filly_is_a_check(self):
        self.assertIn('a gelding or a stallion', self.read(sex='colt')['checks']['sex'])
        self.assertIn('a mare', self.read(sex='filly', sex_first_printed='filly')['checks']['sex'])
        young = self.read(sex='colt', date_of_birth='2024-04-12')
        self.assertEqual(young['values']['sex'], 'colt')
        self.assertNotIn('sex', young['checks'])

    def test_the_country_comes_from_the_name_when_the_page_has_no_other(self):
        self.assertEqual(self.read(country_of_birth='')['values']['country_of_birth'], 'GB')
        self.assertEqual(self.read(country_of_birth='Great Britain')['values']['country_of_birth'], 'GB')

    def test_a_year_only_goes_in_the_year_box(self):
        values = self.read(date_of_birth='2011')['values']
        self.assertEqual(values['foaled_year'], '2011')
        self.assertNotIn('date_of_birth', values)

    def test_a_date_that_cannot_be_right_is_not_used(self):
        for bad in ('2031-01-01', '29 Apr', '2019-13-40', '1019-04-12'):
            result = self.read(date_of_birth=bad)
            self.assertNotIn('date_of_birth', result['values'], bad)
            self.assertIn(bad, result['checks']['date_of_birth'])

    def test_a_number_of_the_wrong_length_is_a_check(self):
        result = self.read(microchip='98510104500000', ueln='8260GB4500')
        self.assertEqual(result['values']['microchip'], '98510104500000')
        self.assertIn('14 characters', result['checks']['microchip'])
        self.assertIn('10 characters', result['checks']['ueln'])
        self.assertNotIn('ueln', self.read(ueln='8260GB450000012345')['values'])

    def test_what_the_model_is_not_sure_of_is_a_check(self):
        result = self.read(unsure=[
            {'field': 'microchip', 'reason': 'The last digit is under glare.'},
            {'field': 'not_a_box', 'reason': 'x'},
        ])
        self.assertEqual(result['checks']['microchip'], 'The last digit is under glare.')
        self.assertNotIn('not_a_box', result['checks'])

    def test_empty_details_do_not_reach_the_form(self):
        self.assertNotIn('passport_number', self.read()['values'])
        self.assertNotIn('breed', self.read()['values'])

    def test_names_in_capitals_become_normal_names(self):
        for raw, tidy in (("WILLOW O'MALLEY", "Willow O'Malley"), ("ROSIE'S LAD", "Rosie's Lad"),
                          ('Avicii', 'Avicii'), ('SEA-THE-STARS', 'Sea-The-Stars')):
            self.assertEqual(passport_scan.tidy_name(raw), tidy)


@KEY
class AskTests(SimpleTestCase):
    """The request, and each way it can fail."""

    def ask(self, reply=None, stop='end_turn', status=200, error=None):
        self.requests = []

        def handler(request):
            self.requests.append(json.loads(request.content))
            if error:
                raise error
            if status != 200:
                return httpx2.Response(status, json={'type': 'error', 'error': {'type': 'x', 'message': 'x'}})
            return httpx2.Response(200, json={
                'id': 'msg_1', 'type': 'message', 'role': 'assistant', 'model': 'claude-opus-5-6',
                'content': [{'type': 'text', 'text': json.dumps(answer()) if reply is None else reply}],
                'stop_reason': stop, 'stop_sequence': None,
                'usage': {'input_tokens': 10, 'output_tokens': 10},
            })

        client = anthropic.Anthropic(
            api_key='test-key', base_url='https://api.anthropic.com', max_retries=0,
            http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handler)))
        with mock.patch.object(passport_scan, '_client', return_value=client):
            return passport_scan.ask(b'jpeg')

    def test_it_sends_the_photo_and_the_schema(self):
        self.assertEqual(self.ask()['microchip'], '985 101 045 000 001')
        sent = self.requests[0]
        self.assertEqual(sent['model'], 'claude-opus-5-6')
        self.assertEqual(sent['messages'][0]['content'][0]['source']['media_type'], 'image/jpeg')
        self.assertEqual(sent['output_config']['format']['schema'], passport_scan.SCHEMA)

    def test_each_failure_is_a_message_for_the_person(self):
        for case in (
            {'status': 401}, {'status': 400}, {'status': 429}, {'status': 529},
            {'error': httpx2.ConnectError('x')}, {'error': httpx2.ReadTimeout('x')},
            {'stop': 'refusal'}, {'stop': 'max_tokens'}, {'stop': 'schema_enforcement_failed'},
            {'reply': '{"cut'}, {'reply': ''},
        ):
            with self.subTest(case), self.assertLogs('core.passport_scan'), \
                    self.assertRaises(passport_scan.ScanError):
                self.ask(**case)

    def test_the_client_goes_to_the_api_with_the_key_of_the_app(self):
        with mock.patch.dict('os.environ', {'ANTHROPIC_BASE_URL': 'https://elsewhere.example'}):
            client = passport_scan._client()
        self.assertEqual(client.api_key, 'test-key')
        self.assertEqual(client.base_url.host, 'api.anthropic.com')

    def test_the_photo_is_upright_with_no_place_in_it(self):
        exif = Image.Exif()
        exif[0x0112] = 6  # held sideways
        exif.get_ifd(0x8825)[1] = 'N'
        sent = Image.open(io.BytesIO(passport_scan._jpeg(photo(size=(60, 40), exif=exif))))
        self.assertEqual(sent.size, (40, 60))
        self.assertFalse(sent.getexif())


@GROQ
class AskGroqTests(SimpleTestCase):
    """The request to Groq, and each way it can fail."""

    def ask(self, reply=None, reason='stop', status=200, body=None, headers=None, error=None):
        if body is None:
            body = {'choices': [{'message': {'content': json.dumps(answer()) if reply is None else reply},
                                 'finish_reason': reason}],
                    'usage': {'prompt_tokens': 10, 'completion_tokens': 10}}
        response = requests.Response()
        response.status_code = status
        response._content = body if isinstance(body, bytes) else json.dumps(body).encode()
        response.headers.update(headers or {})
        with mock.patch.object(passport_scan.requests, 'post', return_value=response, side_effect=error) as self.post:
            return passport_scan.ask(b'jpeg')

    def test_it_sends_the_photo_and_the_schema_to_groq(self):
        with override_settings(ANTHROPIC_API_KEY='test-key'):  # Groq comes first
            self.assertEqual(self.ask()['microchip'], '985 101 045 000 001')
        self.assertEqual(self.post.call_args.args, ('https://api.groq.com/openai/v1/chat/completions',))
        sent = self.post.call_args.kwargs
        self.assertEqual(sent['headers'], {'Authorization': 'Bearer groq-key'})
        self.assertEqual(sent['json']['model'], 'qwen/qwen3.8-27b')
        self.assertEqual(sent['json']['messages'][1]['content'][1]['image_url']['url'],
                         'data:image/jpeg;base64,anBlZw==')
        self.assertEqual(sent['json']['response_format']['json_schema']['schema'], passport_scan.SCHEMA)
        self.assertTrue(sent['json']['response_format']['json_schema']['strict'])

    def test_a_scan_stays_below_the_tokens_of_one_minute(self):
        # 8,000 a minute on the free plan. A photo is 2,048, and about 3
        # characters make a token at worst.
        self.ask()
        sent = self.post.call_args.kwargs['json']
        text = len(passport_scan.INSTRUCTIONS) + len(json.dumps(passport_scan.SCHEMA))
        self.assertLess(2048 + text / 3 + sent['max_completion_tokens'], 8000)

    def test_each_failure_is_a_message_for_the_person(self):
        for case in (
            {'status': 401}, {'status': 400, 'body': {'error': 'x'}}, {'status': 404}, {'status': 413},
            {'status': 429}, {'status': 503, 'body': b'<html>'}, {'status': 302},
            {'error': requests.ConnectionError('x')}, {'error': requests.Timeout('x')},
            {'body': {}}, {'body': []}, {'body': {'choices': []}},
            {'reason': 'length'}, {'reply': '{"cut'}, {'reply': '[]'}, {'reply': ''},
        ):
            with self.subTest(case), self.assertLogs('core.passport_scan'), \
                    self.assertRaises(passport_scan.ScanError):
                self.ask(**case)

    def test_the_log_has_the_reason_but_not_the_horse(self):
        body = {'error': {'message': 'Bad schema', 'code': 'json_validate_failed',
                          'failed_generation': 'COPPER RIDGE'}}
        with self.assertLogs('core.passport_scan') as logs, self.assertRaises(passport_scan.ScanError):
            self.ask(status=400, body=body)
        self.assertIn('Bad schema', logs.output[0])
        self.assertNotIn('COPPER', ' '.join(logs.output))

    def test_a_reached_limit_says_how_long_to_wait(self):
        for wait, text in (('7.4', 'in 7 seconds'), ('60', 'in 60 seconds'), ('90', 'in a minute'),
                           ('30000', 'limit for now'), ('soon', 'in a minute')):
            with self.subTest(wait), self.assertLogs('core.passport_scan'), \
                    self.assertRaisesMessage(passport_scan.ScanError, text):
                self.ask(status=429, headers={'retry-after': wait})

    def test_a_person_always_compares_the_chip(self):
        with mock.patch.object(passport_scan, 'ask', return_value=answer()):
            self.assertIn('each digit', passport_scan.read(photo())['checks']['microchip'])
            with override_settings(GROQ_API_KEY='', ANTHROPIC_API_KEY='test-key'):
                self.assertNotIn('microchip', passport_scan.read(photo())['checks'])


@KEY
class ScanViewTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.boss = make_superuser('boss', 'boss@example.com', 'pw-For-tests-1')

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.switch(True)
        self.client.force_login(self.boss)
        self.url = reverse('horse_passport_scan')

    def switch(self, on):
        business = BusinessSettings.get_settings()
        business.read_passports = on
        business.save()

    def scan(self, *pages, reply=None):
        with mock.patch.object(passport_scan, 'ask', return_value=reply or answer()) as self.ask:
            return self.client.post(self.url, {'passport_pages': pages or [photo()]})

    def test_a_scan_answers_the_values_and_saves_nothing(self):
        response = self.scan()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['values']['microchip'], '985101045000001')
        self.assertFalse(Horse.objects.exists())
        self.assertFalse(Document.objects.exists())

    def test_a_photo_of_something_else(self):
        response = self.scan(reply=answer(is_horse_passport=False))
        self.assertEqual(response.status_code, 422)
        self.assertIn('does not look like a horse passport', response.json()['error'])

    def test_a_file_that_is_not_a_photo_is_not_sent(self):
        for bad in (SimpleUploadedFile('a.jpg', b'<html>'), SimpleUploadedFile('a.pdf', b'%PDF-1')):
            response = self.scan(bad)
            self.assertEqual(response.status_code, 400)
            self.assertTrue(response.json()['error'])
            self.ask.assert_not_called()

    def test_no_photo_and_two_photos(self):
        self.assertEqual(self.client.post(self.url).status_code, 400)
        self.assertEqual(self.scan(photo(), photo()).status_code, 400)

    def test_it_is_off_when_the_yard_or_the_server_has_it_off(self):
        self.switch(False)
        self.assertEqual(self.scan().status_code, 404)
        self.ask.assert_not_called()
        self.switch(True)
        with override_settings(ANTHROPIC_API_KEY=''):
            self.assertEqual(self.scan().status_code, 404)

    def test_only_a_person_who_can_add_horses(self):
        self.client.force_login(make_user_with_access('viewer', horses='view'))
        self.assertEqual(self.scan().status_code, 403)
        self.ask.assert_not_called()
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    @override_settings(PASSPORT_SCAN_DAILY_LIMIT=1)
    def test_the_daily_limit(self):
        self.assertEqual(self.scan().status_code, 200)
        self.assertEqual(self.scan().status_code, 429)
        self.ask.assert_not_called()

    # ── The Add horse form ──

    def save(self, *pages, **changes):
        data = {'name': 'Copper Ridge', 'has_passport': 'on', 'is_active': 'on',
                'ownership_shares-TOTAL_FORMS': '0', 'ownership_shares-INITIAL_FORMS': '0',
                'passport_pages': pages}
        data.update(changes)
        return self.client.post(reverse('horse_create'), data)

    def test_the_form_shows_the_scan_only_when_it_is_on(self):
        self.assertContains(self.client.get(reverse('horse_create')), 'data-testid="passport-scan"')
        self.switch(False)
        page = self.client.get(reverse('horse_create'))
        self.assertNotContains(page, 'data-testid="passport-scan"')
        self.assertContains(page, 'data-testid="passport-scan-offer"')
        self.client.force_login(make_user_with_access('groom', horses='full'))
        self.assertNotContains(self.client.get(reverse('horse_create')), 'passport-scan')

    def test_the_pages_name_the_company_that_reads_the_photo(self):
        pages = [reverse('horse_create'), reverse('app_settings'), reverse('privacy_policy')]
        for url in pages:
            self.assertContains(self.client.get(url), 'Anthropic')
        with GROQ:
            for url in pages:
                page = self.client.get(url)
                self.assertContains(page, 'Groq')
                self.assertNotContains(page, 'Anthropic')
        with override_settings(ANTHROPIC_API_KEY=''):
            page = self.client.get(reverse('privacy_policy'))
            self.assertNotContains(page, 'Read passports from a photo')

    def test_the_edit_page_has_no_scan(self):
        horse = Horse.objects.create(name='Rosie')
        self.assertNotContains(self.client.get(reverse('horse_update', args=[horse.pk])), 'passport-scan')

    def test_the_photos_are_kept_with_the_new_horse(self):
        self.save(photo(), photo('page-2.jpg'))
        horse = Horse.objects.get()
        documents = Document.objects.filter(horse=horse)
        self.assertEqual([d.doc_type for d in documents], ['passport', 'passport'])
        self.assertEqual({d.uploaded_by for d in documents}, {self.boss})

    def test_a_form_with_no_photo_saves_as_before(self):
        self.save()
        self.assertTrue(Horse.objects.exists())
        self.assertFalse(Document.objects.exists())

    def test_a_bad_photo_stops_the_save_with_a_message(self):
        response = self.save(SimpleUploadedFile('a.jpg', b'<html>'))
        self.assertContains(response, 'not a real .jpg file')
        self.assertFalse(Horse.objects.exists())

    # ── Settings ──

    def test_the_switch_shows_only_with_a_key_and_keeps_its_value_without(self):
        url = reverse('app_settings')
        self.assertContains(self.client.get(url), 'data-testid="settings-read-passports"')
        data = {'save_business': '1', 'business_name': 'Oakfield', 'vat_rate': '0',
                'default_payment_terms': '30', 'invoice_prefix': 'INV'}
        with override_settings(ANTHROPIC_API_KEY=''):
            self.assertNotContains(self.client.get(url), 'data-testid="settings-read-passports"')
            self.client.post(url, data)
            self.assertTrue(BusinessSettings.get_settings().read_passports)
        self.client.post(url, data)
        self.assertFalse(BusinessSettings.get_settings().read_passports)
        self.client.post(url, {**data, 'read_passports': 'on'})
        self.assertTrue(BusinessSettings.get_settings().read_passports)
