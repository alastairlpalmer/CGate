"""The public privacy policy page and its link on the sign-in page."""

from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import BusinessSettings
from core.roles_testutils import make_user_with_access


class PrivacyPageTests(TestCase):
    def test_anyone_can_open_it_without_signing_in(self):
        response = self.client.get(reverse('privacy_policy'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h1 class="text-3xl font-bold font-heading mb-2">Privacy policy</h1>', html=False)

    def test_it_is_at_slash_privacy(self):
        self.assertEqual(reverse('privacy_policy'), '/privacy/')

    def _oakfield(self):
        business = BusinessSettings.get_settings()
        business.business_name = 'Oakfield Livery'
        business.email = 'office@oakfield.example'
        business.save()

    def test_a_signed_in_person_sees_their_yard_as_the_controller(self):
        self._oakfield()
        self.client.force_login(make_user_with_access('basic', horses='view'))
        response = self.client.get(reverse('privacy_policy'))
        self.assertContains(response, 'Oakfield Livery is the data controller')
        self.assertContains(response, 'mailto:office@oakfield.example')

    @override_settings(PLATFORM_SUPPORT_EMAIL='help@cgate.example')
    def test_a_visitor_with_no_yard_does_not_see_the_first_yard(self):
        # Organisation 1 is one yard among many: it is not the controller
        # of the data of the others.
        self._oakfield()
        response = self.client.get(reverse('privacy_policy'))
        self.assertNotContains(response, 'Oakfield')
        self.assertNotContains(response, 'office@oakfield.example')
        self.assertContains(response, 'Each yard is the data controller')
        self.assertContains(response, 'mailto:help@cgate.example')

    def test_it_has_the_google_limited_use_statement(self):
        response = self.client.get(reverse('privacy_policy'))
        self.assertContains(response, 'Limited Use requirements')

    def test_the_sign_in_page_links_to_it(self):
        response = self.client.get(reverse('login'))
        self.assertContains(response, f'href="{reverse("privacy_policy")}"')

    def test_the_settings_page_links_to_it_for_any_signed_in_user(self):
        self.client.force_login(make_user_with_access('basic', horses='view'))
        response = self.client.get(reverse('app_settings'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'href="{reverse("privacy_policy")}"')
