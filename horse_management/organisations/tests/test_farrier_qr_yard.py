"""A farrier QR code sign-in is for the yard of the code
(organisations/middleware.py, ``organisation_id_for_request``)."""

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from billing.models import ServiceProvider
from core import tag_links
from core.models import Horse, Role
from core.roles_testutils import make_user_with_access
from health import farrier
from organisations.context import organisation_context
from organisations.middleware import SESSION_KEY
from organisations.models import Membership, Organisation
from organisations.roles import set_role

TODAY_URL = reverse('farrier:today')


class FarrierQRYardTests(TestCase):

    def setUp(self):
        cache.clear()  # the rate limit counts live in the cache
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        # Sam is the farrier of yard A, and works in the office of yard B.
        with organisation_context(self.yard_a):
            self.sam = make_user_with_access(username='sam', farrier_portal='full')
            self.provider = ServiceProvider.objects.create(
                name='Sam Shoe', provider_type=ServiceProvider.ProviderType.FARRIER, user=self.sam)
            self.who_url = reverse('farrier:who_token', args=[farrier.qr_token()])
        with organisation_context(self.yard_b):
            set_role(self.sam, Role.objects.create(name='Office B', access={'dashboard': 'full', 'horses': 'full'}))
            self.horse = Horse.objects.create(name='Bramble')
            self.scan_url = reverse('horse_scan', args=[tag_links.key_for(self.horse)])
        self.horse_url = reverse('horse_detail', args=[self.horse.pk])

    def pick_name(self):
        self.client.post(self.who_url, {'provider': self.provider.pk})
        self.assertEqual(self.client.get(TODAY_URL).status_code, 200)

    def put_in_session(self, yard_id):
        session = self.client.session
        if yard_id is None:
            del session[SESSION_KEY]
        else:
            session[SESSION_KEY] = yard_id
        session.save()

    def test_a_farrier_of_the_second_yard_only_stays_signed_in(self):
        with organisation_context(self.yard_b):
            kim = make_user_with_access(username='kim', farrier_portal='full')
            provider = ServiceProvider.objects.create(
                name='Kim Shoe', provider_type=ServiceProvider.ProviderType.FARRIER, user=kim)
            who_url = reverse('farrier:who_token', args=[farrier.qr_token()])
        self.client.post(who_url, {'provider': provider.pk})
        self.assertEqual(self.client.get(TODAY_URL).status_code, 200)
        self.assertRedirects(self.client.get(self.horse_url), TODAY_URL, fetch_redirect_response=False)
        self.assertEqual(self.client.get(TODAY_URL).status_code, 200)

    def test_the_session_ends_when_the_yard_of_the_code_switches_the_farrier_off(self):
        # Sam is a farrier in both yards, and signed in from the code of yard A.
        with organisation_context(self.yard_b):
            set_role(self.sam, Role.objects.create(name='Farrier B', access={'farrier_portal': 'full'}))
            ServiceProvider.objects.create(
                name='Sam Shoe', provider_type=ServiceProvider.ProviderType.FARRIER, user=self.sam)
        self.pick_name()
        ServiceProvider.objects.filter(pk=self.provider.pk).update(is_active=False)
        self.client.get(TODAY_URL)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_a_door_tag_of_another_yard_shows_the_visitor_page(self):
        self.pick_name()
        response = self.client.get(self.scan_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'tag_scan/guest.html')
        self.assertEqual(self.client.session[SESSION_KEY], self.yard_a.pk)
        self.assertRedirects(self.client.get(self.horse_url), TODAY_URL, fetch_redirect_response=False)
        self.assertEqual(self.client.get(TODAY_URL).status_code, 200)  # still signed in

    def test_the_session_ends_outside_its_yard(self):
        self.pick_name()
        self.put_in_session(self.yard_b.pk)
        self.assertNotContains(self.client.get(self.horse_url, follow=True), 'Bramble')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_the_session_ends_when_the_farrier_leaves_the_yard(self):
        self.pick_name()
        Membership.objects.filter(user=self.sam, organisation=self.yard_a).delete()
        self.assertNotContains(self.client.get(self.horse_url, follow=True), 'Bramble')
        self.assertRedirects(self.client.get(TODAY_URL), reverse('farrier:who'), fetch_redirect_response=False)

    def test_a_session_with_no_yard_in_it_still_works(self):
        self.pick_name()
        self.put_in_session(None)
        self.assertEqual(self.client.get(TODAY_URL).status_code, 200)
        self.assertRedirects(self.client.get(self.horse_url), TODAY_URL, fetch_redirect_response=False)

    def test_a_password_sign_in_still_reaches_both_yards(self):
        self.client.login(username='sam', password='pw')
        self.put_in_session(self.yard_a.pk)
        self.assertEqual(self.client.get(TODAY_URL).status_code, 200)
        response = self.client.get(self.scan_url)
        self.assertRedirects(response, self.horse_url + '?scan=1', fetch_redirect_response=False)
        self.assertContains(self.client.get(self.horse_url), 'Bramble')
