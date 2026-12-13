"""Uploaded files for each yard (wave 2, step 3): organisations/files.py
and the media view in horse_management/urls.py."""

import datetime
import importlib
import os
import shutil
import tempfile
import types

from django.contrib.auth import get_user_model
from django.db import models
from django.test import TestCase, override_settings
from django.urls import clear_url_caches

from core.models import Document, UserProfile
from core.roles_testutils import make_user_with_access
from organisations import registry
from organisations.files import YardPath, split_yard_path
from organisations.models import Organisation

# Groups whose rows are one yard's: their files go in the yard's folder.
YARD_GROUPS = registry.REQUIRED_KEY_GROUPS


class EachYardFileHasAFolderTests(TestCase):

    def test_each_file_field_of_a_yard_model_uses_yard_path(self):
        found = []
        for model in registry.project_models():
            if getattr(model, 'instance_type', None) or registry.group_of(model) not in YARD_GROUPS:
                continue
            for field in model._meta.concrete_fields:
                if isinstance(field, models.FileField) and not isinstance(field.upload_to, YardPath):
                    found.append(f'{model._meta.label}.{field.name}')
        self.assertEqual(found, [], "Give each yard file field upload_to=YardPath('<folder>/').")

    def test_a_persons_photo_has_no_yard_folder(self):
        # A person is the same at every yard (registry group "person").
        self.assertEqual(UserProfile._meta.get_field('photo').upload_to, 'people/')


class YardPathTests(TestCase):

    def test_the_file_goes_in_the_yards_folder(self):
        row = types.SimpleNamespace(organisation_id=7)
        self.assertEqual(YardPath('horses/')(row, 'star.jpg'), 'org/7/horses/star.jpg')

    def test_the_date_codes_work_as_before(self):
        row = types.SimpleNamespace(organisation_id=7)
        before = datetime.datetime.now().year
        name = YardPath('documents/%Y/')(row, 'passport.pdf')
        after = datetime.datetime.now().year
        self.assertIn(name, {f'org/7/documents/{year}/passport.pdf' for year in (before, after)})

    def test_a_row_with_no_yard_has_no_folder(self):
        with self.assertRaises(ValueError):
            YardPath('horses/')(types.SimpleNamespace(organisation_id=None), 'star.jpg')

    def test_the_model_field_uses_it(self):
        yard = Organisation.objects.create(name='Yard B', slug='yard-b')
        document = Document(organisation=yard)
        name = Document._meta.get_field('file').generate_filename(document, 'passport.pdf')
        self.assertTrue(name.startswith(f'org/{yard.pk}/documents/'), name)
        self.assertTrue(name.endswith('/passport.pdf'), name)

    def test_a_migration_can_write_it(self):
        self.assertEqual(YardPath('horses/').deconstruct(), ('organisations.files.YardPath', ('horses/',), {}))
        self.assertEqual(YardPath('horses/'), YardPath('horses/'))
        self.assertNotEqual(YardPath('horses/'), YardPath('documents/'))

    def test_split_yard_path(self):
        self.assertEqual(split_yard_path('org/12/documents/x.pdf'), (12, 'documents/x.pdf'))
        self.assertEqual(split_yard_path('documents/x.pdf'), (None, 'documents/x.pdf'))
        self.assertEqual(split_yard_path('org/012/x.pdf'), (None, 'org/012/x.pdf'))
        self.assertEqual(split_yard_path('org/12/'), (None, 'org/12/'))


class MediaViewTests(TestCase):
    """SERVE_MEDIA (files on the server's disk): a yard reads only its own folder."""

    def setUp(self):
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        for folder in ('documents', 'org/1/documents', f'org/{self.yard_b.pk}/documents', 'org/1/staff/photos'):
            os.makedirs(os.path.join(self.media, folder), exist_ok=True)
            with open(os.path.join(self.media, folder, 'p.pdf'), 'wb') as fh:
                fh.write(b'%PDF-1.4 secret')

    def _get(self, *paths):
        import horse_management.urls as urls

        with override_settings(SERVE_MEDIA=True, DEBUG=False, MEDIA_ROOT=self.media):
            importlib.reload(urls)
            clear_url_caches()
            try:
                return [self.client.get(path).status_code for path in paths]
            finally:
                importlib.reload(urls)
                clear_url_caches()

    def test_a_yard_reads_its_own_folder(self):
        self.client.force_login(make_user_with_access('groom', horses='view'))
        self.assertEqual(self._get('/media/org/1/documents/p.pdf'), [200])

    def test_the_rules_of_the_folder_still_apply_inside_the_yard(self):
        self.client.force_login(make_user_with_access('nobody'))
        self.assertEqual(self._get('/media/org/1/documents/p.pdf'), [403])

    def test_no_one_reads_another_yards_folder(self):
        self.client.force_login(make_user_with_access('groom', horses='view'))
        other = f'/media/org/{self.yard_b.pk}/documents/p.pdf'
        self.assertEqual(self._get(other), [404])
        superuser = get_user_model().objects.create_superuser('root', 'root@example.com', 'pw')
        self.client.force_login(superuser)
        self.assertEqual(self._get(other, '/media/org/1/staff/photos/p.pdf'), [404, 200])

    def test_a_bad_yard_folder_is_not_found(self):
        self.client.force_login(get_user_model().objects.create_superuser('root', 'root@example.com', 'pw'))
        self.assertEqual(self._get('/media/org/01/documents/p.pdf', '/media/org/x/documents/p.pdf'), [404, 404])

    def test_a_file_from_before_the_yard_folders_is_still_served(self):
        self.client.force_login(make_user_with_access('groom', horses='view'))
        self.assertEqual(self._get('/media/documents/p.pdf'), [200])
