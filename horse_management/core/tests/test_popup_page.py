"""A page with a form opens in the pop-up sheet
(core.middleware.PopupPageMiddleware)."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from billing.models import ServiceProvider

SHEET = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class PopupPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser('boss', 'boss@example.com', 'pw-For-tests-1')

    def setUp(self):
        self.client.force_login(self.user)

    def test_a_page_load_gets_the_page(self):
        body = self.client.get(reverse('provider_create')).content.decode()
        self.assertIn('id="main-content"', body)
        self.assertNotIn('class="popup-page"', body)

    def test_the_sheet_gets_the_content_of_the_page_only(self):
        response = self.client.get(reverse('provider_create'), **SHEET)
        body = response.content.decode()
        self.assertTrue(body.startswith('<div class="popup-page"'))
        self.assertNotIn('id="main-content"', body)
        self.assertNotIn('<html', body)
        self.assertIn('form-footer', body)
        # A form in it answers in the sheet, and says that it is in the sheet.
        self.assertIn('hx-target="#popup-body"', body)
        self.assertIn('X-Popup-Page', body)
        # The form of the page names no address: in the sheet it does.
        self.assertIn(f'<form action="{reverse("provider_create")}"', body)
        self.assertEqual(response['Cache-Control'], 'no-store')
        self.assertIn('HX-Target', response['Vary'])

    def test_a_form_with_an_error_stays_in_the_sheet(self):
        response = self.client.post(
            reverse('provider_create'), {'name': ''}, HTTP_X_POPUP_PAGE='1', **SHEET)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.decode().startswith('<div class="popup-page"'))

    def _save(self, current_url):
        return self.client.post(
            reverse('provider_create'),
            {'name': 'Downland Vets', 'provider_type': 'vet', 'is_active': 'on'},
            HTTP_X_POPUP_PAGE='1', HTTP_HX_CURRENT_URL=current_url, **SHEET)

    def test_a_save_that_returns_to_the_same_page_closes_the_sheet(self):
        response = self._save('http://testserver' + reverse('provider_list'))
        self.assertTrue(ServiceProvider.objects.filter(name='Downland Vets').exists())
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Trigger'], 'popup:saved')

    def test_a_save_that_goes_to_a_different_page_opens_that_page(self):
        response = self._save('http://testserver' + reverse('dashboard'))
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Redirect'], reverse('provider_list'))

    def test_a_redirect_without_the_mark_of_the_sheet_is_not_changed(self):
        response = self.client.post(
            reverse('provider_create'),
            {'name': 'Downland Vets', 'provider_type': 'vet', 'is_active': 'on'}, **SHEET)
        self.assertEqual(response.status_code, 302)


class InvoiceCreateSheetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser('boss', 'boss@example.com', 'pw-For-tests-1')

    def test_the_sheet_gets_the_form_and_the_preview(self):
        self.client.force_login(self.user)
        body = self.client.get(reverse('invoice_create'), **SHEET).content.decode()
        self.assertTrue(body.lstrip().startswith('<form') or '<form method="post"' in body[:600])
        self.assertIn('id="preview-content"', body)
        self.assertIn('popup-footer', body)
        self.assertNotIn('popup-page', body)
