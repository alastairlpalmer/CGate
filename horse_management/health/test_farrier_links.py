"""The Farrier page: one place for all farrier work.

The sidebar and phone menu have a "Farrier" item. Its page has tabs:
Records (every farrier record; was the Health page's Farrier tab),
Visits from the farrier's phone, and the Farrier's list. Records and the
list need Health: view; the visits need Charges: view. A Farrier-role
login never sees any of it.
"""

import importlib

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from billing.models import ServiceProvider
from core.models import Role
from core.roles_testutils import assign_role, make_admin, make_user_with_access
from health.views import health_tab_url

User = get_user_model()
seed_migration = importlib.import_module('core.migrations.0053_seed_farrier_role')

HUB_URL = reverse('farrier_list')
VISITS_URL = reverse('provider_visit_list')
LIST_URL = reverse('farrier_job_list')
NAV_ITEM = f'href="{HUB_URL}" data-nav="health"'


def make_farrier_login():
    seed_migration.seed_farrier_role(django_apps, None)
    user = User.objects.create_user(username='farrier', password='pw')
    assign_role(user, Role.objects.get(name='Farrier'))
    ServiceProvider.objects.create(name='Sam Shoe', provider_type='farrier', user=user)
    return user


def tabs(response):
    body = response.content.decode()
    return [t for t in ('records', 'visits', 'list') if f'data-farrier-tab="{t}"' in body]


class MenuItemTests(TestCase):
    def test_with_health_farrier_is_a_tab_and_not_a_menu_item(self):
        self.client.force_login(make_admin('boss'))
        response = self.client.get(reverse('health_dashboard'))
        self.assertNotContains(response, NAV_ITEM)
        self.assertNotContains(response, '<span class="sidebar-label">Farrier</span>', html=False)

    def test_item_shows_with_charges_and_a_yard_area_and_no_health(self):
        self.client.force_login(make_user_with_access('u', charges='view', horses='view'))
        response = self.client.get(HUB_URL, follow=True)
        self.assertContains(response, NAV_ITEM, count=2)
        self.assertContains(response, 'class="nav-link-active" title="Farrier"')

    def test_charges_alone_has_no_yard_group_and_the_charges_page_links(self):
        # docs/SECTION_DASHBOARDS_PLAN.md R6: a Yard group with only Farrier
        # in it is hidden. The farrier visits are billing work, so the
        # Charges page links to them instead.
        self.client.force_login(make_user_with_access('books', charges='view'))
        response = self.client.get(reverse('charge_list'))
        self.assertNotContains(response, NAV_ITEM)
        self.assertNotContains(response, 'id="nav-group-yard"')
        self.assertNotContains(response, 'pb-2">Yard</p>')
        self.assertContains(response, f'<a href="{HUB_URL}" class="btn-secondary" data-testid="farrier-visits-link">')
        self.assertEqual(self.client.get(HUB_URL, follow=True).status_code, 200)

    def test_a_role_with_the_yard_group_has_no_extra_link(self):
        self.client.force_login(make_user_with_access('books2', charges='view', horses='view'))
        response = self.client.get(reverse('charge_list'))
        self.assertContains(response, 'id="nav-group-yard"')
        self.assertNotContains(response, 'data-testid="farrier-visits-link"')

    def test_no_item_without_health_or_charges(self):
        self.client.force_login(make_user_with_access('feeder', feed='full', dashboard='full'))
        self.assertNotContains(self.client.get('/', follow=True), NAV_ITEM)

    def test_health_is_active_on_every_farrier_page(self):
        self.client.force_login(make_admin('boss'))
        for url in (HUB_URL, VISITS_URL, LIST_URL):
            with self.subTest(url=url):
                body = self.client.get(url).content.decode()
                self.assertIn('class="nav-link-active" title="Health"', body)
                self.assertIn(f'<a href="{HUB_URL}" class="hub-tab is-active" aria-current="page">Farrier</a>', body)


