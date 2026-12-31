"""Fixes from the owners review (December 2026).

- The owner list's heading counts every owner, not only the 50 on the page.
- The horse list's owner filter (the pane's "See in the list") finds a
  co-owner's horses, not only the horses whose stay is billed to them.
"""

from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access


class OwnerListCountTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin())

    def test_the_heading_counts_every_owner_not_the_page(self):
        Owner.objects.bulk_create([Owner(name=f'Owner {i:03d}') for i in range(60)])
        body = self.client.get(reverse('owner_list')).content.decode()
        self.assertIn('60 owners', body)
        self.assertNotIn('50 owners', body)

    def test_one_owner_is_singular(self):
        Owner.objects.create(name='Only One')
        self.assertIn('1 owner<', self.client.get(reverse('owner_list')).content.decode())


class HorseListOwnerFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        today = timezone.localdate()
        cls.main = Owner.objects.create(name='Main Owner')
        cls.co = Owner.objects.create(name='Zebedee Partridge')
        cls.other = Owner.objects.create(name='Other Owner')
        location = Location.objects.create(name='Top field', site='Home')
        rate = RateType.objects.create(name='Grass', daily_rate=Decimal('5.00'))
        cls.shared = Horse.objects.create(name='Shared Horse')
        OwnershipShare.objects.create(
            horse=cls.shared, owner=cls.main, share_percentage=Decimal('60'), is_primary_contact=True)
        OwnershipShare.objects.create(horse=cls.shared, owner=cls.co, share_percentage=Decimal('40'))
        Placement.objects.create(
            horse=cls.shared, owner=cls.main, location=location, rate_type=rate,
            start_date=today - timedelta(days=10))
        cls.unrelated = Horse.objects.create(name='Unrelated Horse')
        OwnershipShare.objects.create(
            horse=cls.unrelated, owner=cls.other, share_percentage=Decimal('100'), is_primary_contact=True)
        Placement.objects.create(
            horse=cls.unrelated, owner=cls.other, location=location, rate_type=rate,
            start_date=today - timedelta(days=10))

    def setUp(self):
        self.client.force_login(make_admin())

    def names(self, **params):
        response = self.client.get(reverse('horse_list'), params)
        return sorted(h.name for h in response.context['horses'])

    def test_a_co_owner_finds_the_horse_they_share(self):
        self.assertEqual(self.names(owner=self.co.pk), ['Shared Horse'])

    def test_the_primary_owner_still_finds_it(self):
        self.assertEqual(self.names(owner=self.main.pk), ['Shared Horse'])

    def test_a_horse_billed_by_its_stay_alone_is_still_found(self):
        """No shares at all: the stay's owner is the owner."""
        loner = Horse.objects.create(name='Stay Only')
        Placement.objects.create(
            horse=loner, owner=self.other, location=Location.objects.first(),
            rate_type=RateType.objects.first(), start_date=timezone.localdate())
        self.assertEqual(self.names(owner=self.other.pk), ['Stay Only', 'Unrelated Horse'])

    def test_search_finds_a_horse_by_a_co_owner_s_name(self):
        self.assertEqual(self.names(search='Partridge'), ['Shared Horse'])


class OneOwnerRuleTests(TestCase):
    """Item 5.2: every page, job and bill names the same owner of record.

    The rule (core.models.owner_from): the primary share, else the
    largest, and on a tie the share made first; with no shares, the open
    stay. It was written out in seven places that broke a tie differently.
    """

    @classmethod
    def setUpTestData(cls):
        cls.first = Owner.objects.create(name='Zara First')
        cls.second = Owner.objects.create(name='Adam Second')
        cls.location = Location.objects.create(name='Top field', site='Home')
        cls.rate = RateType.objects.create(name='Grass', daily_rate=Decimal('5.00'))

    def horse(self, name, shares, stay_owner=None):
        horse = Horse.objects.create(name=name)
        for owner, pct, primary in shares:
            share = OwnershipShare(horse=horse, owner=owner, share_percentage=Decimal(pct),
                                   is_primary_contact=primary)
            share._total_checked_by_formset = True
            share.save()
        if stay_owner is not None:
            Placement.objects.create(horse=horse, owner=stay_owner, location=self.location,
                                     rate_type=self.rate, start_date=timezone.localdate())
        return horse

    def every_reading(self, horse):
        """The owner as each path reads it."""
        from core.models import prime_current_owners
        from core.services import PlacementService

        readings = {'property': Horse.objects.get(pk=horse.pk).current_owner}
        primed = Horse.objects.get(pk=horse.pk)
        prime_current_owners([primed])
        readings['reminder jobs'] = primed.current_owner
        prefetched = Horse.objects.prefetch_related('ownership_shares__owner').get(pk=horse.pk)
        readings['prefetched'] = prefetched.current_owner
        self.client.force_login(make_admin(username=f'admin{horse.pk}'))
        response = self.client.get(reverse('horse_list'), {'group': 'owner'})
        readings['horse list'] = next(
            h.resolved_owner for h in response.context['horses'] if h.pk == horse.pk)
        PlacementService.sync_placement_owner(horse)
        readings['billed stay'] = horse.placements.get(end_date__isnull=True).owner
        return readings

    def test_a_fifty_fifty_tie_goes_to_the_share_made_first_everywhere(self):
        horse = self.horse('Even Split', [(self.first, 50, False), (self.second, 50, False)],
                           stay_owner=self.second)
        readings = self.every_reading(horse)
        self.assertEqual(set(readings.values()), {self.first}, readings)

    def test_the_primary_contact_wins_over_a_larger_share_everywhere(self):
        horse = self.horse('Small Primary', [(self.first, 70, False), (self.second, 30, True)],
                           stay_owner=self.first)
        readings = self.every_reading(horse)
        self.assertEqual(set(readings.values()), {self.second}, readings)

    def test_no_shares_falls_back_to_the_stay(self):
        horse = self.horse('Stay Only', [], stay_owner=self.second)
        readings = self.every_reading(horse)
        self.assertEqual(set(readings.values()), {self.second}, readings)

    def test_the_prefetched_reading_costs_no_query(self):
        horse = self.horse('Quiet', [(self.first, 100, True)], stay_owner=self.first)
        prefetched = Horse.objects.prefetch_related('ownership_shares__owner').get(pk=horse.pk)
        with self.assertNumQueries(0):
            self.assertEqual(prefetched.primary_owner, self.first)


