"""One dashboard (docs/SECTION_DASHBOARDS_PLAN.md, section 11).

The Yard, Office and Manage pages went. A click on a sidebar group's name
opens the first page of the group that the role can open; every role with
the Dashboard opens on the Dashboard; the charts and the figures that show
only when something waits moved to the Dashboard. These tests go through
every user level of the plan's table (11.2).
"""

import re
from datetime import timedelta
from decimal import Decimal

from django.contrib.messages import get_messages
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core import nav, sections
from core.dashboard import metrics
from core.models import CalendarEntry, DashboardPreference, Horse, Owner
from core.roles_testutils import make_admin, make_user_with_access

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
GROOM = dict(dashboard='full', horses='view', locations='view', health='full', feed='full',
             charge_requests='full')

# (name, access, the page each group's name opens). '' is no group.
ROLES = (
    ('groom', GROOM, {'yard': 'horse_list', 'manage': '', 'office': ''}),
    ('locations', dict(dashboard='full', locations='view'), {'yard': 'location_list', 'manage': '', 'office': ''}),
    ('health', dict(dashboard='full', health='view'), {'yard': 'health_dashboard', 'manage': '', 'office': ''}),
    ('feed', dict(dashboard='full', feed='view'), {'yard': 'feed_dashboard', 'manage': '', 'office': ''}),
    # Farrier is a Yard page for a role with Charges and no Health.
    ('feed-charges', dict(dashboard='full', feed='view', charges='view'),
     {'yard': 'farrier_list', 'manage': '', 'office': 'charge_list'}),
    # R6: Charges alone gives no Yard group.
    ('charges', dict(dashboard='full', charges='view'), {'yard': '', 'manage': '', 'office': 'charge_list'}),
    ('costs', dict(dashboard='full', costs='view'), {'yard': '', 'manage': '', 'office': 'costs_list'}),
    ('books', dict(dashboard='full', invoices='full'), {'yard': '', 'manage': '', 'office': 'invoice_list'}),
    ('staff', dict(dashboard='full', staff='view'), {'yard': '', 'manage': '', 'office': 'staff_list'}),
    ('hours', dict(dashboard='full', staff_hours='view'), {'yard': '', 'manage': '', 'office': 'staff_hours'}),
    ('breeder', dict(dashboard='full', breeding='full'), {'yard': '', 'manage': 'breeding_list', 'office': ''}),
    ('trainer', dict(dashboard='full', training='full'), {'yard': '', 'manage': 'training_home', 'office': ''}),
    # The charts are on the Dashboard: Finances overview alone has no page.
    ('finances', dict(dashboard='full', finances='full'), {'yard': '', 'manage': '', 'office': ''}),
    # A request is not an Office page.
    ('requests', dict(dashboard='full', horses='view', charge_requests='full'),
     {'yard': 'horse_list', 'manage': '', 'office': ''}),
    ('no-dashboard', dict(horses='view', owners='view'), {'yard': 'horse_list', 'manage': '', 'office': 'owner_list'}),
)


def _sidebar(html):
    return html[html.index('<aside class="app-sidebar'):html.index('</aside>')]


def _header(sidebar, label):
    """The href of a group's name in the sidebar, or None."""
    found = re.search(rf'<a href="([^"]+)" class="nav-link" title="{label}" @click="fromRail\(\)">', sidebar)
    return found.group(1) if found else None