class FarrierPageTests(TestCase):
    def test_admin_sees_all_three_tabs_and_the_records(self):
        self.client.force_login(make_admin('boss'))
        response = self.client.get(HUB_URL)
        self.assertEqual(tabs(response), ['records', 'visits', 'list'])
        self.assertTemplateUsed(response, 'health/partials/farrier_content.html')
        self.assertContains(response, 'Add a record')
        self.assertContains(response, 'Print QR code')

    def test_the_tabs_are_on_every_farrier_page(self):
        self.client.force_login(make_admin('boss'))
        for url in (VISITS_URL, LIST_URL):
            with self.subTest(url=url):
                self.assertEqual(tabs(self.client.get(url)), ['records', 'visits', 'list'])

    def test_health_view_without_charges_has_no_visits_tab(self):
        self.client.force_login(make_user_with_access('groom', health='view'))
        response = self.client.get(HUB_URL)
        self.assertEqual(tabs(response), ['records', 'list'])
        self.assertNotContains(response, 'Add a record')
        self.assertNotContains(response, 'Print QR code')

    def test_charges_only_lands_on_the_visits(self):
        self.client.force_login(make_user_with_access('bookkeeper', charges='view'))
        response = self.client.get(HUB_URL)
        self.assertRedirects(response, VISITS_URL, fetch_redirect_response=False)
        page = self.client.get(VISITS_URL)
        # One part, so no switch; and no Health tabs, which the role cannot open.
        self.assertEqual(tabs(page), [])
        self.assertContains(page, '<h1 class="page-title">Farrier</h1>')
        self.assertNotContains(page, 'class="hub-tabs"')

    def test_no_access_is_denied(self):
        self.client.force_login(make_user_with_access('feeder', feed='full', dashboard='full'))
        self.assertNotEqual(self.client.get(HUB_URL).status_code, 200)

    def test_the_farrier_tab_opens_the_farrier_address_and_old_links_redirect(self):
        self.client.force_login(make_admin('boss'))
        response = self.client.get(reverse('health_dashboard'))
        self.assertNotContains(response, '?type=farrier')
        self.assertContains(response, f'<a href="{HUB_URL}" class="hub-tab">Farrier</a>')
        old = self.client.get(reverse('health_dashboard'), {'type': 'farrier', 'status': 'overdue'})
        self.assertRedirects(old, f'{HUB_URL}?status=overdue', fetch_redirect_response=False)

    def test_filters_and_paging_stay_on_the_farrier_page(self):
        self.client.force_login(make_admin('boss'))
        response = self.client.get(HUB_URL, {'status': 'due'}, HTTP_HX_REQUEST='true', HTTP_HX_TARGET='health-table-area')
        self.assertTemplateUsed(response, 'health/partials/farrier_content.html')
        self.assertTemplateNotUsed(response, 'health/farrier_hub.html')
        self.assertContains(response, f'hx-get="{HUB_URL}"')
        self.assertNotContains(response, 'type=farrier')

    def test_saving_a_record_returns_to_the_farrier_page(self):
        from core.models import Horse
        self.client.force_login(make_admin('boss'))
        horse = Horse.objects.create(name='Bramble')
        response = self.client.post(reverse('farrier_create'), {
            'horse': horse.pk, 'date': '2026-11-01', 'work_done': 'trim', 'cost': '0',
        })
        self.assertRedirects(response, HUB_URL, fetch_redirect_response=False)


class FarrierLoginNeverSeesItTests(TestCase):
    def test_farrier_login_is_kept_off_the_farrier_page_for_staff(self):
        self.client.force_login(make_farrier_login())
        for url in (HUB_URL, VISITS_URL, LIST_URL):
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), '/farrier/', fetch_redirect_response=False)

    def test_the_farrier_page_on_the_phone_has_no_link_to_it(self):
        self.client.force_login(make_farrier_login())
        response = self.client.get('/farrier/')
        self.assertNotContains(response, f'href="{HUB_URL}"')
        self.assertNotContains(response, NAV_ITEM)


class VisitsPageTests(TestCase):
    def test_print_qr_code_needs_settings_full(self):
        self.client.force_login(make_user_with_access('office', health='full', charges='view', settings='view'))
        self.assertNotContains(self.client.get(VISITS_URL), 'Print QR code')
        self.client.force_login(make_admin('boss'))
        self.assertContains(self.client.get(VISITS_URL), reverse('farrier_qr'))


class PhoneLayoutTests(TestCase):
    """The phone check (November 2026): the Farrier page fits a small phone."""

    def setUp(self):
        self.client.force_login(make_admin('boss'))

    def test_tabs_have_short_names_on_a_phone(self):
        body = self.client.get(HUB_URL).content.decode()
        self.assertIn('<span class="sm:hidden">Visits</span>', body)
        self.assertIn('<span class="sm:hidden">List</span>', body)

    def test_the_list_is_cards_on_a_phone(self):
        from django.utils import timezone

        from core.models import Horse
        from health.models import FarrierJob

        provider = ServiceProvider.objects.create(name='Sam Shoe', provider_type='farrier')
        FarrierJob.objects.create(provider=provider, date=timezone.localdate(), horse=Horse.objects.create(name='Bramble'))
        body = self.client.get(LIST_URL).content.decode()
        self.assertIn('class="data-table data-table-cards"', body)
        for label in ('Horse', 'Work wanted', 'Note', 'Done'):
            self.assertIn(f'data-label="{label}"', body)
