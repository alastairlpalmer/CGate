"""The app is called EquiTab everywhere a user can see its name.

The sidebar and the phone header show the product name, not the yard's
business name: that name is for invoices and emails to owners.
"""

from django.test import TestCase
from django.urls import reverse

from core.models import BusinessSettings
from core.roles_testutils import make_admin
from organisations.models import DEFAULT_ORGANISATION_ID


class AppNameTests(TestCase):
    def setUp(self):
        BusinessSettings.objects.update_or_create(
            organisation_id=DEFAULT_ORGANISATION_ID, defaults={'business_name': 'Colgate Farm Livery'},
        )
        self.client.force_login(make_admin())

    def test_the_shell_shows_cgate_not_the_business_name(self):
        body = self.client.get(reverse('horse_list')).content.decode()
        self.assertIn('Horses - EquiTab</title>', body)
        # The sidebar shows the EquiTab logo, named EquiTab for a screen reader.
        self.assertIn('alt="EquiTab"', body)
        self.assertNotIn('Colgate Farm Livery', body)
        self.assertNotIn('Yardway<', body)

    def test_the_sign_in_page_says_cgate(self):
        self.client.logout()
        body = self.client.get(reverse('login')).content.decode()
        self.assertIn('Sign in - EquiTab', body)
        self.assertNotIn('>Yardway<', body)


class FaviconCacheTests(TestCase):
    """The icons have a version in their address, so a browser does not
    keep an old icon (the files are cached for a year)."""

    def test_the_icon_links_have_a_version(self):
        self.client.force_login(make_admin())
        body = self.client.get(reverse('horse_list')).content.decode()
        self.assertRegex(body, r'rel="icon" type="image/svg\+xml" href="[^"]*favicon\.svg\?v=')
        self.assertRegex(body, r'rel="apple-touch-icon" href="[^"]*apple-touch-icon\.png\?v=')

    def test_favicon_ico_goes_to_the_icon(self):
        response = self.client.get('/favicon.ico')
        self.assertEqual(response.status_code, 302)
        self.assertIn('icons/favicon-32.png?v=', response['Location'])