class LegacyOwnershipTests(TestCase):
    """Item 5.1: the legacy dated table (HorseOwnership) is kept and
    readable, no longer blocks deleting an owner who has nothing else,
    and is part of an owner's data."""

    @classmethod
    def setUpTestData(cls):
        from core.models import HorseOwnership
        cls.owner = Owner.objects.create(name='Legacy Only')
        cls.horse = Horse.objects.create(name='Old Timer')
        cls.row = HorseOwnership.objects.create(
            horse=cls.horse, owner=cls.owner, share_percentage=Decimal('50'),
            effective_from=timezone.localdate() - timedelta(days=900),
            effective_to=timezone.localdate() - timedelta(days=400), notes='Paid by her brother',
        )

    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)

    def test_a_legacy_row_alone_is_not_history(self):
        self.assertFalse(self.owner.has_history)
        self.assertEqual(self.owner.history_counts(), {})
        self.assertEqual(self.owner.legacy_ownership_count, 1)

    def test_the_delete_names_the_legacy_rows_and_takes_them(self):
        from core.models import HorseOwnership
        page = self.client.get(reverse('owner_detail', args=[self.owner.pk])).content.decode()
        self.assertIn('Delete owner', page)
        self.assertIn('1 dated ownership record from the old ownership table', page)
        self.client.post(reverse('owner_delete', args=[self.owner.pk]))
        self.assertFalse(Owner.objects.filter(pk=self.owner.pk).exists())
        self.assertFalse(HorseOwnership.objects.filter(pk=self.row.pk).exists())

    def test_an_owner_with_real_history_still_only_archives(self):
        from core.models import HorseOwnership
        OwnershipShare.objects.create(horse=self.horse, owner=self.owner, share_percentage=Decimal('100'))
        self.client.post(reverse('owner_delete', args=[self.owner.pk]))
        self.assertTrue(Owner.objects.filter(pk=self.owner.pk).exists())
        self.assertTrue(HorseOwnership.objects.filter(pk=self.row.pk).exists())

    def test_the_data_export_includes_the_legacy_rows(self):
        import io
        import zipfile

        from core import gdpr
        archive = zipfile.ZipFile(io.BytesIO(gdpr.export_owner(self.owner)))
        text = archive.read('earlier_ownership.csv').decode()
        self.assertIn('Old Timer', text)
        self.assertIn('Paid by her brother', text)
        self.assertIn('earlier_ownership.csv', archive.read('README.txt').decode())

    def test_erasing_clears_notes_on_shares_and_legacy_rows(self):
        from core import gdpr
        share = OwnershipShare.objects.create(
            horse=Horse.objects.create(name='Departed'), owner=self.owner,
            share_percentage=Decimal('100'), notes='Ring her husband')
        self.owner.is_archived = True
        self.owner.save()
        gdpr.erase_contact_details(self.owner)
        share.refresh_from_db()
        self.row.refresh_from_db()
        self.assertEqual(share.notes, '')
        self.assertEqual(self.row.notes, '')

    def test_the_admin_shows_the_rows_and_allows_no_change(self):
        self.admin.is_staff = self.admin.is_superuser = True
        self.admin.save()
        listing = self.client.get(reverse('admin:core_horseownership_changelist'))
        self.assertContains(listing, 'Old Timer')
        self.assertEqual(self.client.get(reverse('admin:core_horseownership_add')).status_code, 403)

    def test_the_check_command_reports_and_writes_a_csv(self):
        import os
        import tempfile
        from io import StringIO

        from django.core.management import call_command
        out = StringIO()
        path = os.path.join(tempfile.mkdtemp(), 'legacy.csv')
        call_command('check_legacy_ownership', '--csv', path, stdout=out)
        self.assertIn('1 legacy ownership row', out.getvalue())
        self.assertIn('Ended: history only', out.getvalue())
        with open(path, encoding='utf-8') as handle:
            self.assertIn('Old Timer', handle.read())

    def test_the_check_command_says_when_the_table_is_empty(self):
        from io import StringIO

        from django.core.management import call_command

        from core.models import HorseOwnership
        HorseOwnership.objects.all().delete()
        out = StringIO()
        call_command('check_legacy_ownership', stdout=out)
        self.assertIn('empty', out.getvalue())


def _invoice_for(owner, number='DEC-1'):
    from datetime import date

    from invoicing.models import Invoice
    return Invoice.objects.create(
        owner=owner, invoice_number=number, period_start=date(2026, 3, 1), period_end=date(2026, 3, 31),
        subtotal=Decimal('10'), total=Decimal('10'), status=Invoice.Status.SENT,
    )


def _due_vaccination(owner):
    from health.models import Vaccination, VaccinationType
    horse = Horse.objects.create(name='Mail Horse')
    OwnershipShare.objects.create(horse=horse, owner=owner, share_percentage=100, is_primary_contact=True)
    vtype = VaccinationType.objects.create(name='Flu')
    today = timezone.localdate()
    return Vaccination.objects.create(
        horse=horse, vaccination_type=vtype,
        date_given=today - timedelta(days=350), next_due_date=today + timedelta(days=10),
    )


