"""The owner's page: the order of its sections, the Documents pop-out, the
picture's menu and the switch for the Updates box."""

from datetime import date
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Document, Horse, Owner
from core.owner_pictures import picture_of
from core.roles_testutils import make_admin, make_user_with_access
from invoicing.models import Invoice
from racing.models import RacingColours

SHEET = {'headers': {'HX-Request': 'true', 'HX-Target': 'popup-body'}}


class OwnerPageBase(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create(name='Hollow Oak Stud Ltd', email='office@example.com')
        self.url = reverse('owner_detail', args=[self.owner.pk])
        self.client.force_login(make_admin())

    def page(self):
        return self.client.get(self.url).content.decode()


class SectionTests(OwnerPageBase):
    def test_the_money_is_first_and_the_horses_are_last(self):
        body = self.page()
        places = [body.index(mark) for mark in (
            'class="summary-strip"', 'id="owner-credit"', 'id="owner-invoices"', 'id="owner-horses"', 'id="history"')]
        self.assertEqual(places, sorted(places))

    def test_the_newest_five_invoices_and_a_link_to_the_rest(self):
        for month in range(1, 8):
            Invoice.objects.create(
                owner=self.owner, invoice_number=f'LAY-{month}', period_start=date(2026, month, 1),
                period_end=date(2026, month, 28), subtotal=Decimal('10'), total=Decimal('10'),
                due_date=date(2026, month, 28))
        body = self.page()
        self.assertEqual(body.split('data-testid="owner-invoices"')[1].split('</table>')[0].count('class="link tap-pad"'), 5)
        self.assertIn('See all 7', body)
        self.assertIn(f'{reverse("invoice_list")}?owner={self.owner.pk}', body)

    def test_a_role_with_no_money_access_sees_no_money(self):
        self.client.force_login(make_user_with_access('viewer', owners='view'))
        body = self.page()
        for mark in ('id="owner-credit"', 'id="owner-invoices"', 'id="owner-unbilled"'):
            self.assertNotIn(mark, body)
        self.assertIn('id="owner-contact"', body)


class DocumentsSheetTests(OwnerPageBase):
    def setUp(self):
        super().setUp()
        self.sheet = reverse('owner_documents', args=[self.owner.pk])
        self.doc = Document.objects.create(
            owner=self.owner, doc_type='insurance', title='Yard cover', expiry_date=date(2020, 1, 1),
            file=SimpleUploadedFile('cover.pdf', b'%PDF-1.4', content_type='application/pdf'))
        self.addCleanup(self.doc.file.delete, save=False)

    def test_the_button_opens_the_sheet_and_says_what_expired(self):
        body = self.page()
        self.assertIn(f'hx-get="{self.sheet}" hx-target="#popup-body"', body)
        self.assertIn('1 expired', body)
        self.assertNotIn('Yard cover', body)

    def test_the_sheet_and_the_page(self):
        sheet = self.client.get(self.sheet, **SHEET)
        self.assertContains(sheet, 'Yard cover')
        self.assertNotContains(sheet, '<html')
        self.assertContains(self.client.get(self.sheet), '<h1 class="page-title">Documents</h1>')

    def test_a_delete_in_the_sheet_closes_it(self):
        response = self.client.post(reverse('document_delete', args=[self.doc.pk]), **SHEET)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Trigger'], 'popup:saved')
        self.assertFalse(Document.objects.exists())

    def test_view_access_reads_and_cannot_change(self):
        self.client.force_login(make_user_with_access('viewer', owners='view'))
        sheet = self.client.get(self.sheet, **SHEET)
        self.assertContains(sheet, 'Yard cover')
        self.assertNotContains(sheet, reverse('document_delete', args=[self.doc.pk]))
        self.client.force_login(make_user_with_access('groom', horses='view'))
        self.assertNotEqual(self.client.get(self.sheet).status_code, 200)


class PictureMenuTests(OwnerPageBase):
    def setUp(self):
        super().setUp()
        self.show = reverse('owner_picture_show', args=[self.owner.pk])

    def add_both(self):
        RacingColours.objects.create(owner=self.owner, body='royal_blue', sleeves='red', cap='white')
        Owner.objects.filter(pk=self.owner.pk).update(picture='org/1/owners/pictures/x.jpg')

    def kind(self):
        return picture_of(Owner.objects.get(pk=self.owner.pk)).kind

    def test_the_menu_has_the_picture_and_the_colours(self):
        body = self.page()
        self.assertIn('Add a profile picture', body)
        self.assertIn('Create racing colours', body)
        self.assertNotIn('data-testid="owner-picture-show"', body)

    def test_with_both_the_menu_chooses_which_one_shows(self):
        self.add_both()
        self.assertEqual(self.kind(), 'picture')
        self.assertIn('data-testid="owner-picture-show"', self.page())
        self.client.post(self.show, {'show': 'colours'})
        self.assertEqual(self.kind(), 'colours')
        self.client.post(self.show, {'show': 'picture'})
        self.assertEqual(self.kind(), 'picture')

    def test_the_picture_shows_again_when_the_colours_go(self):
        self.add_both()
        self.client.post(self.show, {'show': 'colours'})
        RacingColours.objects.all().delete()
        self.assertEqual(self.kind(), 'picture')

    def test_view_access_cannot_choose(self):
        self.add_both()
        self.client.force_login(make_user_with_access('viewer', owners='view'))
        self.assertNotIn('data-testid="owner-picture-show"', self.page())
        self.client.post(self.show, {'show': 'colours'})
        self.assertEqual(self.kind(), 'picture')


@override_settings(OWNER_UPDATES_ENABLED=True)
class UpdatesSwitchTests(OwnerPageBase):
    def test_edit_has_the_switch_and_it_hides_the_box(self):
        self.assertIn('data-testid="owner-updates"', self.page())
        edit = reverse('owner_update', args=[self.owner.pk])
        form = self.client.get(edit, **SHEET).content.decode()
        self.assertIn('name="show_updates"', form)
        self.assertIn('switch-track', form)
        self.client.post(edit, {'name': self.owner.name, 'email': self.owner.email, 'email_health_reminders': 'on'})
        self.assertNotIn('data-testid="owner-updates"', self.page())
        self.client.post(edit, {'name': self.owner.name, 'email': self.owner.email, 'show_updates': 'on'})
        self.assertIn('data-testid="owner-updates"', self.page())

    def test_with_the_box_off_the_links_can_still_be_stopped(self):
        from owner_updates.models import OwnerLink
        OwnerLink.objects.create(owner=self.owner, horse=Horse.objects.create(name='Comet'))
        self.assertEqual(self.page().count('data-testid="stop-links"'), 1)
        Owner.objects.filter(pk=self.owner.pk).update(show_updates=False)
        self.assertEqual(self.page().count('data-testid="stop-links"'), 1)

    @override_settings(OWNER_UPDATES_ENABLED=False)
    def test_no_switch_when_the_app_has_no_updates(self):
        self.assertNotContains(self.client.get(reverse('owner_update', args=[self.owner.pk])), 'show_updates')