@override_settings(TRAINING_ENABLED=True)
class FirstPageTests(TestCase):

    def users(self):
        for name, access, expected in ROLES:
            yield name, make_user_with_access(f'fp-{name}', **access), expected

    def test_each_group_opens_its_first_page(self):
        for name, user, expected in self.users():
            for key, url_name in expected.items():
                with self.subTest(role=name, group=key):
                    want = reverse(url_name) if url_name else ''
                    self.assertEqual(sections.first_url(user, key), want)

    def test_an_administrator_opens_horses_training_and_owners(self):
        admin = make_admin(username='fp-admin')
        self.assertEqual(sections.first_url(admin, 'yard'), reverse('horse_list'))
        self.assertEqual(sections.first_url(admin, 'manage'), reverse('training_home'))
        self.assertEqual(sections.first_url(admin, 'office'), reverse('owner_list'))

    @override_settings(TRAINING_ENABLED=False)
    def test_with_training_off_manage_opens_breeding(self):
        admin = make_admin(username='fp-admin2')
        self.assertEqual(sections.first_url(admin, 'manage'), reverse('breeding_list'))
        trainer = make_user_with_access('fp-trainer2', dashboard='full', training='full')
        self.assertEqual(sections.first_url(trainer, 'manage'), '')

    def test_owners_hidden_office_opens_invoices(self):
        user = make_user_with_access('fp-mix', dashboard='full', invoices='view', charges='view', staff='view')
        self.assertEqual(sections.first_url(user, 'office'), reverse('invoice_list'))

    def test_every_first_page_opens_for_its_role(self):
        # No loop and no "access denied". Farrier sends a role with Charges
        # and no Health on to the farrier visits (health.farrier_yard_views).
        for name, user, expected in self.users():
            self.client.force_login(user)
            for key, url_name in expected.items():
                if not url_name:
                    continue
                with self.subTest(role=name, group=key):
                    response = self.client.get(reverse(url_name), follow=True)
                    self.assertEqual(response.status_code, 200)
                    self.assertLessEqual(len(response.redirect_chain), 1)
                    self.assertEqual(list(get_messages(response.wsgi_request)), [])

    def test_the_sidebar_links_the_same_page(self):
        for name, user, expected in self.users():
            self.client.force_login(user)
            sidebar = _sidebar(self.client.get(sections.home_url(user), follow=True).content.decode())
            for key, url_name in expected.items():
                with self.subTest(role=name, group=key):
                    href = _header(sidebar, sections.get(key).label)
                    self.assertEqual(href, reverse(url_name) if url_name else None)
                    self.assertEqual(f'id="nav-group-{key}"' in sidebar, bool(url_name))

    def test_the_group_name_has_no_nav_key(self):
        # syncNav marks the page it opens, in the tree, not the name.
        self.client.force_login(make_admin(username='fp-admin3'))
        sidebar = _sidebar(self.client.get(reverse('horse_list')).content.decode())
        for key in ('yard', 'manage', 'office'):
            self.assertNotIn(f'data-nav="{key}"', sidebar)
        self.assertEqual(re.findall(r'data-nav="(\w+)"\s+class="nav-link-active"', sidebar), ['horses'])
        self.assertIn('class="nav-group is-open has-active"', sidebar)
        self.assertNotIn('nav-group-btn', sidebar)

    def test_the_nav_table_has_no_group_pages(self):
        keys = {key for key, _section, _prefixes in nav.NAV_LINKS}
        self.assertFalse(keys & {'yard', 'manage', 'office'})
        self.assertEqual(nav.active_key('/yard/'), '')


@override_settings(TRAINING_ENABLED=True)
class OldAddressTests(TestCase):

    def test_each_old_page_opens_the_groups_first_page(self):
        self.client.force_login(make_admin(username='old-admin'))
        cases = {'/yard/': 'horse_list', '/manage/': 'training_home', '/office/': 'owner_list'}
        for path, url_name in cases.items():
            with self.subTest(path=path):
                self.assertRedirects(self.client.get(path), reverse(url_name), fetch_redirect_response=False)

    def test_finances_opens_the_dashboard(self):
        self.client.force_login(make_admin(username='old-admin2'))
        self.assertRedirects(self.client.get('/finances/'), reverse('dashboard'), fetch_redirect_response=False)

    def test_a_role_without_the_group_opens_its_first_page(self):
        self.client.force_login(make_user_with_access('old-books', dashboard='full', invoices='full'))
        self.assertRedirects(self.client.get('/yard/'), reverse('dashboard'), fetch_redirect_response=False)
        self.assertRedirects(self.client.get('/office/'), reverse('invoice_list'), fetch_redirect_response=False)
        self.client.force_login(make_user_with_access('old-horses', horses='view'))
        self.assertRedirects(self.client.get('/office/'), reverse('horse_list'), fetch_redirect_response=False)

    def test_signed_out_goes_to_sign_in(self):
        response = self.client.get('/yard/')
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])


