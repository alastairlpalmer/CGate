"""The section pages: the dashboard filtered to one sidebar group
(core.sections, docs/SECTION_DASHBOARDS_PLAN.md). Phase 1: the Yard page."""

import re
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core import reminders, sections
from core.dashboard import activity, attention, metrics
from core.models import CalendarEntry, Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from health.models import Vaccination, VaccinationType
from invoicing.models import Invoice, Payment

YARD = reverse('yard_dashboard')
POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class YardFixture(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.admin = make_admin(username='yard-admin')
        self.owner = Owner.objects.create(name='Jo Bloggs')
        rate = RateType.objects.create(name='Grass', daily_rate=5)
        self.field = Location.objects.create(name='Top', site='Colgate', capacity=4)
        self.horse = Horse.objects.create(name='Bella')
        Placement.objects.create(
            horse=self.horse, owner=self.owner, location=self.field, rate_type=rate,
            start_date=self.today - timedelta(days=30),
        )
        # A health job three days late: Yard.
        Vaccination.objects.create(
            horse=self.horse, vaccination_type=VaccinationType.objects.create(name='Flu'),
            date_given=self.today - timedelta(days=360), next_due_date=self.today - timedelta(days=3),
        )
        # An invoice that is late, and a payment: Office, not Yard.
        invoice = Invoice.objects.create(
            owner=self.owner, invoice_number='INV1',
            period_start=self.today - timedelta(days=60), period_end=self.today - timedelta(days=31),
            subtotal=Decimal('100'), total=Decimal('100'),
            status=Invoice.Status.SENT, due_date=self.today - timedelta(days=5),
        )
        Payment.objects.create(invoice=invoice, date=self.today - timedelta(days=1),
                               amount=Decimal('10'), method='card')
        self.yard = sections.get('yard')

    def kinds(self, items):
        return {item.kind for item in items}


class AccessTests(YardFixture):

    def test_an_administrator_opens_it(self):
        response = self.client_for(self.admin).get(YARD)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<title>Yard - Cgate</title>', html=False)
        self.assertContains(response, '<h1 class="page-title">Yard</h1>', html=False)

    def test_a_groom_opens_it(self):
        groom = make_user_with_access('groom', dashboard='full', horses='view', health='full')
        self.assertEqual(self.client_for(groom).get(YARD).status_code, 200)

    def test_a_bookkeeper_cannot(self):
        bookkeeper = make_user_with_access('books', dashboard='full', invoices='full', owners='view')
        response = self.client_for(bookkeeper).get(YARD)
        self.assertEqual(response.status_code, 302)

    def test_a_role_without_the_dashboard_cannot(self):
        user = make_user_with_access('nodash', horses='view', health='view')
        self.assertEqual(self.client_for(user).get(YARD).status_code, 302)

    def client_for(self, user):
        self.client.force_login(user)
        return self.client


class ContentTests(YardFixture):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_the_figures_are_the_yards(self):
        response = self.client.get(YARD)
        keys = [m['key'] for m in response.context['metrics']]
        self.assertEqual(keys, ['horses', 'ground', 'health_due', 'action', 'feed'])
        due = next(m for m in response.context['metrics'] if m['key'] == 'health_due')
        self.assertEqual((due['value'], due['meta'], due['tone']), (1, '1 overdue', 'alert'))

    def test_a_groom_sees_only_the_figures_of_their_areas(self):
        groom = make_user_with_access('groom2', dashboard='full', horses='view', health='full')
        self.client.force_login(groom)
        keys = [m['key'] for m in self.client.get(YARD).context['metrics']]
        self.assertEqual(keys, ['horses', 'health_due', 'action'])

    def test_no_money_no_in_foal_and_no_install_card(self):
        response = self.client.get(YARD)
        visible = response.context['visible']
        self.assertEqual(visible - {'near_you'}, {'metrics', 'upcoming', 'activity'})
        self.assertNotContains(response, reverse('dashboard_money'))
        self.assertNotContains(response, 'data-install-card')
        main = self.client.get(reverse('dashboard'))
        self.assertContains(main, 'data-install-card')
        self.assertContains(main, reverse('dashboard_money'))

    def test_the_notifications_and_the_calendar_hold_yard_items_only(self):
        response = self.client.get(YARD)
        rows = response.context['rows']
        self.assertEqual({item.kind for row in rows for item in row.items}, {'vaccination'})
        self.assertEqual(response.context['summary']['things'], 1)
        # The main dashboard still counts the invoice as well.
        main = self.client.get(reverse('dashboard'))
        self.assertIn('invoice', {item.kind for row in main.context['rows'] for item in row.items})

    def test_a_kind_switched_off_in_settings_stays_off(self):
        reminders.set_reminder('vaccination', False)
        items = attention.collect(self.admin, today=self.today, section=self.yard)
        self.assertNotIn('vaccination', self.kinds(items))

    def test_only_the_sections_collectors_run(self):
        items = attention.collect(self.admin, today=self.today, section=self.yard)
        self.assertNotIn('invoice', self.kinds(items))
        self.assertIn('vaccination', self.kinds(items))

    def test_the_timeline_reads_no_money(self):
        days = activity.recent(self.admin, today=self.today, sources=self.yard.timeline)
        kinds = {event.kind for day in days for event in day['events']}
        self.assertIn('arrival', kinds)
        self.assertFalse(kinds & {'payment', 'invoice', 'charge'})
        body = self.client.get(reverse('dashboard_activity') + '?section=yard').content.decode()
        self.assertIn('Arrived', body)
        self.assertNotIn('data-group="money"', body)

    def test_the_parts_that_load_later_ask_for_the_section(self):
        body = self.client.get(YARD).content.decode()
        self.assertIn(f'{reverse("dashboard_activity")}?section=yard', body)
        calendar = self.client.get(reverse('dashboard_calendar') + '?section=yard').content.decode()
        self.assertIn('&amp;section=yard', calendar)
        self.assertNotIn('Invoice', re.sub(r'<[^>]+>', ' ', calendar))

    def test_a_section_the_role_cannot_see_is_refused(self):
        bookkeeper = make_user_with_access('books2', dashboard='full', invoices='full')
        self.client.force_login(bookkeeper)
        response = self.client.get(reverse('dashboard_calendar') + '?section=yard')
        self.assertEqual(response.status_code, 403)

    def test_an_unknown_section_is_the_main_dashboards(self):
        response = self.client.get(reverse('dashboard_calendar') + '?section=nowhere')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('section=nowhere', response.content.decode())


class CalendarItemTests(YardFixture):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def titles(self, section=None):
        items = attention.collect(self.admin, today=self.today, section=section)
        return {item.title for item in items if item.kind == 'calendar'}

    def test_an_item_shows_where_it_was_put(self):
        day = self.today + timedelta(days=2)
        CalendarEntry.objects.create(title='Everywhere', date=day)
        CalendarEntry.objects.create(title='Hay delivery', date=day, section='yard')
        CalendarEntry.objects.create(title='VAT return', date=day, section='office')
        self.assertEqual(self.titles(self.yard), {'Everywhere', 'Hay delivery'})
        # The main dashboard shows every item.
        self.assertEqual(self.titles(), {'Everywhere', 'Hay delivery', 'VAT return'})

    def test_adding_on_the_yard_page_puts_it_there(self):
        url = reverse('calendar_entry_add') + f'?date={self.today:%Y-%m-%d}&section=yard'
        response = self.client.get(url, **POPUP)
        self.assertContains(response, '<option value="yard" selected>Yard</option>', html=False)
        self.client.post(reverse('calendar_entry_add'), {
            'title': 'Hay delivery', 'date': f'{self.today:%Y-%m-%d}', 'section': 'yard',
        }, **POPUP)
        self.assertEqual(CalendarEntry.objects.get().section, 'yard')


class NavTests(YardFixture):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def sidebar(self, path):
        html = self.client.get(path).content.decode()
        return html[html.index('<aside class="app-sidebar'):html.index('</aside>')]

    def test_the_header_is_a_link_and_a_chevron(self):
        sidebar = self.sidebar(reverse('horse_list'))
        self.assertRegex(sidebar, rf'<a href="{YARD}" data-nav="yard"\s+class="nav-link" title="Yard"')
        self.assertIn('class="nav-group-toggle sidebar-toggle mr-1"', sidebar)
        self.assertNotIn('nav-group-btn" title="Yard"', sidebar)
        # Under it, Horses is the page; the group is open and marked.
        self.assertIn('class="nav-group is-open has-active"', sidebar)

    def test_on_the_yard_page_the_header_is_the_active_link(self):
        sidebar = self.sidebar(YARD)
        self.assertRegex(sidebar, rf'<a href="{YARD}" data-nav="yard"\s+class="nav-link-active"')
        self.assertEqual(re.findall(r'data-nav="(\w+)"\s+class="nav-link-active"', sidebar), ['yard'])

    def test_a_role_that_cannot_open_the_page_keeps_the_button(self):
        user = make_user_with_access('chargesonly', charges='view')
        self.client.force_login(user)
        html = self.client.get(reverse('charge_list')).content.decode()
        self.assertNotIn(f'href="{YARD}"', html)

    def test_the_phone_menu_names_the_group_as_a_link(self):
        html = self.client.get(YARD).content.decode()
        sheet = html[html.index('id="more-sheet"'):]
        link = re.search(rf'<a href="{YARD}" data-nav="yard" data-label="Yard" class="([^"]+)">', sheet)
        self.assertIsNotNone(link)
        self.assertIn('sheet-group-link', link.group(1))
        self.assertTrue(link.group(1).endswith(' is-active'))

    def test_the_nav_table_knows_the_page(self):
        from core import nav
        self.assertEqual(nav.active_key('/yard/'), 'yard')
        self.assertEqual(nav.section_of('/yard/'), 'yard')


class FigureTests(YardFixture):

    def test_feed_and_health_due_count_the_pages_items(self):
        items = attention.collect(self.admin, today=self.today, section=self.yard)
        tiles = {t['key']: t for t in metrics.build(
            self.admin, today=self.today, section=self.yard, items=items, needs_action=1)}
        self.assertEqual(tiles['feed']['value'], 0)
        self.assertEqual(tiles['feed']['meta'], 'Stock is fine')
        self.assertEqual(tiles['health_due']['value'], 1)


class QueryTests(YardFixture):

    def test_the_yard_page_costs_no_more_than_the_dashboard(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.client.force_login(self.admin)
        self.client.get(YARD)  # the preference row and other first-visit writes
        with CaptureQueriesContext(connection) as yard:
            self.client.get(YARD)
        with CaptureQueriesContext(connection) as main:
            self.client.get(reverse('dashboard'))
        self.assertLessEqual(len(yard), len(main))
        self.assertLessEqual(len(yard), 34)


# ── Phase 2: the Office page (docs/SECTION_DASHBOARDS_PLAN.md 6) ──

OFFICE = reverse('office_dashboard')


class OfficePageTests(YardFixture):

    def setUp(self):
        super().setUp()
        self.office = sections.get('office')

    def get(self, user, url=OFFICE):
        self.client.force_login(user)
        return self.client.get(url)

    def test_who_opens_it(self):
        self.assertEqual(self.get(self.admin).status_code, 200)
        bookkeeper = make_user_with_access('books3', dashboard='full', invoices='full', charges='full')
        self.assertEqual(self.get(bookkeeper).status_code, 200)
        groom = make_user_with_access('groom3', dashboard='full', horses='view', health='full')
        self.assertEqual(self.get(groom).status_code, 302)

    def test_the_page_is_named_office(self):
        response = self.get(self.admin)
        self.assertContains(response, '<title>Office - Cgate</title>', html=False)
        self.assertContains(response, '<h1 class="page-title">Office</h1>', html=False)

    def test_an_administrator_sees_the_finances_figures(self):
        keys = [m['key'] for m in self.get(self.admin).context['metrics']]
        self.assertEqual(keys, ['owners', 'outstanding', 'unbilled', 'revenue', 'costs', 'action'])

    def test_a_bookkeeper_sees_only_their_areas(self):
        bookkeeper = make_user_with_access('books4', dashboard='full', invoices='full')
        response = self.get(bookkeeper)
        self.assertEqual([m['key'] for m in response.context['metrics']], ['outstanding', 'action'])
        # No Finances access: no charts.
        self.assertNotIn('charts', response.context['visible'])
        self.assertNotContains(response, reverse('office_charts'))

    def test_outstanding_carries_its_age_bar(self):
        tile = next(m for m in self.get(self.admin).context['metrics'] if m['key'] == 'outstanding')
        self.assertEqual(tile['value'], '£90.00')
        self.assertTrue(tile['bar'])
        self.assertEqual(tile['tone'], 'alert')

    def test_the_charts_load_after_the_page(self):
        response = self.get(self.admin)
        self.assertIn('charts', response.context['visible'])
        self.assertContains(response, reverse('office_charts'))
        self.assertContains(self.client.get(reverse('office_charts')), 'id="revenueChart"')

    def test_no_map_and_no_money_card(self):
        response = self.get(self.admin)
        self.assertNotIn('near_you', response.context['visible'])
        self.assertNotContains(response, reverse('dashboard_money'))

    def test_the_calendar_holds_office_items_only(self):
        items = attention.collect(self.admin, today=self.today, section=self.office)
        self.assertIn('invoice', self.kinds(items))
        self.assertNotIn('vaccination', self.kinds(items))

    def test_an_owners_document_is_office_and_a_horses_is_yard(self):
        from core.models import Document
        expiry = self.today + timedelta(days=5)
        Document.objects.create(owner=self.owner, title='Loan agreement', doc_type='other', expiry_date=expiry)
        Document.objects.create(horse=self.horse, title='Passport', doc_type='passport', expiry_date=expiry)
        office = {i.title for i in attention.collect(self.admin, today=self.today, section=self.office)
                  if i.kind == 'document'}
        yard = {i.title for i in attention.collect(self.admin, today=self.today, section=self.yard)
                if i.kind == 'document'}
        self.assertEqual(office, {self.owner.name})
        self.assertEqual(yard, {self.horse.name})

    def test_the_timeline_reads_money_only(self):
        days = activity.recent(self.admin, today=self.today, sources=self.office.timeline)
        kinds = {event.kind for day in days for event in day['events']}
        self.assertIn('payment', kinds)
        self.assertFalse(kinds & {'arrival', 'vaccination'})

    def test_xero_shows_only_when_it_has_a_problem(self):
        from unittest import mock

        from core.dashboard import money
        real = money.snapshot

        def with_xero(xero):
            def snap(user, today=None):
                data = real(user, today=today)
                data['xero'] = xero
                return data
            return snap

        self.client.force_login(self.admin)
        with mock.patch.object(money, 'snapshot', with_xero({'configured': True, 'connected': True, 'errors': 0})):
            keys = [m['key'] for m in self.client.get(OFFICE).context['metrics']]
        self.assertNotIn('xero', keys)
        with mock.patch.object(money, 'snapshot', with_xero({'configured': True, 'connected': True, 'errors': 2})):
            tile = next(m for m in self.client.get(OFFICE).context['metrics'] if m['key'] == 'xero')
        self.assertEqual((tile['value'], tile['meta'], tile['tone']), (2, 'sync errors', 'alert'))

    def test_the_office_page_costs_no_more_than_the_dashboard(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.client.force_login(self.admin)
        self.client.get(OFFICE)
        with CaptureQueriesContext(connection) as office:
            self.client.get(OFFICE)
        with CaptureQueriesContext(connection) as main:
            self.client.get(reverse('dashboard'))
        self.assertLessEqual(len(office), len(main))
        self.assertLessEqual(len(office), 34)


# ── Phase 3: the light Manage page (docs/SECTION_DASHBOARDS_PLAN.md 7) ──

MANAGE = reverse('manage_dashboard')


class ManagePageTests(TestCase):

    def setUp(self):
        from training.models import Lot, TrainingSettings, WorkType
        self.today = timezone.localdate()
        self.admin = make_admin(username='manage-admin')
        self.client.force_login(self.admin)
        canter = WorkType.objects.create(name='Canter', kind='ridden', effort=2)
        self.lot = Lot.objects.create(name='1st lot', usual_work_type=canter, position=0)
        TrainingSettings.load().save()

    def put_in_work(self, *names):
        from training import services
        services.add_to_lot(self.lot, [Horse.objects.create(name=n) for n in names])

    def mare_in_foal(self, name='Mabel'):
        from health.models import BreedingRecord
        mare = Horse.objects.create(name=name, sex='mare')
        return BreedingRecord.objects.create(
            mare=mare, stallion_name='Sire', date_covered=self.today - timedelta(days=200),
            status=BreedingRecord.Status.CONFIRMED,
        )

    def page(self):
        return self.client.get(MANAGE)

    def keys(self, response):
        return [m['key'] for m in response.context['metrics']]

    def test_the_page_is_named_manage(self):
        response = self.page()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<title>Manage - Cgate</title>', html=False)
        self.assertContains(response, '<h1 class="page-title">Manage</h1>', html=False)
        # Light: no calendar, Timeline or map.
        self.assertNotContains(response, 'id="dash-calendar"')
        self.assertNotContains(response, reverse('dashboard_activity'))
        self.assertNotContains(response, 'data-testid="near-you-zone"')

    def test_neither_in_use_is_one_set_up_card(self):
        response = self.page()
        self.assertEqual(self.keys(response), [])
        self.assertContains(response, 'data-testid="manage-setup"')
        self.assertContains(response, reverse('training_home'))
        self.assertContains(response, reverse('breeding_list'))

    def test_training_only(self):
        self.put_in_work('Ballybrook', 'Saltire')
        response = self.page()
        self.assertEqual(self.keys(response), ['in_work', 'lots', 'action'])
        self.assertEqual(response.context['metrics'][0]['value'], 2)
        self.assertContains(response, 'data-testid="manage-training"')
        self.assertContains(response, "board is not started")
        self.assertNotContains(response, 'data-testid="manage-breeding"')
        self.assertNotContains(response, 'data-testid="manage-setup"')

    def test_todays_lots_use_the_training_overviews_rows(self):
        from training import board
        self.put_in_work('Ballybrook')
        board.start_board(self.today, user=self.admin)
        response = self.page()
        self.assertContains(response, '1st lot')
        self.assertContains(response, f'{reverse("training_board")}#lot-day-')
        lots = next(m for m in response.context['metrics'] if m['key'] == 'lots')
        self.assertEqual(lots['value'], '0 of 1')

    def test_breeding_only(self):
        self.mare_in_foal()
        response = self.page()
        self.assertEqual(self.keys(response), ['in_foal', 'next_foal', 'checks', 'action'])
        self.assertContains(response, 'data-testid="manage-breeding"')
        self.assertContains(response, 'Mabel')
        self.assertNotContains(response, 'data-testid="manage-training"')

    def test_both_training_first(self):
        self.put_in_work('Ballybrook')
        self.mare_in_foal()
        response = self.page()
        self.assertEqual(self.keys(response), ['in_work', 'lots', 'in_foal', 'next_foal', 'checks', 'action'])
        body = response.content.decode()
        self.assertLess(body.index('data-testid="manage-training"'), body.index('data-testid="manage-breeding"'))

    def test_training_switched_off(self):
        self.put_in_work('Ballybrook')
        self.mare_in_foal()
        with self.settings(TRAINING_ENABLED=False):
            response = self.page()
        self.assertEqual(self.keys(response), ['in_foal', 'next_foal', 'checks', 'action'])
        self.assertNotContains(response, 'data-testid="manage-training"')

    def test_who_opens_it(self):
        breeder = make_user_with_access('breeder', dashboard='full', breeding='view')
        self.client.force_login(breeder)
        self.assertEqual(self.page().status_code, 200)
        groom = make_user_with_access('groom-m', dashboard='full', horses='view')
        self.client.force_login(groom)
        self.assertEqual(self.page().status_code, 302)
        # With Training off, a Training-only role has no Manage page.
        trainer = make_user_with_access('trainer-m', dashboard='full', training='full')
        self.client.force_login(trainer)
        self.assertEqual(self.page().status_code, 200)
        with self.settings(TRAINING_ENABLED=False):
            self.assertEqual(self.page().status_code, 302)

    def test_the_sidebar_and_the_phone_menu_link_it(self):
        html = self.client.get(reverse('horse_list')).content.decode()
        sidebar = html[html.index('<aside class="app-sidebar'):html.index('</aside>')]
        self.assertRegex(sidebar, rf'<a href="{MANAGE}" data-nav="manage"\s+class="nav-link" title="Manage"')
        sheet = html[html.index('id="more-sheet"'):]
        self.assertIn(f'<a href="{MANAGE}" data-nav="manage" data-label="Manage"', sheet)
        on_page = self.page().content.decode()
        self.assertRegex(on_page, rf'<a href="{MANAGE}" data-nav="manage"\s+class="nav-link-active"')

    def test_no_calendar_item_can_be_put_on_it(self):
        self.assertNotIn('manage', [key for key, _label in sections.CALENDAR_CHOICES])


class SitePickerTests(YardFixture):
    """A site choice stays on the page it is made on."""

    def test_the_picker_links_to_the_page_it_is_on(self):
        Location.objects.create(name='Low', site='Somerford', capacity=4)
        self.client.force_login(self.admin)
        for url in (YARD, reverse('dashboard'), reverse('manage_dashboard')):
            with self.subTest(page=url):
                body = self.client.get(url).content.decode()
                self.assertIn(f'href="{url}?site=Somerford"', body)
        response = self.client.get(YARD + '?site=Somerford')
        self.assertEqual(response.context['site'], 'Somerford')


# ── Phase 4: the home page of a one-section role (plan section 8) ──

class HomePageTests(TestCase):

    def login(self, user):
        self.client.force_login(user)
        return user

    def test_where_each_role_lands(self):
        cases = (
            (make_admin(username='home-admin'), None),
            (make_user_with_access('home-books', dashboard='full', invoices='full', owners='view'), 'office_dashboard'),
            (make_user_with_access('home-groom', dashboard='full', horses='view', health='full'), 'yard_dashboard'),
            (make_user_with_access('home-breeder', dashboard='full', breeding='full'), 'manage_dashboard'),
            (make_user_with_access('home-two', dashboard='full', horses='view', invoices='view'), None),
        )
        for user, home in cases:
            with self.subTest(user=user.username):
                self.login(user)
                response = self.client.get(reverse('dashboard'))
                if home is None:
                    self.assertEqual(response.status_code, 200)
                else:
                    self.assertRedirects(response, reverse(home), fetch_redirect_response=False)
                    self.assertEqual(sections.home_url(user), reverse(home))

    def test_a_site_choice_goes_with_the_redirect(self):
        self.login(make_user_with_access('home-books2', dashboard='full', invoices='full'))
        response = self.client.get(reverse('dashboard') + '?site=Colgate')
        self.assertRedirects(response, reverse('office_dashboard') + '?site=Colgate',
                             fetch_redirect_response=False)

    def test_access_denied_goes_home(self):
        self.login(make_user_with_access('home-books3', dashboard='full', invoices='full'))
        response = self.client.get(reverse('horse_list'))
        self.assertRedirects(response, reverse('office_dashboard'), fetch_redirect_response=False)

    def test_signing_in_lands_on_the_section_page(self):
        user = make_user_with_access('home-books4', password='pw', dashboard='full', invoices='full')
        response = self.client.post(reverse('login'), {'username': user.username, 'password': 'pw'}, follow=True)
        self.assertEqual(response.request['PATH_INFO'], reverse('office_dashboard'))

    def test_the_nav_names_the_section_as_home(self):
        self.login(make_user_with_access('home-books5', dashboard='full', invoices='full', owners='view'))
        html = self.client.get(reverse('office_dashboard')).content.decode()
        sidebar = html[html.index('<aside class="app-sidebar'):html.index('</aside>')]
        self.assertNotIn('data-nav="dashboard"', sidebar)
        bar = html[html.index('id="mobile-tab-bar"'):html.index('id="more-sheet"')]
        self.assertIn(f'<a href="{reverse("office_dashboard")}" data-nav="office"', bar)
        self.assertIn('<span class="tab-bar-label">Office</span>', bar)
        self.assertRegex(bar, r'data-nav="office"\s+class="tab-bar-item active"')
        # The More sheet does not link the same page twice: Office is a label.
        sheet = html[html.index('id="more-sheet"'):]
        self.assertNotIn('data-nav="office"', sheet)
        self.assertIn('pb-2">Office</p>', sheet)

    def test_an_administrator_keeps_the_dashboard(self):
        self.login(make_admin(username='home-admin2'))
        html = self.client.get(reverse('dashboard')).content.decode()
        self.assertIn('data-nav="dashboard"', html[html.index('<aside class="app-sidebar'):html.index('</aside>')])
        bar = html[html.index('id="mobile-tab-bar"'):html.index('id="more-sheet"')]
        self.assertIn('<span class="tab-bar-label">Dashboard</span>', bar)

    def test_no_dashboard_no_section_home(self):
        user = make_user_with_access('home-nodash', invoices='full')
        self.assertIsNone(sections.home_section(user))
        self.assertEqual(sections.home_url(user), reverse('dashboard'))

    def test_the_install_help_is_on_the_home_page(self):
        # The "Use Cgate as an app" card was on the main dashboard only, which
        # a one-section role never sees now: it goes on the person's home page.
        card = 'data-testid="install-card"'
        cases = (
            (make_admin(username='home-admin3'), reverse('dashboard'), True),
            (make_admin(username='home-admin4'), YARD, False),
            (make_user_with_access('home-groom2', dashboard='full', horses='view'), YARD, True),
            (make_user_with_access('home-books6', dashboard='full', invoices='full'), reverse('office_dashboard'), True),
            (make_user_with_access('home-breeder2', dashboard='full', breeding='full'), reverse('manage_dashboard'), True),
            (make_user_with_access('home-two2', dashboard='full', horses='view', breeding='full'),
             reverse('manage_dashboard'), False),
        )
        for user, url, shown in cases:
            with self.subTest(user=user.username, page=url):
                self.login(user)
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(card in response.content.decode(), shown)