class OwnerContactDetailsTests(TestCase):
    """Item 5.4: a preferred channel and separate addresses for invoices
    and for updates, each falling back to the main email."""

    def test_each_address_falls_back_to_the_main_email(self):
        owner = Owner(name='A', email='main@example.com')
        self.assertEqual(owner.billing_email, 'main@example.com')
        self.assertEqual(owner.updates_address, 'main@example.com')
        owner.invoice_email = 'accounts@example.com'
        owner.updates_email = 'manager@example.com'
        self.assertEqual(owner.billing_email, 'accounts@example.com')
        self.assertEqual(owner.updates_address, 'manager@example.com')

    def test_invoices_and_statements_go_to_the_invoice_address(self):
        from unittest import mock

        from django.core import mail

        from notifications.emails import send_invoice_email, send_owner_statement
        owner = Owner.objects.create(name='Billed', email='main@example.com', invoice_email='accounts@example.com')
        with mock.patch('invoicing.pdf.generate_invoice_pdf') as pdf, \
                mock.patch('invoicing.pdf.generate_owner_statement_pdf') as statement_pdf:
            pdf.return_value.read.return_value = b'%PDF-1.4'
            statement_pdf.return_value.read.return_value = b'%PDF-1.4'
            self.assertTrue(send_invoice_email(_invoice_for(owner)))
            self.assertTrue(send_owner_statement(owner))
        self.assertEqual([m.to for m in mail.outbox], [['accounts@example.com'], ['accounts@example.com']])

    def test_health_reminders_go_to_the_updates_address(self):
        from django.core import mail

        from notifications.emails import send_vaccination_digest
        owner = Owner.objects.create(name='Cared', email='main@example.com', updates_email='manager@example.com')
        send_vaccination_digest(owner, [_due_vaccination(owner)])
        self.assertEqual(mail.outbox[0].to, ['manager@example.com'])

    def test_a_bounce_stops_only_the_address_that_bounced(self):
        from django.core import mail

        from notifications.emails import send_invoice_email, send_vaccination_digest
        from notifications.views import mark_bounced
        owner = Owner.objects.create(name='Half', email='main@example.com', invoice_email='accounts@example.com')
        self.assertEqual(mark_bounced('ACCOUNTS@example.com', 'HardBounce'), 1)
        owner.refresh_from_db()
        self.assertEqual(owner.bounced_address, 'ACCOUNTS@example.com')
        self.assertFalse(send_invoice_email(_invoice_for(owner)))
        send_vaccination_digest(owner, [_due_vaccination(owner)])
        self.assertEqual([m.to for m in mail.outbox], [['main@example.com']])

    def test_an_old_bounce_with_no_address_is_the_main_email(self):
        from notifications.mail import can_email
        owner = Owner.objects.create(name='Old', email='main@example.com', invoice_email='accounts@example.com',
                                     email_bounced_at=timezone.now())
        self.assertFalse(can_email(owner, owner.email))
        self.assertTrue(can_email(owner, owner.billing_email))

    def form_data(self, owner, **changes):
        data = {
            'name': owner.name, 'email': owner.email, 'phone': '', 'address': '', 'account_code': '',
            'invoice_reference': '', 'invoice_email': owner.invoice_email, 'updates_email': owner.updates_email,
            'preferred_channel': owner.preferred_channel, 'email_health_reminders': 'on', 'notes': '',
        }
        data.update(changes)
        return data

    def test_replacing_the_bounced_address_clears_the_flag_and_others_do_not(self):
        from core.forms import OwnerForm
        owner = Owner.objects.create(
            name='Fix', email='main@example.com', invoice_email='dead@example.com',
            email_bounced_at=timezone.now(), email_bounced_address='dead@example.com')
        form = OwnerForm(self.form_data(owner, email='other@example.com'), instance=owner)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNotNone(form.save().email_bounced_at)
        form = OwnerForm(self.form_data(owner, invoice_email='alive@example.com'), instance=owner)
        self.assertTrue(form.is_valid(), form.errors)
        saved = form.save()
        self.assertIsNone(saved.email_bounced_at)
        self.assertEqual(saved.email_bounced_address, '')

    def test_a_post_without_a_channel_keeps_email(self):
        from core.forms import OwnerForm
        owner = Owner.objects.create(name='Script', email='s@example.com')
        data = self.form_data(owner)
        del data['preferred_channel']
        form = OwnerForm(data, instance=owner)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().preferred_channel, Owner.Channel.EMAIL)

    def test_the_owner_page_shows_the_channel_and_the_links(self):
        self.client.force_login(make_admin())
        owner = Owner.objects.create(
            name='Chatty', email='c@example.com', phone='07700 900123', invoice_email='acc@example.com',
            preferred_channel=Owner.Channel.WHATSAPP)
        page = self.client.get(reverse('owner_detail', args=[owner.pk])).content.decode()
        self.assertIn('WhatsApp', page)
        self.assertIn('https://wa.me/447700900123', page)
        self.assertIn('sms:07700 900123', page)
        self.assertIn('Invoices go to', page)
        self.assertIn('acc@example.com', page)

    def test_whatsapp_numbers(self):
        from core.templatetags.ui_extras import whatsapp_url
        self.assertEqual(whatsapp_url('07700 900123'), 'https://wa.me/447700900123')
        self.assertEqual(whatsapp_url('+353 87 123 4567'), 'https://wa.me/353871234567')
        self.assertEqual(whatsapp_url('0033 6 12 34 56 78'), 'https://wa.me/33612345678')
        self.assertEqual(whatsapp_url(''), '')
        self.assertEqual(whatsapp_url('n/a'), '')

    def test_the_export_and_the_csv_carry_the_new_details(self):
        import io
        import zipfile

        from core import gdpr
        owner = Owner.objects.create(name='Exported', email='e@example.com', invoice_email='acc@example.com',
                                     updates_email='mgr@example.com', preferred_channel=Owner.Channel.TEXT)
        text = zipfile.ZipFile(io.BytesIO(gdpr.export_owner(owner))).read('owner.csv').decode()
        for value in ('acc@example.com', 'mgr@example.com', 'Text message'):
            self.assertIn(value, text)
        self.client.force_login(make_admin())
        csv_text = b''.join(self.client.get(reverse('owners_csv')).streaming_content).decode() \
            if hasattr(self.client.get(reverse('owners_csv')), 'streaming_content') \
            else self.client.get(reverse('owners_csv')).content.decode()
        self.assertIn('Send invoices to', csv_text)
        self.assertIn('mgr@example.com', csv_text)


class OwnerSignInLinkTests(TestCase):
    """Item 5.3: an owner can be tied to one sign-in, for the owner
    portal. The link gives no access, and erasing the owner breaks it."""

    def test_one_sign_in_per_owner_and_deleting_the_user_keeps_the_owner(self):
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_user(username='jane', password='pw')
        owner = Owner.objects.create(name='Jane', user=user)
        self.assertEqual(user.owner_records.get(), owner)
        user.delete()
        owner.refresh_from_db()
        self.assertIsNone(owner.user)

    def test_a_linked_owner_user_gets_no_yard_office(self):
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_user(username='portal', password='pw')
        Owner.objects.create(name='Portal Owner', user=user)
        self.client.force_login(user)
        self.assertNotEqual(self.client.get(reverse('owner_list')).status_code, 200)

    def test_erasing_unlinks_the_sign_in(self):
        from django.contrib.auth import get_user_model

        from core import gdpr
        user = get_user_model().objects.create_user(username='gone', password='pw')
        owner = Owner.objects.create(name='Gone', user=user, is_archived=True)
        gdpr.erase_contact_details(owner)
        owner.refresh_from_db()
        self.assertIsNone(owner.user)
        self.assertTrue(get_user_model().objects.filter(pk=user.pk).exists())


