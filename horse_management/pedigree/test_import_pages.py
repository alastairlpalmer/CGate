"""The review of an import, one page of rows at a time.

Pre-launch review, money and records: the review form had every row on
one page, with one box for each proposed change. A file of about 67 or
more new horses made a form of over 1,000 fields, which Django refuses
(400), so Apply, Save my choices and Discard all failed and the import
stayed open for good. Now the form holds 25 rows, and Discard sends no
ticks at all.
"""

import re

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from core.models import Horse
from core.roles_testutils import make_admin
from pedigree import sheet
from pedigree.import_views import REVIEW_PAGE_ROWS
from pedigree.models import ImportBatch, ProposedChange

from .test_imports import csv_bytes

HORSES = 70


def full_row(i):
    """A new horse with a value in every column but UELN: about 14 changes."""
    return (f'Horse {i:03d},Registered {i:03d},GB,2015,g,bay,Cob,Sire {i:03d},Dam {i:03d},Damsire {i:03d},'
            f'{826098000100000 + i},,P{i:05d},Weatherbys,Star,15.2')


def fields_a_browser_sends(html):
    """Names in the page's main form that a browser sends on Apply."""
    form = html.split('id="discard-form"', 1)[1].split('<form', 1)[1]
    names = re.findall(r'<input type="hidden" name="([^"]+)"', form)
    names += re.findall(r'<input type="checkbox" name="([^"]+)"[^>]* checked', form)
    names += re.findall(r'<select[^>]* name="([^"]+)"', form)
    names += re.findall(r'<input type="radio" name="([^"]+)"[^>]* checked', form)
    return names


class LargeImportTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        raw = csv_bytes(*[full_row(i) for i in range(HORSES)])
        self.client.post(reverse('records_imports'), {'file': SimpleUploadedFile('horses.csv', raw, 'text/csv')})
        self.batch = ImportBatch.objects.get()
        self.review = reverse('records_import_review', args=[self.batch.pk])

    def page_data(self, number, **more):
        """The ticks of one page as they stand, as the browser sends them."""
        rows = list(self.batch.rows.order_by('number', 'pk'))[(number - 1) * REVIEW_PAGE_ROWS:number * REVIEW_PAGE_ROWS]
        data = {'page': str(number), **more}
        for row in rows:
            if row.create_new:
                data[f'create_{row.pk}'] = 'on'
            for change in row.changes.all():
                if change.accept:
                    data[f'accept_{change.pk}'] = 'on'
                if change.choice:
                    data[f'choice_{change.pk}'] = change.choice
        return data

    def test_the_whole_import_is_too_big_for_one_form(self):
        """The reason for pages: all the ticks together pass Django's limit."""
        ticks = ProposedChange.objects.filter(row__batch=self.batch, accept=True).count()
        self.assertGreater(ticks + HORSES, settings.DATA_UPLOAD_MAX_NUMBER_FIELDS)

    def test_a_page_holds_25_rows_and_stays_under_the_limit(self):
        response = self.client.get(self.review)
        self.assertEqual(len(response.context['rows']), REVIEW_PAGE_ROWS)
        self.assertEqual(response.context['row_count'], HORSES)
        self.assertContains(response, 'Rows 1 to 25 of 70 · page 1 of 3')
        self.assertContains(response, f'{HORSES} rows,')
        sent = fields_a_browser_sends(response.content.decode())
        self.assertIn('page', sent)
        self.assertLess(len(sent), settings.DATA_UPLOAD_MAX_NUMBER_FIELDS // 2)

    def test_the_last_page_has_the_rest(self):
        response = self.client.get(self.review, {'page': 3})
        self.assertEqual(len(response.context['rows']), HORSES - 2 * REVIEW_PAGE_ROWS)
        self.assertContains(response, 'Rows 51 to 70 of 70')
        self.assertNotContains(response, 'Next rows')

    def test_discard_sends_no_ticks(self):
        html = self.client.get(self.review).content.decode()
        discard_form = html.split('id="discard-form"', 1)[1].split('</form>', 1)[0]
        self.assertEqual(re.findall(r'name="([^"]+)"', discard_form), ['csrfmiddlewaretoken', 'action'])
        self.assertIn('form="discard-form"', html)
        response = self.client.post(self.review, {'action': 'discard'}, follow=True)
        self.assertContains(response, 'Discarded. Nothing was changed.')
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.status, ImportBatch.Status.DISCARDED)
        self.assertEqual(Horse.objects.count(), 0)

    def test_saving_one_page_keeps_the_ticks_of_the_other_pages(self):
        first = self.batch.rows.order_by('number').first()
        unticked = first.changes.filter(accept=True).first()
        data = self.page_data(1, action='save')
        del data[f'accept_{unticked.pk}']
        response = self.client.post(self.review, data, follow=True)
        self.assertContains(response, 'Your choices are saved.')
        unticked.refresh_from_db()
        self.assertFalse(unticked.accept)
        on_other_pages = ProposedChange.objects.filter(row__batch=self.batch, row__number__gt=first.number + 24)
        self.assertTrue(on_other_pages.exists())
        self.assertFalse(on_other_pages.filter(accept=False).exists())

    def test_going_to_another_page_saves_this_one_first(self):
        last_on_page_2 = list(self.batch.rows.order_by('number'))[2 * REVIEW_PAGE_ROWS - 1]
        unticked = last_on_page_2.changes.filter(accept=True).first()
        data = self.page_data(2, goto='3')
        del data[f'accept_{unticked.pk}']
        response = self.client.post(self.review, data)
        self.assertRedirects(response, f'{self.review}?page=3')
        unticked.refresh_from_db()
        self.assertFalse(unticked.accept)

    def test_a_save_stays_on_its_page(self):
        response = self.client.post(self.review, self.page_data(2, action='save'))
        self.assertRedirects(response, f'{self.review}?page=2')

    def test_apply_from_one_page_applies_every_page(self):
        first = self.batch.rows.order_by('number').first()
        colour = first.changes.get(target='colour')
        data = self.page_data(1, action='apply')
        del data[f'accept_{colour.pk}']
        for name in list(data):
            if name.startswith('choice_'):
                del data[name]
        for change in ProposedChange.objects.filter(row__batch=self.batch, target__startswith='pedigree.'):
            # New pedigree names: nothing to choose.
            self.assertTrue(change.choice or not change.choice_ids, change.label)
        response = self.client.post(self.review, data, follow=True)
        self.assertContains(response, f'Applied. {HORSES} horses changed, {HORSES} new.')
        self.assertEqual(Horse.objects.count(), HORSES)
        self.assertEqual(Horse.objects.get(name='Horse 000').color, '')
        self.assertEqual(Horse.objects.get(name='Horse 069').color, 'bay')
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.status, ImportBatch.Status.APPLIED)

    def test_an_applied_import_shows_its_pages_as_links(self):
        self.client.post(self.review, self.page_data(1, action='apply'))
        response = self.client.get(self.review, {'page': 2})
        self.assertContains(response, 'href="?page=3"')
        self.assertNotContains(response, 'name="goto"')
        self.assertNotContains(response, 'id="discard-form"')


class SmallImportTests(TestCase):
    def test_one_page_has_no_page_buttons(self):
        self.client.force_login(make_admin())
        raw = csv_bytes(full_row(1), full_row(2))
        self.client.post(reverse('records_imports'), {'file': SimpleUploadedFile('horses.csv', raw, 'text/csv')})
        response = self.client.get(reverse('records_import_review', args=[ImportBatch.objects.get().pk]))
        self.assertNotContains(response, 'data-testid="row-pages"')
        self.assertNotContains(response, 'data-testid="pages-note"')
        self.assertContains(response, '2 rows,')


class RowLimitTests(TestCase):
    def test_a_file_over_the_limit_is_refused_with_the_reason(self):
        raw = csv_bytes(*[f'Horse {i},,,,,,,,,,,,,,,' for i in range(sheet.MAX_ROWS + 1)])
        with self.assertRaisesMessage(sheet.SheetError, f'more than {sheet.MAX_ROWS} rows'):
            sheet.read(raw)