@override_settings(TRAINING_ENABLED=True)
class HomeTests(TestCase):

    def test_every_role_with_the_dashboard_opens_on_it(self):
        users = [make_admin(username='home-admin')] + [
            make_user_with_access(f'home-{name}', **access)
            for name, access, _expected in ROLES if access.get('dashboard')
        ]
        for user in users:
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(reverse('dashboard'))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, 'dashboard.html')
                self.assertEqual(sections.home_url(user), reverse('dashboard'))

    def test_signing_in_lands_on_the_dashboard(self):
        groom = make_user_with_access('home-groom2', password='pw', **GROOM)
        response = self.client.post(reverse('login'), {'username': groom.username, 'password': 'pw'}, follow=True)
        self.assertEqual(response.request['PATH_INFO'], reverse('dashboard'))

    def test_without_the_dashboard_it_opens_the_first_page_with_no_error(self):
        user = make_user_with_access('home-nodash', horses='view')
        self.client.force_login(user)
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, reverse('horse_list'), fetch_redirect_response=False)
        self.assertEqual(list(get_messages(response.wsgi_request)), [])

    def test_without_the_dashboard_and_any_page_it_opens_settings(self):
        user = make_user_with_access('home-none')
        self.assertEqual(sections.home_url(user), reverse('app_settings'))
        self.client.force_login(user)
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('app_settings'),
                             fetch_redirect_response=False)

    def test_a_farrier_login_opens_the_farrier_page(self):
        self.client.force_login(make_user_with_access('home-farrier', farrier_portal='full'))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], reverse('farrier:today'))

    def test_access_denied_goes_to_the_dashboard(self):
        self.client.force_login(make_user_with_access('home-books', dashboard='full', invoices='full'))
        self.assertRedirects(self.client.get(reverse('horse_list')), reverse('dashboard'),
                             fetch_redirect_response=False)

    def test_without_the_dashboard_access_denied_goes_to_the_first_page(self):
        from core.permissions import DENIED_MESSAGE

        self.client.force_login(make_user_with_access('home-horses', horses='view'))
        response = self.client.get(reverse('owner_list'))
        self.assertRedirects(response, reverse('horse_list'), fetch_redirect_response=False)
        self.assertEqual([str(m) for m in get_messages(response.wsgi_request)], [DENIED_MESSAGE])


class NavTests(TestCase):

    def page(self, user, url=None):
        self.client.force_login(user)
        return self.client.get(url or reverse('dashboard')).content.decode()

    def test_a_one_group_role_has_the_dashboard_link_and_tab(self):
        for user in (make_user_with_access('nav-groom', **GROOM),
                     make_user_with_access('nav-books', dashboard='full', invoices='full')):
            with self.subTest(user=user.username):
                html = self.page(user)
                self.assertIn('data-nav="dashboard"', _sidebar(html))
                bar = html[html.index('id="mobile-tab-bar"'):html.index('id="more-sheet"')]
                self.assertRegex(bar, r'data-nav="dashboard"\s+class="tab-bar-item active"')
                self.assertIn('<span class="tab-bar-label">Dashboard</span>', bar)

    def test_the_phone_menu_names_the_groups_as_headings(self):
        html = self.page(make_admin(username='nav-admin'))
        sheet = html[html.index('id="more-sheet"'):html.index('<!-- Account -->')]
        self.assertNotIn('sheet-group-link', sheet)
        self.assertNotIn('Overview', sheet)
        for label in ('Yard', 'Manage', 'Office'):
            self.assertIn(f'pb-2">{label}</p>', sheet)

    def test_no_heading_for_a_group_with_nothing_in_the_sheet(self):
        # Horses and Locations are tabs on the bar, so the sheet lists no
        # Yard page for this role.
        html = self.page(make_user_with_access('nav-hl', dashboard='full', horses='view', locations='view'))
        sheet = html[html.index('id="more-sheet"'):html.index('<!-- Account -->')]
        self.assertNotIn('pb-2">Yard</p>', sheet)