class OwnerFormGroupTests(TestCase):
    """UI item 4: the owner form has four groups, on the page and in the
    pop-up."""

    def setUp(self):
        self.client.force_login(make_admin())

    def test_the_page_has_the_four_groups(self):
        page = self.client.get(reverse('owner_create')).content.decode()
        for title in ('>Contact<', '>Invoices and payments<', '>Updates and reminders<', '>Notes<'):
            self.assertIn(title, page)
        self.assertNotIn('Contact Details', page)

    def test_the_pop_up_has_the_groups_and_every_field_once(self):
        response = self.client.get(reverse('owner_create'), HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')
        page = response.content.decode()
        for title in ('Invoices and payments', 'Updates and reminders'):
            self.assertIn(title, page)
        for name in ('invoice_email', 'updates_email', 'account_code', 'notes', 'preferred_channel'):
            self.assertEqual(page.count(f'name="{name}"'), 1, name)


class OwnerListMoneyAndFilterTests(TestCase):
    """UI item 3: the owner list shows what each owner owes, and filters
    to who owes money, who is overdue and whose email is not arriving."""

    @classmethod
    def setUpTestData(cls):
        from datetime import date

        from invoicing.models import Invoice, Payment

        def invoice(owner, number, total, status, paid=(), voided=()):
            inv = Invoice.objects.create(
                owner=owner, invoice_number=number, period_start=date(2026, 3, 1),
                period_end=date(2026, 3, 31), subtotal=Decimal(total), total=Decimal(total), status=status)
            for amount in paid:
                Payment.objects.create(invoice=inv, date=date(2026, 4, 2), amount=Decimal(amount))
            for amount in voided:
                Payment.all_objects.create(invoice=inv, date=date(2026, 4, 2), amount=Decimal(amount),
                                           voided_at=timezone.now())
            return inv

        cls.debtor = Owner.objects.create(name='Debbie Debtor', email='d@example.com')
        invoice(cls.debtor, 'B-1', '100', Invoice.Status.SENT, paid=['40'], voided=['30'])
        invoice(cls.debtor, 'B-2', '50', Invoice.Status.OVERDUE)
        invoice(cls.debtor, 'B-3', '999', Invoice.Status.PAID, paid=['999'])
        invoice(cls.debtor, 'B-4', '500', Invoice.Status.DRAFT)
        cls.small = Owner.objects.create(name='Sam Small', email='s@example.com')
        invoice(cls.small, 'B-5', '20', Invoice.Status.SENT)
        cls.clear = Owner.objects.create(name='Clara Clear', email='c@example.com')
        invoice(cls.clear, 'B-6', '10', Invoice.Status.SENT, paid=['25'])  # overpaid: owes nothing
        cls.bounced = Owner.objects.create(name='Bob Bounced', email='b@example.com',
                                           email_bounced_at=timezone.now())
        cls.silent = Owner.objects.create(name='Nora Noemail')

    def setUp(self):
        self.client.force_login(make_admin())

    def owners(self, **params):
        return list(self.client.get(reverse('owner_list'), params).context['owners'])

    def test_the_balance_follows_the_owner_page_rule(self):
        from core.views.owners import _owner_money
        rows = {o.pk: o for o in self.owners()}
        self.assertEqual(rows[self.debtor.pk].balance, Decimal('110.00'))
        self.assertTrue(rows[self.debtor.pk].has_overdue)
        self.assertEqual(rows[self.small.pk].balance, Decimal('20.00'))
        self.assertFalse(rows[self.small.pk].has_overdue)
        self.assertEqual(rows[self.clear.pk].balance, Decimal('0.00'))
        for owner in (self.debtor, self.small, self.clear):
            page_figure = _owner_money(make_admin(username=f'm{owner.pk}'), owner, [])['outstanding']
            self.assertEqual(rows[owner.pk].balance, page_figure, owner.name)

    def test_the_filters(self):
        # "Owed to you": everyone with a balance, the overdue ones first.
        owed = [o.pk for o in self.owners(show='owed', sort='name')]
        self.assertEqual(set(owed), {self.debtor.pk, self.small.pk})
        self.assertEqual(owed[0], self.debtor.pk)
        # "Need fixing": email not arriving, or no email at all.
        self.assertEqual({o.pk for o in self.owners(show='fix')}, {self.bounced.pk, self.silent.pk})

    def test_the_old_filter_links_still_work(self):
        self.assertEqual({o.pk for o in self.owners(show='owes')}, {self.debtor.pk, self.small.pk})
        self.assertEqual({o.pk for o in self.owners(show='overdue')}, {self.debtor.pk, self.small.pk})
        self.assertEqual({o.pk for o in self.owners(show='bounced')}, {self.bounced.pk, self.silent.pk})
        self.assertEqual({o.pk for o in self.owners(show='no-email')}, {self.bounced.pk, self.silent.pk})

    def test_need_fixing_says_why(self):
        page = self.client.get(reverse('owner_list'), {'show': 'fix'}).content.decode()
        self.assertIn('Email not arriving', page)
        self.assertIn('No email', page)

    def test_an_unknown_filter_shows_everyone(self):
        self.assertEqual(len(self.owners(show='nonsense')), 5)

    def test_sort_by_balance(self):
        names = [o.name for o in self.owners(sort='balance')]
        self.assertEqual(names[:2], ['Debbie Debtor', 'Sam Small'])

    def test_the_page_shows_the_balance_column_and_chips(self):
        page = self.client.get(reverse('owner_list')).content.decode()
        self.assertIn('data-testid="owner-sort-balance"', page)
        self.assertIn('£110.00', page)
        for label in ('Owed to you', 'Need fixing', 'Sort largest balance first'):
            self.assertIn(label, page)

    def test_a_filter_keeps_the_search_and_drops_the_page(self):
        page = self.client.get(reverse('owner_list'), {'search': 'o', 'page': '1'}).content.decode()
        self.assertIn('href="?search=o&amp;balance=owed"', page)

    def test_a_filter_with_no_match_says_so(self):
        Owner.objects.update(email_bounced_at=None, email='someone@example.com')
        page = self.client.get(reverse('owner_list'), {'show': 'fix'}).content.decode()
        self.assertIn('No owner matches this filter.', page)

    def test_a_role_without_invoices_sees_no_money(self):
        from core.roles_testutils import make_user_with_access
        self.client.force_login(make_user_with_access('nomoney', owners='view'))
        response = self.client.get(reverse('owner_list'), {'show': 'owed', 'sort': 'balance'})
        page = response.content.decode()
        self.assertNotIn('owner-sort-balance', page)
        self.assertNotIn('balance first', page)
        self.assertNotIn('£110.00', page)
        self.assertNotIn('Owed to you', page)
        self.assertIn('Need fixing', page)
        self.assertEqual(len(response.context['owners']), 5)
        self.assertFalse(hasattr(response.context['owners'][0], 'balance'))

    def test_the_query_count_does_not_grow_with_owners(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as few:
            self.client.get(reverse('owner_list'))
        Owner.objects.bulk_create([Owner(name=f'More {i:02d}') for i in range(30)])
        with CaptureQueriesContext(connection) as many:
            self.client.get(reverse('owner_list'))
        self.assertEqual(len(few.captured_queries), len(many.captured_queries))


class OwnerFilterMenuTests(TestCase):
    """The Filter menu in the bar of the owner table: a choice in each
    group, and the groups work together."""

    @classmethod
    def setUpTestData(cls):
        from datetime import date

        from core.models import BillingBusiness
        from invoicing.models import Invoice

        today = timezone.localdate()
        rate = RateType.objects.create(name='Grass', daily_rate=Decimal('5.00'))
        north = Location.objects.create(name='Top paddock', site='North')
        south = Location.objects.create(name='Low paddock', site='South')
        cls.trn = BillingBusiness.objects.create(business_name='Training Ltd', invoice_prefix='TRN')

        def owner(name, *stays, owes=None, **fields):
            person = Owner.objects.create(name=name, **fields)
            for location, ended in stays:
                horse = Horse.objects.create(name=f'{name} at {location.site} {ended}')
                OwnershipShare.objects.create(
                    horse=horse, owner=person, share_percentage=Decimal('100'), is_primary_contact=True)
                Placement.objects.create(
                    horse=horse, owner=person, location=location, rate_type=rate, start_date=today - timedelta(days=9),
                    end_date=today - timedelta(days=2) if ended else None)
            if owes:
                Invoice.objects.create(
                    owner=person, invoice_number=f'F-{person.pk}', period_start=date(2026, 3, 1),
                    period_end=date(2026, 3, 31), subtotal=Decimal('50'), total=Decimal('50'), status=owes)

        owner('Amy', (north, False), owes=Invoice.Status.SENT, phone='01', email='a@example.com')
        owner('Ben', (south, False), owes=Invoice.Status.OVERDUE, phone='02')
        owner('Cat', (north, False), (south, True), email='c@example.com', business=cls.trn)
        owner('Dan', phone='04', email='d@example.com')

    def setUp(self):
        self.client.force_login(make_admin())

    def names(self, **params):
        return [o.name for o in self.client.get(reverse('owner_list'), {'sort': 'name', **params}).context['owners']]

    def test_each_choice(self):
        for key, value, expected in (
            ('balance', 'owed', ['Ben', 'Amy']),  # the overdue one first
            ('balance', 'overdue', ['Ben']),
            ('balance', 'clear', ['Cat', 'Dan']),
            ('horses', 'yes', ['Amy', 'Ben', 'Cat']),
            ('horses', 'no', ['Dan']),
            ('contact', 'fix', ['Ben']),
            ('contact', 'no-phone', ['Cat']),
            ('site', 'North', ['Amy', 'Cat']),
            ('site', 'South', ['Ben']),  # Cat's stay there has ended
            ('business', 'main', ['Amy', 'Ben', 'Dan']),
            ('business', str(self.trn.pk), ['Cat']),
        ):
            with self.subTest(f'{key}={value}'):
                self.assertEqual(self.names(**{key: value}), expected)

    def test_groups_work_together(self):
        self.assertEqual(self.names(balance='clear', horses='yes'), ['Cat'])
        self.assertEqual(self.names(balance='owed', site='North'), ['Amy'])

    def test_an_unknown_choice_shows_everyone(self):
        self.assertEqual(self.names(balance='x', horses='x', site='x', business='999'), ['Amy', 'Ben', 'Cat', 'Dan'])

    def test_the_bar_says_what_is_on(self):
        response = self.client.get(reverse('owner_list'), {'balance': 'clear', 'horses': 'yes'})
        self.assertEqual(response.context['filter_count'], 2)
        self.assertEqual(response.context['filter_summary'], 'Nothing owed · With horses')
        self.assertFalse(any(link['active'] for link in response.context['owner_filter_links']))

    def test_a_chip_keeps_the_other_groups_and_all_clears_them(self):
        response = self.client.get(reverse('owner_list'), {'show': 'fix', 'horses': 'yes'})
        chips = {link['label']: link['url'] for link in response.context['owner_filter_links']}
        self.assertEqual(chips['Owed to you'], '?horses=yes&balance=owed')
        self.assertEqual(chips['All'], reverse('owner_list'))

    def test_the_menu_stays_when_nothing_matches(self):
        page = self.client.get(reverse('owner_list'), {'balance': 'overdue', 'horses': 'no'}).content.decode()
        self.assertIn('No owner matches this filter.', page)
        self.assertIn('data-testid="owner-filter-menu"', page)
        self.assertIn('id="owner-rows"', page)

    def test_a_choice_in_the_menu_gives_a_short_address(self):
        params = {'balance': '', 'horses': 'yes', 'contact': '', 'site': '', 'search': 'a'}
        response = self.client.get(reverse('owner_list'), params, HTTP_HX_REQUEST='true', HTTP_HX_TARGET='owner-rows')
        self.assertEqual(response['HX-Push-Url'], reverse('owner_list') + '?search=a&horses=yes')
        self.assertNotIn('HX-Push-Url', self.client.get(reverse('owner_list'), params))

    def test_a_role_without_invoices_has_no_money_groups(self):
        self.client.force_login(make_user_with_access('nomoney-menu', owners='view'))
        response = self.client.get(reverse('owner_list'), {'balance': 'overdue', 'business': str(self.trn.pk)})
        self.assertEqual([g.key for g in response.context['filter_groups']], ['horses', 'contact', 'site'])
        self.assertEqual(len(response.context['owners']), 4)


class OwnersSetBusinessTests(TestCase):
    """"Invoice from" on the owner list: the column, and Select to set it
    for many owners."""

    @classmethod
    def setUpTestData(cls):
        from datetime import date

        from core.models import BillingBusiness
        from invoicing.models import Invoice
        cls.trn = BillingBusiness.objects.create(business_name='Training Ltd', invoice_prefix='TRN')
        cls.amy, cls.ben, cls.cat = (Owner.objects.create(name=n) for n in ('Amy', 'Ben', 'Cat'))
        cls.draft = Invoice.objects.create(
            owner=cls.amy, invoice_number='D-1', period_start=date(2026, 3, 1), period_end=date(2026, 3, 31),
            subtotal=Decimal('50'), total=Decimal('50'), status=Invoice.Status.DRAFT)

    def setUp(self):
        self.client.force_login(make_admin())

    def post(self, business, *owners, **extra):
        return self.client.post(reverse('owners_set_business'), {
            'business': business, 'owner_ids': [o.pk for o in owners], **extra}, follow=True)

    def business_ids(self):
        return list(Owner.objects.order_by('name').values_list('business', flat=True))

    def test_the_ticked_owners_change_and_the_history_keeps_it(self):
        response = self.post(str(self.trn.pk), self.amy, self.ben, next=reverse('owner_list') + '?horses=no')
        self.assertEqual(self.business_ids(), [self.trn.pk, self.trn.pk, None])
        self.assertRedirects(response, reverse('owner_list') + '?horses=no')
        self.assertEqual(self.amy.history.first().business_id, self.trn.pk)
        self.assertContains(response, '2 owners changed. New invoices are from Training Ltd.')

    def test_a_draft_does_not_change_and_the_message_says_so(self):
        response = self.post(str(self.trn.pk), self.amy)
        self.draft.refresh_from_db()
        self.assertIsNone(self.draft.business)
        self.assertContains(response, '1 draft invoice of this owner is still from another business.')
        self.assertNotContains(self.post('main', self.amy), 'still from another business')

    def test_back_to_the_main_business(self):
        self.post(str(self.trn.pk), self.amy)
        self.post('main', self.amy)
        self.assertEqual(self.business_ids(), [None, None, None])

    def test_a_bad_choice_or_no_owner_changes_nothing(self):
        self.assertContains(self.post('999', self.amy), 'Choose a business.')
        self.assertContains(self.post(str(self.trn.pk)), 'Select one or more owners.')
        self.assertEqual(self.business_ids(), [None, None, None])

    def test_who_can_set_it(self):
        for name, access, status in (('v', {'owners': 'view', 'invoices': 'full'}, 403), ('m', {'owners': 'full'}, 403),
                                     ('ok', {'owners': 'full', 'invoices': 'view'}, 200)):
            with self.subTest(access):
                self.client.force_login(make_user_with_access(f'biz-{name}', **access))
                page = self.client.get(reverse('owner_list')).content.decode()
                self.assertEqual('data-testid="owner-select"' in page, status == 200)
                self.assertEqual(self.post('main', self.amy).status_code, status)

    def test_the_column_shows_only_with_a_second_business(self):
        self.assertContains(self.client.get(reverse('owner_list')), 'data-testid="owner-business"')
        self.trn.delete()
        page = self.client.get(reverse('owner_list')).content.decode()
        self.assertNotIn('data-testid="owner-business"', page)
        self.assertNotIn('data-testid="owner-select"', page)


class OwnerListSortTests(TestCase):
    """The owner list sorts from its column headers (December 2026): Name
    A to Z, Horses by number, Balance by amount. A second click turns the
    order round. The list opens on the most horses first, for every yard."""

    @classmethod
    def setUpTestData(cls):
        from datetime import date

        from invoicing.models import Invoice

        today = timezone.localdate()
        location = Location.objects.create(name='Top paddock', site='Home')
        rate = RateType.objects.create(name='Grass', daily_rate=Decimal('5.00'))

        def owner(name, horses, owes=None):
            person = Owner.objects.create(name=name)
            for i in range(horses):
                horse = Horse.objects.create(name=f'{name} horse {i}')
                OwnershipShare.objects.create(
                    horse=horse, owner=person, share_percentage=Decimal('100'), is_primary_contact=True)
                Placement.objects.create(horse=horse, owner=person, location=location, rate_type=rate,
                                         start_date=today - timedelta(days=5))
            if owes:
                Invoice.objects.create(
                    owner=person, invoice_number=f'S-{person.pk}', period_start=date(2026, 3, 1),
                    period_end=date(2026, 3, 31), subtotal=Decimal(owes), total=Decimal(owes),
                    status=Invoice.Status.SENT)
            return person

        cls.amy = owner('Amy Able', 1, owes='300')
        cls.ben = owner('Ben Bold', 3, owes='20')
        cls.cat = owner('Cat Cole', 2)
        cls.dan = owner('Dan Dale', 3)

    def setUp(self):
        self.client.force_login(make_admin())

    def names(self, **params):
        return [o.name for o in self.client.get(reverse('owner_list'), params).context['owners']]

    def test_the_list_opens_on_the_most_horses_first(self):
        # Ben and Dan have 3 each: A to Z between them.
        self.assertEqual(self.names(), ['Ben Bold', 'Dan Dale', 'Cat Cole', 'Amy Able'])

    def test_fewest_horses_first(self):
        self.assertEqual(self.names(sort='horses-asc'), ['Amy Able', 'Cat Cole', 'Ben Bold', 'Dan Dale'])

    def test_name_a_to_z_and_z_to_a(self):
        self.assertEqual(self.names(sort='name'), ['Amy Able', 'Ben Bold', 'Cat Cole', 'Dan Dale'])
        self.assertEqual(self.names(sort='name-desc'), ['Dan Dale', 'Cat Cole', 'Ben Bold', 'Amy Able'])

    def test_balance_largest_and_smallest_first(self):
        self.assertEqual(self.names(sort='balance'), ['Amy Able', 'Ben Bold', 'Cat Cole', 'Dan Dale'])
        self.assertEqual(self.names(sort='balance-asc'), ['Cat Cole', 'Dan Dale', 'Ben Bold', 'Amy Able'])

    def test_an_unknown_sort_gives_the_default(self):
        self.assertEqual(self.names(sort='nonsense'), self.names())

    def test_a_role_without_invoices_cannot_sort_by_balance(self):
        self.client.force_login(make_user_with_access('nomoney-sort', owners='view'))
        self.assertEqual(self.names(sort='balance'), self.names())

    def test_the_headers_link_to_the_next_order(self):
        response = self.client.get(reverse('owner_list'))
        columns = response.context['owner_sort_columns']
        # Horses is in use (most first): a click turns it to fewest first.
        self.assertTrue(columns['horses']['active'])
        self.assertEqual(columns['horses']['direction'], 'descending')
        self.assertEqual(columns['horses']['url'], '?sort=horses-asc')
        # Another column starts in its own first order.
        self.assertEqual(columns['name']['url'], '?sort=name')
        self.assertEqual(columns['balance']['url'], '?sort=balance')
        page = response.content.decode()
        self.assertIn('aria-sort="descending"', page)
        self.assertIn('title="Sort fewest horses first"', page)

    def test_a_second_click_turns_the_order_round_and_back(self):
        columns = self.client.get(reverse('owner_list'), {'sort': 'name'}).context['owner_sort_columns']
        self.assertEqual(columns['name']['url'], '?sort=name-desc')
        self.assertEqual(columns['name']['direction'], 'ascending')
        self.assertFalse(columns['horses']['active'])
        # The default needs no ?sort= in the address.
        self.assertEqual(columns['horses']['url'], reverse('owner_list'))
        columns = self.client.get(reverse('owner_list'), {'sort': 'name-desc'}).context['owner_sort_columns']
        self.assertEqual(columns['name']['url'], '?sort=name')

    def test_a_sort_keeps_the_filter_and_search_and_drops_the_page(self):
        response = self.client.get(reverse('owner_list'), {'search': 'a', 'show': 'owed', 'page': '1'})
        columns = response.context['owner_sort_columns']
        self.assertEqual(columns['name']['url'], '?search=a&balance=owed&sort=name')
        # And a filter chip keeps the sort.
        response = self.client.get(reverse('owner_list'), {'sort': 'name-desc'})
        chips = {link['label']: link['url'] for link in response.context['owner_filter_links']}
        self.assertEqual(chips['Owed to you'], '?balance=owed&sort=name-desc')

    def test_a_phone_has_the_sorts_over_the_cards(self):
        page = self.client.get(reverse('owner_list')).content.decode()
        self.assertIn('data-testid="owner-sort-phone"', page)
        self.assertIn('data-testid="owner-sort-horses-phone"', page)


class OwnerPickerTests(TestCase):
    """UI 2: the owner drop-downs search as you type, and offer "Add new
    owner" to a person who may add owners. The owner is added only when
    the form saves."""

    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.jo = Owner.objects.create(name='Jo Bloggs')
        cls.field = Location.objects.create(name='Top Field', site='Main')
        cls.barn = Location.objects.create(name='Barn', site='Main')
        cls.rate = RateType.objects.create(name='Full', daily_rate=Decimal('10'))

    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)

    def placed(self, name, owner=None):
        horse = Horse.objects.create(name=name)
        owner = owner or self.jo
        OwnershipShare.objects.create(horse=horse, owner=owner, share_percentage=Decimal('100'),
                                      is_primary_contact=True)
        Placement.objects.create(horse=horse, owner=owner, location=self.field, rate_type=self.rate,
                                 start_date=self.today - timedelta(days=30))
        return horse

    def rows_data(self, horse, *rows):
        """Post data for the ownership rows: (owner pk or new name, share, primary)."""
        existing = list(horse.ownership_shares.all())
        data = {'ownership_shares-TOTAL_FORMS': str(len(existing) + len(rows)),
                'ownership_shares-INITIAL_FORMS': str(len(existing)),
                'ownership_shares-MIN_NUM_FORMS': '0', 'ownership_shares-MAX_NUM_FORMS': '1000',
                'owners_from': self.today.isoformat()}
        for i, share in enumerate(existing):
            data.update({f'ownership_shares-{i}-id': share.pk, f'ownership_shares-{i}-horse': horse.pk,
                         f'ownership_shares-{i}-owner': share.owner_id,
                         f'ownership_shares-{i}-share_percentage': '50',
                         f'ownership_shares-{i}-is_primary_contact': 'on'})
        for j, (owner, pct, primary) in enumerate(rows, start=len(existing)):
            key = f'ownership_shares-{j}'
            if isinstance(owner, str):
                data[f'{key}-owner'] = '__new__'
                data[f'{key}-owner_new'] = owner
            else:
                data[f'{key}-owner'] = owner.pk
            data[f'{key}-share_percentage'] = pct
            data[f'{key}-horse'] = horse.pk
            if primary:
                data[f'{key}-is_primary_contact'] = 'on'
        return data

    # --- How it looks -------------------------------------------------

    def test_the_move_form_has_the_search_box_and_the_new_owner_row(self):
        horse = self.placed('Ace')
        sheet = self.client.get(reverse('horse_move', args=[horse.pk])).content.decode()
        self.assertIn('x-data="ownerPicker"', sheet)
        self.assertIn('data-allow-new="true"', sheet)
        self.assertIn('<option value="__new__">Add a new owner…</option>', sheet)
        self.assertIn('name="new_owner_new"', sheet)

    def test_a_person_who_cannot_add_owners_only_searches(self):
        user = make_user_with_access('mover', horses='full', locations='full', owners='view')
        self.client.force_login(user)
        horse = self.placed('Ace')
        sheet = self.client.get(reverse('horse_move', args=[horse.pk])).content.decode()
        self.assertIn('x-data="ownerPicker"', sheet)
        self.assertIn('data-allow-new="false"', sheet)
        self.assertNotIn('__new__', sheet)

    def test_a_past_stay_searches_but_does_not_add_owners(self):
        horse = self.placed('Ace')
        stay = horse.placements.get()
        stay.end_date = self.today - timedelta(days=1)
        stay.save()
        page = self.client.get(reverse('placement_update', args=[stay.pk])).content.decode()
        self.assertIn('x-data="ownerPicker"', page)
        self.assertNotIn('__new__', page)

    # --- Move ---------------------------------------------------------

    def move(self, horse, **data):
        return self.client.post(reverse('horse_move', args=[horse.pk]), {
            'new_location': self.barn.pk, 'move_date': self.today.isoformat(), 'notes': '', **data})

    def test_a_move_to_a_new_owner_adds_the_owner(self):
        horse = self.placed('Ace')
        self.move(horse, new_owner='__new__', new_owner_new='  Pat   Rider ')
        owner = Owner.objects.get(name='Pat Rider')
        self.assertEqual(horse.current_placement.owner, owner)

    def test_a_new_name_that_is_already_an_owner_uses_that_owner(self):
        horse = self.placed('Ace')
        self.move(horse, new_owner='__new__', new_owner_new='jo bloggs')
        self.assertEqual(Owner.objects.filter(name__iexact='jo bloggs').count(), 1)
        self.assertEqual(horse.current_placement.owner, self.jo)

    def test_a_form_with_an_error_adds_no_owner(self):
        horse = self.placed('Ace')
        response = self.move(horse, new_owner='__new__', new_owner_new='Pat Rider', move_date='')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Owner.objects.filter(name='Pat Rider').exists())
        # The typed name is still in the form.
        body = response.content.decode()
        self.assertIn('<option value="__new__" selected>', body)
        self.assertIn('value="Pat Rider"', body)

    def test_a_failed_save_adds_no_owner(self):
        horse = self.placed('Ace')
        # A move dated before the stay began is refused by the service.
        self.move(horse, new_owner='__new__', new_owner_new='Pat Rider',
                  move_date=(self.today - timedelta(days=60)).isoformat())
        self.assertFalse(Owner.objects.filter(name='Pat Rider').exists())

    def test_the_new_row_with_no_name_asks_for_one(self):
        horse = self.placed('Ace')
        response = self.move(horse, new_owner='__new__', new_owner_new='  ')
        self.assertContains(response, 'Type the new owner&#x27;s name.')
        # The search box, which a person types in, is marked as wrong.
        box = response.content.decode().split('data-testid="owner-picker-box"', 1)[0].rsplit('<input', 1)[1]
        self.assertIn('aria-invalid="true"', box)

    def test_a_person_who_cannot_add_owners_cannot_post_a_new_one(self):
        user = make_user_with_access('mover', horses='full', locations='full', owners='view')
        self.client.force_login(user)
        horse = self.placed('Ace')
        self.move(horse, new_owner='__new__', new_owner_new='Pat Rider')
        self.assertFalse(Owner.objects.filter(name='Pat Rider').exists())
        self.assertEqual(horse.current_placement.location, self.field)

    # --- Ownership rows -----------------------------------------------

    def test_an_ownership_row_can_add_a_new_owner(self):
        horse = self.placed('Ace')
        self.client.post(reverse('horse_ownership', args=[horse.pk]),
                         self.rows_data(horse, ('Pat Rider', '50', False)))
        self.assertEqual(
            sorted((s.owner.name, s.share_percentage) for s in horse.ownership_shares.all()),
            [('Jo Bloggs', Decimal('50.00')), ('Pat Rider', Decimal('50.00'))])

    def test_two_new_owners_in_one_save(self):
        horse = self.placed('Ace')
        data = self.rows_data(horse, ('Pat Rider', '25', False), ('Lee Groom', '25', False))
        self.client.post(reverse('horse_ownership', args=[horse.pk]), data)
        self.assertEqual(horse.ownership_shares.count(), 3)
        self.assertTrue(Owner.objects.filter(name='Lee Groom').exists())

    def test_the_same_new_owner_on_two_rows_is_refused(self):
        horse = self.placed('Ace')
        data = self.rows_data(horse, ('Pat Rider', '25', False), ('pat rider', '25', False))
        response = self.client.post(reverse('horse_ownership', args=[horse.pk]), data)
        self.assertContains(response, 'is on the list twice')
        self.assertFalse(Owner.objects.filter(name__iexact='pat rider').exists())

    def test_rows_that_do_not_add_up_add_no_owner(self):
        horse = self.placed('Ace')
        response = self.client.post(reverse('horse_ownership', args=[horse.pk]),
                                    self.rows_data(horse, ('Pat Rider', '10', False)))
        self.assertContains(response, 'Total ownership must be exactly 100%')
        self.assertFalse(Owner.objects.filter(name='Pat Rider').exists())

    # --- Arrivals -----------------------------------------------------

    def test_a_new_arrival_with_a_new_owner_and_a_new_co_owner(self):
        data = {'name': 'Avicii', 'owner': '__new__', 'owner_new': 'Pat Rider', 'owner_share': '60',
                'location': self.field.pk, 'rate_type': self.rate.pk, 'arrival_date': self.today.isoformat(),
                'co-TOTAL_FORMS': '1', 'co-INITIAL_FORMS': '0', 'co-MIN_NUM_FORMS': '0', 'co-MAX_NUM_FORMS': '10',
                'co-0-owner': '__new__', 'co-0-owner_new': 'Lee Groom', 'co-0-share_percentage': '40'}
        self.client.post(reverse('horse_new_arrival'), data)
        horse = Horse.objects.get(name='Avicii')
        self.assertEqual(
            sorted((s.owner.name, s.share_percentage, s.is_primary_contact) for s in horse.ownership_shares.all()),
            [('Lee Groom', Decimal('40.00'), False), ('Pat Rider', Decimal('60.00'), True)])
        self.assertEqual(horse.current_placement.owner.name, 'Pat Rider')

    def test_a_new_arrival_naming_the_same_new_owner_twice_is_refused(self):
        data = {'name': 'Avicii', 'owner': '__new__', 'owner_new': 'Pat Rider', 'owner_share': '60',
                'location': self.field.pk, 'rate_type': self.rate.pk, 'arrival_date': self.today.isoformat(),
                'co-TOTAL_FORMS': '1', 'co-INITIAL_FORMS': '0', 'co-MIN_NUM_FORMS': '0', 'co-MAX_NUM_FORMS': '10',
                'co-0-owner': '__new__', 'co-0-owner_new': 'PAT RIDER', 'co-0-share_percentage': '40'}
        response = self.client.post(reverse('horse_new_arrival'), data)
        self.assertContains(response, 'is on the list twice')
        self.assertFalse(Horse.objects.filter(name='Avicii').exists())
        self.assertFalse(Owner.objects.filter(name__iexact='pat rider').exists())

    def test_a_single_arrival_with_a_new_owner(self):
        horse = Horse.objects.create(name='Bolt')
        self.client.post(reverse('horse_arrive', args=[horse.pk]), {
            'owner': '__new__', 'owner_new': 'Pat Rider', 'location': self.field.pk, 'rate_type': self.rate.pk,
            'arrival_date': self.today.isoformat(), 'notes': ''})
        self.assertEqual(horse.current_placement.owner.name, 'Pat Rider')

    def test_horses_added_to_a_location_with_a_new_owner(self):
        horse = Horse.objects.create(name='Bolt')
        self.client.post(reverse('location_arrive', args=[self.barn.pk]), {
            'horses': [horse.pk], 'owner': '__new__', 'owner_new': 'Pat Rider', 'rate_type': self.rate.pk,
            'arrival_date': self.today.isoformat(), 'notes': ''})
        self.assertEqual(horse.current_placement.owner.name, 'Pat Rider')


POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class OwnersPopUpTests(TestCase):
    """UI 1: one Owners pop-up changes who owns a horse. The hero facts,
    the More menu and the horse edit page all open it."""

    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.jo = Owner.objects.create(name='Jo Bloggs')
        cls.sam = Owner.objects.create(name='Sam Hine')
        cls.field = Location.objects.create(name='Top Field', site='Main')
        cls.rate = RateType.objects.create(name='Full', daily_rate=Decimal('10'))
        cls.horse = Horse.objects.create(name='Ace')
        cls.share = OwnershipShare.objects.create(
            horse=cls.horse, owner=cls.jo, share_percentage=Decimal('100'), is_primary_contact=True)
        Placement.objects.create(horse=cls.horse, owner=cls.jo, location=cls.field, rate_type=cls.rate,
                                 start_date=cls.today - timedelta(days=30))

    def setUp(self):
        self.client.force_login(make_admin())
        self.url = reverse('horse_ownership', args=[self.horse.pk])

    def rows(self, sam_share='50'):
        return {
            'ownership_shares-TOTAL_FORMS': '2', 'ownership_shares-INITIAL_FORMS': '1',
            'ownership_shares-MIN_NUM_FORMS': '0', 'ownership_shares-MAX_NUM_FORMS': '1000',
            'ownership_shares-0-id': self.share.pk, 'ownership_shares-0-horse': self.horse.pk,
            'ownership_shares-0-owner': self.jo.pk, 'ownership_shares-0-share_percentage': '50',
            'ownership_shares-0-is_primary_contact': 'on',
            'ownership_shares-1-horse': self.horse.pk, 'ownership_shares-1-owner': self.sam.pk,
            'ownership_shares-1-share_percentage': sam_share,
            'owners_from': self.today.isoformat(),
        }

    def owners(self):
        return sorted((s.owner.name, s.share_percentage) for s in self.horse.ownership_shares.all())

    def test_the_pop_up_is_the_form_alone_and_posts_back_into_the_sheet(self):
        body = self.client.get(self.url, **POPUP).content.decode()
        self.assertNotIn('<html', body)
        self.assertIn(f'hx-post="{self.url}"', body)
        self.assertIn('class="popup-footer"', body)
        self.assertIn('name="owners_from"', body)
        self.assertIn('x-data="ownerPicker"', body)

    def test_a_save_in_the_pop_up_closes_it_and_refreshes_the_page(self):
        response = self.client.post(self.url, self.rows(), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertIn('popup:saved', response['HX-Trigger'])
        self.assertEqual(self.owners(), [('Jo Bloggs', Decimal('50.00')), ('Sam Hine', Decimal('50.00'))])

    def test_an_error_stays_in_the_pop_up(self):
        response = self.client.post(self.url, self.rows(sam_share='10'), **POPUP)
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertNotIn('<html', body)
        self.assertIn('Total ownership must be exactly 100%', body)
        self.assertEqual(self.owners(), [('Jo Bloggs', Decimal('100.00'))])

    def test_from_the_edit_page_the_answer_stays_in_the_sheet_and_updates_the_page(self):
        response = self.client.post(self.url + '?from=edit', self.rows(), **POPUP)
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn('data-testid="ownership-saved"', body)
        self.assertIn('Owners of Ace saved.', body)
        self.assertIn('id="horse-form-owners"', body)
        self.assertIn('hx-swap-oob="true"', body)
        self.assertIn('Sam Hine', body)

    def test_the_full_page_still_works(self):
        page = self.client.get(self.url)
        self.assertContains(page, '<h1 class="page-title">Owners of Ace</h1>', html=False)
        response = self.client.post(self.url, self.rows())
        self.assertRedirects(response, reverse('horse_detail', args=[self.horse.pk]), fetch_redirect_response=False)

    def test_every_way_in_opens_the_pop_up(self):
        page = self.client.get(reverse('horse_detail', args=[self.horse.pk])).content.decode()
        menu = page.split('data-testid="menu-change-owners"', 1)[0].rsplit('<a', 1)[1]
        self.assertIn(f'hx-get="{self.url}"', menu)
        self.assertIn('data-popup-title="Owners of Ace"', menu)
        edit = self.client.get(reverse('horse_update', args=[self.horse.pk])).content.decode()
        block = edit.split('data-testid="horse-form-owners"', 1)[1]
        self.assertIn('Jo Bloggs', block)
        self.assertIn(f'hx-get="{self.url}?from=edit"', block)
        self.assertNotIn('ownership_shares-TOTAL_FORMS', edit)

    def test_a_horse_with_two_owners_has_change_owners_in_the_facts(self):
        OwnershipShare.objects.filter(pk=self.share.pk).update(share_percentage=Decimal('50'))
        OwnershipShare.objects.create(horse=self.horse, owner=self.sam, share_percentage=Decimal('50'))
        page = self.client.get(reverse('horse_detail', args=[self.horse.pk])).content.decode()
        link = page.split('data-testid="facts-set-owners"', 1)[0].rsplit('<a', 1)[1]
        self.assertIn(f'hx-get="{self.url}"', link)
        self.assertIn('Change owners', page.split('data-testid="facts-set-owners"', 1)[1][:40])

    def test_a_person_who_cannot_change_horses_cannot_open_it(self):
        self.client.force_login(make_user_with_access('viewer2', horses='view', owners='view'))
        self.assertEqual(self.client.get(self.url, **POPUP).status_code, 403)
