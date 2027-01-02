"""An owner's documents follow Owners, on each page that lists documents."""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from core.models import Document, Horse, Owner
from core.permissions import LEVEL_FULL, documents_for
from core.roles_testutils import make_user_with_access

PDF = b'%PDF-1.4\n%%EOF\n'


class OwnerDocumentsAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = Owner.objects.create(name='Jo Bloggs')
        cls.horse = Horse.objects.create(name='Juniper')
        cls.owner_doc = Document.objects.create(owner=cls.owner, title='OWNERPAPER', file='documents/o.pdf')
        cls.horse_doc = Document.objects.create(horse=cls.horse, title='HORSEPAPER', file='documents/h.pdf')

    def _login(self, **access):
        user = make_user_with_access('-'.join(f'{k}{v}' for k, v in access.items()), **access)
        self.client.force_login(user)
        return user

    def _delete_both(self):
        for doc in (self.owner_doc, self.horse_doc):
            doc.soft_delete()

    def test_the_timeline(self):
        url = reverse('dashboard_activity')
        self._login(dashboard='full', horses='view')
        page = self.client.get(url)
        self.assertContains(page, 'HORSEPAPER')
        self.assertNotContains(page, 'OWNERPAPER')
        self.assertNotContains(page, 'Jo Bloggs')
        self._login(dashboard='full', horses='view', owners='view')
        page = self.client.get(url)
        self.assertContains(page, 'HORSEPAPER')
        self.assertContains(page, 'OWNERPAPER')

    def test_recently_deleted(self):
        self._delete_both()
        url = reverse('recently_deleted')
        # View on Owners is not enough: the role cannot restore it.
        for owners in ('hidden', 'view'):
            with self.subTest(owners=owners):
                self._login(horses='full', owners=owners)
                page = self.client.get(url)
                self.assertContains(page, 'HORSEPAPER')
                self.assertNotContains(page, 'OWNERPAPER')
        self._login(horses='full', owners='full')
        page = self.client.get(url)
        self.assertContains(page, 'HORSEPAPER')
        self.assertContains(page, 'OWNERPAPER')

    def test_an_upload_to_a_horse_reads_no_owner(self):
        self._login(horses='full')
        url = reverse('document_create')
        both = {'horse': self.horse.pk, 'owner': self.owner.pk}
        self.assertNotContains(self.client.get(url, both), 'Jo Bloggs')
        self.client.post(url, {
            **both, 'doc_type': 'other', 'title': 'New',
            'file': SimpleUploadedFile('new.pdf', PDF, content_type='application/pdf'),
        })
        saved = Document.objects.get(title='New')
        self.assertEqual((saved.horse, saved.owner), (self.horse, None))

    def test_an_upload_to_an_owner_still_works(self):
        self._login(owners='full')
        self.client.post(reverse('document_create'), {
            'owner': self.owner.pk, 'doc_type': 'other', 'title': 'New',
            'file': SimpleUploadedFile('new.pdf', PDF, content_type='application/pdf'),
        })
        self.assertEqual(Document.objects.get(title='New').owner, self.owner)

    def test_the_rule_at_each_level(self):
        def titles(level, **access):
            user = make_user_with_access(f'{level}-{access}', **access)
            return sorted(documents_for(user, Document.objects.all(), level).values_list('title', flat=True))

        self.assertEqual(titles('view'), [])
        self.assertEqual(titles('view', owners='view'), ['OWNERPAPER'])
        self.assertEqual(titles('view', horses='view'), ['HORSEPAPER'])
        self.assertEqual(titles(LEVEL_FULL, horses='full', owners='view'), ['HORSEPAPER'])