class DashboardTests(TestCase):

    def setUp(self):
        self.today = timezone.localdate()

    def get(self, user):
        self.client.force_login(user)
        return self.client.get(reverse('dashboard'))

    def test_the_page_is_the_dashboard(self):
        body = self.get(make_user_with_access('d-groom', **GROOM)).content.decode()
        self.assertIn('<title>Dashboard - EquiTab</title>', body)
        self.assertIn('<h1 class="page-title">Good ', body)
        self.assertIn('data-testid="install-card"', body)

    def test_the_charts_are_on_the_dashboard_with_finances(self):
        url = reverse('dashboard_charts')
        self.assertContains(self.get(make_admin(username='d-admin')), url)
        self.assertContains(self.get(make_user_with_access('d-fin', dashboard='full', finances='full')), url)
        self.assertNotContains(self.get(make_user_with_access('d-groom2', **GROOM)), url)

    def test_the_charts_can_be_hidden(self):
        admin = make_admin(username='d-admin2')
        pref = DashboardPreference.get_for(admin)
        layout = pref.resolved_layout()
        layout['charts']['visible'] = False
        pref.layout = layout
        pref.save()
        self.assertNotContains(self.get(admin), reverse('dashboard_charts'))

    def test_the_money_card_links_to_invoices(self):
        self.client.force_login(make_admin(username='d-admin3'))
        Owner.objects.create(name='Jo')
        body = self.client.get(reverse('dashboard_money')).content.decode()
        self.assertIn(f'href="{reverse("invoice_list")}" class="text-xs link tap-pad">Invoices', body)
        self.assertNotIn('Office &rarr;', body)

    def test_the_figures_of_the_old_pages_that_wait(self):
        from billing.models import ChargeRequest
        from staff.models import Shift, StaffMember

        admin = make_admin(username='d-admin4')
        keys = [t['key'] for t in metrics.build(admin, today=self.today)]
        for key in ('to_approve', 'staff', 'staff_hours', 'on_today', 'health_due', 'feed', 'unbilled', 'revenue'):
            self.assertNotIn(key, keys)
        horse = Horse.objects.create(name='Bella')
        owner = Owner.objects.create(name='Jo')
        ChargeRequest.objects.create(
            horse=horse, owner=owner, charge_type='other', date=self.today,
            description='Rug wash', amount=Decimal('12.50'), requested_by=admin,
        )
        Shift.objects.create(staff=StaffMember.objects.create(name='Pat'), date=self.today, part='all')
        keys = [t['key'] for t in metrics.build(admin, today=self.today)]
        self.assertIn('to_approve', keys)
        self.assertIn('on_today', keys)
        # The order: the yard's figures, Notifications, then the Office's.
        self.assertLess(keys.index('on_today'), keys.index('action'))
        self.assertLess(keys.index('outstanding'), keys.index('to_approve'))

    def test_a_groom_sees_no_office_figure(self):
        keys = {t['key'] for t in metrics.build(make_user_with_access('d-groom3', **GROOM), today=self.today)}
        self.assertEqual(keys, {'horses', 'ground', 'action'})

    def test_an_old_section_in_the_address_is_ignored(self):
        self.client.force_login(make_admin(username='d-admin5'))
        for name in ('dashboard_activity', 'dashboard_calendar'):
            with self.subTest(part=name):
                plain = self.client.get(reverse(name))
                for section in ('yard', 'office', 'nowhere'):
                    old = self.client.get(reverse(name), {'section': section})
                    self.assertEqual(old.status_code, 200)
                    self.assertEqual(len(old.content), len(plain.content))


class CalendarItemTests(TestCase):

    def setUp(self):
        self.client.force_login(make_admin(username='cal-admin'))

    def test_the_form_has_no_show_on_field(self):
        response = self.client.get(reverse('calendar_entry_add'), {'section': 'yard'}, **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="section"')
        self.assertNotContains(response, 'Show on')

    def test_an_old_section_value_is_not_saved(self):
        day = timezone.localdate() + timedelta(days=2)
        self.client.post(reverse('calendar_entry_add'), {
            'title': 'Hay delivery', 'date': day.isoformat(), 'section': 'office',
        }, **POPUP)
        entry = CalendarEntry.objects.get(title='Hay delivery')
        self.assertEqual(entry.section, '')

    def test_every_item_shows_on_the_dashboard(self):
        day = timezone.localdate() + timedelta(days=1)
        # An item put on the Office page before it went still shows.
        CalendarEntry.objects.create(title='Accountant', date=day, section='office')
        response = self.client.get(reverse('dashboard_calendar'), {'month': f'{day:%Y-%m}', 'day': day.isoformat()})
        self.assertContains(response, 'Accountant')
