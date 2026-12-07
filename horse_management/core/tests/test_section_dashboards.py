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
