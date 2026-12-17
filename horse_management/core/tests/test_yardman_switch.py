"""Where Import from Yardman shows, and when it goes (core/switching.py)."""

from datetime import timedelta
from types import SimpleNamespace

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core import switching
from core import yardman_import as y
from core.models import BusinessSettings, Horse, YardmanImport
from core.roles_testutils import make_admin, make_viewer
from core.tests.test_yardman_import import ALL
from organisations.models import Organisation


def request_for(user, status=None):
    organisation = SimpleNamespace(status=status) if status else None
    return SimpleNamespace(user=user, organisation=organisation)


class StateTests(TestCase):

    def setUp(self):
        self.admin = make_admin('admin')

    def imported(self, days_ago=0):
        data = y.read_files(ALL)
        batch = YardmanImport.objects.create(created_by=self.admin, files=data['files'], data=data)
        y.save(batch, user=self.admin)
        YardmanImport.objects.filter(pk=batch.pk).update(imported_at=timezone.now() - timedelta(days=days_ago))
        return batch

    def test_a_new_yard_sees_the_start(self):
        self.assertEqual(switching.state(request_for(self.admin))['stage'], switching.START)

    def test_a_yard_in_its_trial_sees_the_start(self):
        Horse.objects.create(name='Comet')
        self.assertEqual(switching.state(request_for(self.admin, Organisation.Status.TRIAL))['stage'],
                         switching.START)

    def test_an_established_yard_does_not(self):
        Horse.objects.create(name='Comet')
        self.assertIsNone(switching.state(request_for(self.admin, Organisation.Status.ACTIVE)))

    def test_only_administrators(self):
        self.assertIsNone(switching.state(request_for(make_viewer('viewer'))))

    def test_after_an_import_the_finish_card(self):
        self.imported()
        state = switching.state(request_for(self.admin, Organisation.Status.ACTIVE))
        self.assertEqual(state['stage'], switching.FINISH)
        self.assertEqual(state['horses'], 6)
        self.assertEqual(state['owners_without_email'], 4)
        self.assertGreater(state['to_check'], 0)

    def test_it_goes_by_itself_after_the_finish_days(self):
        self.imported(days_ago=switching.FINISH_DAYS + 1)
        self.assertIsNone(switching.state(request_for(self.admin, Organisation.Status.ACTIVE)))

    def test_finish_hides_it_and_show_brings_it_back(self):
        switching.choose(switching.DONE)
        self.assertIsNone(switching.state(request_for(self.admin)))
        switching.choose(switching.SHOWN)
        Horse.objects.create(name='Comet')
        self.assertEqual(switching.state(request_for(self.admin, Organisation.Status.ACTIVE))['stage'],
                         switching.START)


class PageTests(TestCase):

    def setUp(self):
        self.admin = make_admin('admin')
        self.client.force_login(self.admin)

    def test_a_new_yard_sees_it_on_the_dashboard_horses_and_owners(self):
        self.assertContains(self.client.get(reverse('dashboard')), 'data-testid="yardman-switch-start"')
        self.assertContains(self.client.get(reverse('horse_list')), 'data-testid="horse-add-yardman"')
        self.assertContains(self.client.get(reverse('owner_list')), 'data-testid="yardman-import"')

    def test_we_do_not_use_yardman_hides_it_but_settings_keeps_it(self):
        self.client.post(reverse('yardman_switch_choose'), {'choice': 'done', 'next': 'dashboard'})
        self.assertEqual(BusinessSettings.get_settings().yardman_switch, switching.DONE)
        self.assertNotContains(self.client.get(reverse('dashboard')), 'yardman-switch-start')
        self.assertNotContains(self.client.get(reverse('horse_list')), 'horse-add-yardman')
        self.assertNotContains(self.client.get(reverse('owner_list')), 'data-testid="yardman-import"')
        settings_page = self.client.get(reverse('app_settings'))
        self.assertContains(settings_page, 'data-testid="settings-yardman-show"')
        self.client.post(reverse('yardman_switch_choose'), {'choice': 'shown', 'next': 'app_settings'})
        self.assertContains(self.client.get(reverse('dashboard')), 'yardman-switch-start')

    def test_the_finish_card_and_the_list_to_check(self):
        data = y.read_files(ALL)
        batch = YardmanImport.objects.create(created_by=self.admin, files=data['files'], data=data)
        y.save(batch, user=self.admin)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'data-testid="yardman-switch-finish"')
        page = self.client.get(reverse('yardman_import'))
        self.assertContains(page, 'data-testid="yardman-import-to-check"')
        self.assertContains(page, 'Ghost')
        self.client.post(reverse('yardman_switch_choose'), {'choice': 'done'})
        self.assertNotContains(self.client.get(reverse('dashboard')), 'yardman-switch-finish')

    def test_others_do_not_see_it(self):
        self.client.force_login(make_viewer('viewer'))
        self.assertNotContains(self.client.get(reverse('dashboard')), 'yardman-switch')
        self.assertEqual(self.client.post(reverse('yardman_switch_choose'), {'choice': 'done'}).status_code, 404)
