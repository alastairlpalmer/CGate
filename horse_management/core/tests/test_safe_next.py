"""``core.views._next.safe_next``: the one check of ``?next=``.

Health and Training used to have their own copies of it.
"""

from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.models import Horse
from core.roles_testutils import make_user_with_access
from core.views._next import safe_next

OUTSIDE = 'https://evil.example/'


class SafeNextTests(SimpleTestCase):
    def setUp(self):
        self.requests = RequestFactory()

    def test_a_page_of_this_site_is_followed(self):
        for target in ('/horses/?q=a#b', 'http://testserver/horses/'):
            self.assertEqual(safe_next(self.requests.get('/', {'next': target}), '/back/'), target)
            self.assertEqual(safe_next(self.requests.post('/', {'next': target}), '/back/'), target)

    def test_the_form_wins_over_the_address(self):
        request = self.requests.post('/?next=/address/', {'next': '/form/'})
        self.assertEqual(safe_next(request, '/back/'), '/form/')

    def test_another_site_is_not_followed(self):
        for target in (OUTSIDE, '//evil.example/', '/\\evil.example/', 'javascript:alert(1)', ''):
            self.assertEqual(safe_next(self.requests.get('/', {'next': target}), '/back/'), '/back/', target)
        self.assertEqual(safe_next(self.requests.get('/'), '/back/'), '/back/')

    def test_a_secure_page_does_not_go_to_an_insecure_address(self):
        request = self.requests.get('/', {'next': 'http://testserver/horses/'}, secure=True)
        self.assertEqual(safe_next(request, '/back/'), '/back/')


@override_settings(TRAINING_ENABLED=True)
class TrainingNextTests(TestCase):
    def setUp(self):
        self.client.force_login(make_user_with_access('trainer', training='full', horses='view', health='full'))
        self.horse = Horse.objects.create(name='Ballybrook')

    def test_the_log_follows_only_a_page_of_this_site(self):
        url = reverse('training_log_mark')
        self.assertRedirects(self.client.post(url, {'next': '/horses/'}), '/horses/', fetch_redirect_response=False)
        self.assertRedirects(
            self.client.post(url, {'next': OUTSIDE}), reverse('training_log'), fetch_redirect_response=False)

    def test_the_injury_form_does_not_link_to_another_site(self):
        url = reverse('injury_create', args=[self.horse.pk])
        self.assertContains(self.client.get(url, {'next': '/horses/?q=mark'}), '/horses/?q=mark')
        self.assertNotContains(self.client.get(url, {'next': OUTSIDE}), OUTSIDE)
