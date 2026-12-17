"""The import tool: owners from a spreadsheet (core/owner_import.py)."""

from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core import owner_import
from core.models import AuditEvent, Horse, Owner, OwnerImport, OwnershipShare
from core.roles_testutils import make_admin, make_viewer
from pedigree.imports import owner_of_row
from pedigree.sheet import read as read_horses

FILE = (
    'Client Name,Email Address,Mobile,Address 1,Town,Postcode\n'
    'Amy Cole,AMY@example.com,07700 900101,1 Example Road,Exampleton,ZZ99 9ZZ\n'
    'Ben Cole,ben@example.com,,,,\n'
    ',nobody@example.com,,,,\n'
    'Tom Hart,not-an-email,,,,\n'
    'Amy Cole,other@example.com,,,,\n'
)


class ReadTests(TestCase):

    def test_it_reads_the_columns_by_their_usual_names(self):
        rows, unknown = owner_import.read(FILE.encode())
        self.assertEqual(unknown, [])
        amy = rows[0]
        self.assertEqual(amy.values['name'], 'Amy Cole')
        self.assertEqual(amy.values['email'], 'amy@example.com')
        self.assertEqual(amy.values['phone'], '07700 900101')
        self.assertEqual(amy.values['address'], '1 Example Road\nExampleton\nZZ99 9ZZ')

    def test_each_row_is_checked(self):
        Owner.objects.create(name='Ben Cole')
        rows = owner_import.check(owner_import.read(FILE.encode())[0])
        # Ben Cole is in the yard with no email: the row fills it in.
        self.assertEqual([row.status for row in rows], ['new', 'fill', 'problem', 'new', 'twice'])
        self.assertIn('not an email address', rows[3].problems[0])
        self.assertNotIn('email', rows[3].values)

    def test_an_owner_in_the_yard_with_the_details_is_left_out(self):
        Owner.objects.create(name='Ben Cole', email='ben@example.com')
        rows = owner_import.check(owner_import.read(FILE.encode())[0])
        self.assertEqual(rows[1].status, 'in_yard')

    def test_an_owner_from_yardman_gets_the_missing_details(self):
        ben = Owner.objects.create(name='Mr Ben Cole')  # Yardman gives a name only
        rows = owner_import.check(owner_import.read(FILE.encode())[0])
        self.assertEqual(rows[1].status, 'fill')
        self.assertIn('email', rows[1].note)
        owner_import.save(rows, user=None)
        ben.refresh_from_db()
        self.assertEqual(ben.email, 'ben@example.com')
        self.assertEqual(Owner.objects.filter(name__icontains='Ben Cole').count(), 1)

    def test_a_windows_file_is_read(self):
        rows, _unknown = owner_import.read('Name\nZoë Grant £\n'.encode('cp1252'))
        self.assertEqual(rows[0].values['name'], 'Zoë Grant £')

    def test_a_file_with_no_name_column_is_refused(self):
        with self.assertRaises(owner_import.ImportError_):
            owner_import.read(b'Email\na@example.com\n')


class PageTests(TestCase):

    def setUp(self):
        self.admin = make_admin('admin')
        self.client.force_login(self.admin)

    def upload(self, text=FILE):
        return self.client.post(reverse('owner_import'), {
            'file': SimpleUploadedFile('owners.csv', text.encode(), content_type='text/csv'),
        })

    def test_check_saves_nothing_then_import_saves_the_new_owners(self):
        response = self.upload()
        self.assertContains(response, 'data-testid="owner-import-check"')
        self.assertEqual(Owner.objects.count(), 0)
        self.client.post(reverse('owner_import_save'))
        self.assertEqual(
            sorted(Owner.objects.values_list('name', flat=True)), ['Amy Cole', 'Ben Cole', 'Tom Hart'],
        )
        batch = OwnerImport.objects.get()
        self.assertEqual(len(batch.owner_ids), 3)
        self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.OWNERS_IMPORTED).exists())
        self.assertNotIn('cgate_owner_import', self.client.session)

    def test_undo_keeps_an_owner_with_records(self):
        self.upload()
        self.client.post(reverse('owner_import_save'))
        batch = OwnerImport.objects.get()
        amy = Owner.objects.get(name='Amy Cole')
        horse = Horse.objects.create(name='Duke')
        OwnershipShare.objects.create(horse=horse, owner=amy, share_percentage=100, is_primary_contact=True)
        self.client.post(reverse('owner_import_undo', args=[batch.pk]))
        self.assertEqual(list(Owner.objects.values_list('name', flat=True)), ['Amy Cole'])
        batch.refresh_from_db()
        self.assertIsNotNone(batch.undone_at)

    def test_undo_is_refused_after_14_days(self):
        self.upload()
        self.client.post(reverse('owner_import_save'))
        batch = OwnerImport.objects.get()
        OwnerImport.objects.filter(pk=batch.pk).update(created_at=timezone.now() - timedelta(days=15))
        self.client.post(reverse('owner_import_undo', args=[batch.pk]))
        self.assertEqual(Owner.objects.count(), 3)

    def test_only_an_administrator_can_import(self):
        self.client.force_login(make_viewer('viewer'))
        self.assertEqual(self.client.get(reverse('owner_import')).status_code, 404)
        self.assertEqual(self.client.post(reverse('owner_import_save')).status_code, 404)


class HorseOwnerColumnTests(TestCase):

    def test_the_owner_column_names_an_owner_of_the_yard(self):
        amy = Owner.objects.create(name='Amy Cole')
        rows, unknown = read_horses(b'Yard name,Owner\nDuke,amy cole\nPip,Nobody\n')
        self.assertEqual(unknown, [])
        self.assertEqual(owner_of_row(rows[0]), amy)
        self.assertIsNone(owner_of_row(rows[1]))
