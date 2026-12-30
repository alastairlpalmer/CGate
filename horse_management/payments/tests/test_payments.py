"""Online payments (docs/payments/PAYMENT_PORTAL_PLAN.md): the split, the
payer page, Pay, the webhook, the yard's pages, and one yard kept from
another. All with the fake provider: no network."""

import json
from datetime import date
from decimal import Decimal

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import BusinessSettings, Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin, make_viewer
from invoicing.models import Invoice, Payment
from invoicing.services import InvoiceService
from notifications.models import Notification
from organisations.context import organisation_context
from organisations.models import Organisation
from payments import services, split
from payments.models import CheckoutAttempt, PaymentAccount, PaymentLink, WebhookEvent
from payments.providers.fake import FakeProvider, sign

PERIOD = (date(2026, 6, 1), date(2026, 6, 30))

ON = dict(
    PAYMENTS_ENABLED=True, PAYMENTS_PROVIDER='fake', STRIPE_WEBHOOK_SECRET='whsec_test',
    PAYMENTS_PLATFORM_FEE_PERCENT='0.5', PAYMENTS_PLATFORM_FEE_CAP_PENCE=0, SITE_URL='https://app.example.com',
)


def shared_horse(names=('Alice', 'Bob'), shares=('60.00', '40.00'), daily='7.00', horse_name='Trio'):
    """A horse with co-owners and a June stay: 30 days at ``daily``."""
    owners = [Owner.objects.create(name=name, email=f'{name.lower()}@example.com') for name in names]
    horse = Horse.objects.create(name=horse_name)
    for owner, share in zip(owners, shares):
        OwnershipShare.objects.create(horse=horse, owner=owner, share_percentage=Decimal(share))
    location = Location.objects.create(site='Hill Farm', name=f'Paddock {horse_name}')
    rate = RateType.objects.create(name=f'Full {horse_name}', daily_rate=Decimal(daily))
    Placement.objects.create(horse=horse, owner=owners[0], location=location, rate_type=rate,
                             start_date=date(2026, 5, 1))
    return horse, owners


def sent_invoice(owner):
    invoice = InvoiceService.create_invoice(owner, *PERIOD)
    invoice.mark_as_sent()
    invoice.refresh_from_db()
    return invoice


def active_account(account_id='acct_fake_yard1'):
    FakeProvider.accounts[account_id] = {'active': True}
    account = PaymentAccount.current()
    account.provider = 'fake'
    account.account_id = account_id
    account.state = PaymentAccount.State.ACTIVE
    account.save()
    return account


class Base(TestCase):
    def setUp(self):
        FakeProvider.reset()
        self.override = override_settings(**ON)
        self.override.enable()
        self.addCleanup(self.override.disable)

    def webhook(self, event):
        body = json.dumps(event).encode()
        return self.client.post(
            reverse('payments:webhook_stripe'), data=body, content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sign(body),
        )

    def checkout_event(self, attempt, kind='checkout.session.completed', status='paid',
                       event_id=None, amount=None, account=None, pi='pi_1'):
        return {
            'id': event_id or f'evt_{kind}_{attempt.pk}_{status}',
            'type': kind,
            'account': account or attempt.account_id,
            'data': {'object': {
                'id': attempt.session_id, 'object': 'checkout.session',
                'payment_status': status, 'payment_intent': pi,
                'amount_total': attempt.amount_pence if amount is None else amount,
                'currency': 'gbp', 'metadata': {'attempt': str(attempt.pk)},
            }},
        }

    def start(self, link):
        response = self.client.post(reverse('payments:pay_start', args=[link.key]))
        self.assertEqual(response.status_code, 303)
        return CheckoutAttempt.objects.filter(invoice=link.invoice).first()


# ── The split ───────────────────────────────────────────────────────────────

class SplitTests(Base):
    def test_full_cost_share_and_co_owners(self):
        horse, (alice, bob) = shared_horse()
        a = sent_invoice(alice)
        b = sent_invoice(bob)
        groups = split.invoice_split(a)
        self.assertEqual(len(groups), 1)
        group = groups[0]
        self.assertEqual(group.share, Decimal('60.00'))
        # 30 days at £7 = £210; Alice pays 60% = £126.
        line = group.lines[0]
        self.assertEqual(line.full_cost, Decimal('210.00'))
        self.assertEqual(line.amount, Decimal('126.00'))
        self.assertEqual([(c.name, c.share, c.state) for c in group.co_owners],
                         [('Bob', Decimal('40.00'), 'owes')])
        Payment.objects.create(invoice=b, date=date(2026, 7, 2), amount=b.total)
        b.refresh_payment_status()
        self.assertEqual(split.invoice_split(a)[0].co_owners[0].state, 'paid')

    def test_payments_are_not_counted_once_for_each_line(self):
        horse, (alice, bob) = shared_horse()
        a = sent_invoice(alice)
        b = sent_invoice(bob)
        # A second shared line on Bob's invoice.
        b.line_items.create(horse=horse, description='Farrier', unit_price=Decimal('20.00'),
                            share_percentage=Decimal('40.00'), line_type='farrier')
        b.recalculate_totals()
        Payment.objects.create(invoice=b, date=date(2026, 7, 2), amount=Decimal('10.00'))
        co = split.invoice_split(a)[0].co_owners[0]
        self.assertEqual(co.state, 'part_paid')
        self.assertEqual(co.balance, b.total - Decimal('10.00'))

    def test_owner_not_billed_yet_is_listed(self):
        horse, (alice, bob) = shared_horse()
        a = sent_invoice(alice)
        co = split.invoice_split(a)[0].co_owners
        self.assertEqual([(c.name, c.state) for c in co], [('Bob', 'not_billed')])

    def test_one_owner_horse_is_not_shared(self):
        horse, (solo,) = shared_horse(names=('Solo',), shares=('100.00',))
        group = split.invoice_split(sent_invoice(solo))[0]
        self.assertFalse(group.is_shared)
        self.assertEqual(group.co_owners, [])


class FeeTests(Base):
    def test_percent_rounded_down(self):
        self.assertEqual(services.platform_fee_pence(12600), 63)
        self.assertEqual(services.platform_fee_pence(199), 0)

    @override_settings(PAYMENTS_PLATFORM_FEE_CAP_PENCE=100)
    def test_cap(self):
        self.assertEqual(services.platform_fee_pence(100000), 100)

    @override_settings(PAYMENTS_PLATFORM_FEE_PERCENT='0')
    def test_no_fee(self):
        self.assertEqual(services.platform_fee_pence(100000), 0)
        self.assertEqual(services.fee_description(), 'No platform fee.')


# ── The payer page ──────────────────────────────────────────────────────────

class PayerPageTests(Base):
    def setUp(self):
        super().setUp()
        active_account()
        self.horse, (self.alice, self.bob) = shared_horse()
        self.invoice = sent_invoice(self.alice)
        sent_invoice(self.bob)
        self.link = services.link_for(self.invoice)

    def test_shows_items_share_split_and_amount(self):
        response = self.client.get(self.link.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '£126.00')
        self.assertContains(response, '£210.00')  # full cost
        self.assertContains(response, 'Your share: 60%')
        self.assertContains(response, 'Pay £126.00')
        # The other owner's share, but not their name, by default.
        self.assertContains(response, 'Co-owner 1')
        self.assertNotContains(response, 'Bob')
        self.assertEqual(response['Cache-Control'], 'private, no-store')
        self.assertEqual(response['Referrer-Policy'], 'same-origin')
        self.link.refresh_from_db()
        self.assertIsNotNone(self.link.first_opened_at)

    def test_names_when_the_yard_says_so(self):
        account = PaymentAccount.current()
        account.show_co_owner_names = True
        account.save()
        response = self.client.get(self.link.get_absolute_url())
        self.assertContains(response, 'Bob')
        self.assertNotContains(response, 'Co-owner 1')

    def test_never_shows_whether_others_paid(self):
        response = self.client.get(self.link.get_absolute_url())
        self.assertNotContains(response, 'Not paid yet')
        self.assertNotContains(response, 'to pay')

    def test_off_is_404(self):
        with override_settings(PAYMENTS_ENABLED=False):
            response = self.client.get(self.link.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_unknown_stopped_expired_and_cancelled_links_are_gone(self):
        self.assertEqual(self.client.get(reverse('payments:pay', args=['nope'])).status_code, 404)
        services.stop_link(self.link)
        self.assertEqual(self.client.get(self.link.get_absolute_url()).status_code, 404)
        link = services.link_for(self.invoice)
        PaymentLink.objects.filter(pk=link.pk).update(expires_at=timezone.now())
        self.assertEqual(self.client.get(link.get_absolute_url()).status_code, 404)
        link = services.link_for(self.invoice)
        Invoice.objects.filter(pk=self.invoice.pk).update(status=Invoice.Status.CANCELLED)
        self.assertEqual(self.client.get(link.get_absolute_url()).status_code, 404)

    def test_suspended_yard_link_is_gone(self):
        Organisation.objects.filter(pk=self.invoice.organisation_id).update(status='suspended')
        self.assertEqual(self.client.get(self.link.get_absolute_url()).status_code, 404)

    def test_no_button_while_the_yard_cannot_take_payments(self):
        PaymentAccount.objects.update(state=PaymentAccount.State.ONBOARDING)
        response = self.client.get(self.link.get_absolute_url())
        self.assertContains(response, 'not open for this yard')
        self.assertNotContains(response, 'data-testid="pay-button"')

    def test_paid_invoice_says_so(self):
        self.invoice.mark_as_paid()
        response = self.client.get(self.link.get_absolute_url())
        self.assertContains(response, 'This invoice is paid')


# ── Pay ─────────────────────────────────────────────────────────────────────

class PayTests(Base):
    def setUp(self):
        super().setUp()
        self.account = active_account()
        horse, (self.alice, _bob) = shared_horse()
        self.invoice = sent_invoice(self.alice)
        self.link = services.link_for(self.invoice)

    def test_pay_opens_the_hosted_page_for_the_balance(self):
        response = self.client.post(reverse('payments:pay_start', args=[self.link.key]))
        self.assertEqual(response.status_code, 303)
        attempt = CheckoutAttempt.objects.get()
        self.assertEqual(attempt.amount_pence, 12600)
        self.assertEqual(attempt.platform_fee_pence, 63)
        self.assertEqual(attempt.account_id, self.account.account_id)
        self.assertTrue(attempt.session_id.startswith('cs_fake_'))
        self.assertEqual(response['Location'], attempt.session_url)
        request = FakeProvider.checkouts[0]['request']
        self.assertEqual(request.metadata['invoice'], str(self.invoice.pk))
        self.assertEqual(request.payer_email, 'alice@example.com')

    def test_balance_now_not_at_email_time(self):
        Payment.objects.create(invoice=self.invoice, date=date(2026, 7, 1), amount=Decimal('26.00'))
        self.start(self.link)
        self.assertEqual(CheckoutAttempt.objects.get().amount_pence, 10000)

    def test_second_press_gives_the_same_page(self):
        self.start(self.link)
        self.start(self.link)
        self.assertEqual(CheckoutAttempt.objects.count(), 1)
        self.assertEqual(len(FakeProvider.checkouts), 1)

    def test_new_amount_closes_the_old_page(self):
        first = self.start(self.link)
        Payment.objects.create(invoice=self.invoice, date=date(2026, 7, 1), amount=Decimal('6.00'))
        self.start(self.link)
        first.refresh_from_db()
        self.assertEqual(first.state, CheckoutAttempt.State.EXPIRED)
        self.assertEqual(FakeProvider.expired, [first.session_id])

    def test_provider_error_goes_back_to_the_page(self):
        FakeProvider.fail_next = True
        response = self.client.post(reverse('payments:pay_start', args=[self.link.key]))
        self.assertRedirects(response, self.link.get_absolute_url() + '?error=provider',
                             fetch_redirect_response=False)
        self.assertEqual(CheckoutAttempt.objects.get().state, CheckoutAttempt.State.FAILED)

    def test_paid_invoice_cannot_be_paid_again(self):
        self.invoice.mark_as_paid()
        response = self.client.post(reverse('payments:pay_start', args=[self.link.key]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(CheckoutAttempt.objects.exists())

    def test_done_page_records_nothing(self):
        attempt = self.start(self.link)
        response = self.client.get(reverse('payments:pay_done', args=[self.link.key]),
                                   {'session_id': attempt.session_id})
        self.assertContains(response, 'We are checking your payment')
        self.assertFalse(Payment.objects.filter(method=Payment.Method.ONLINE).exists())


# ── The webhook ─────────────────────────────────────────────────────────────

class WebhookTests(Base):
    def setUp(self):
        super().setUp()
        self.account = active_account()
        horse, (self.alice, _bob) = shared_horse()
        self.invoice = sent_invoice(self.alice)
        self.link = services.link_for(self.invoice)
        self.attempt = self.start(self.link)

    def test_bad_signature_is_refused(self):
        body = json.dumps(self.checkout_event(self.attempt)).encode()
        response = self.client.post(reverse('payments:webhook_stripe'), data=body,
                                    content_type='application/json', HTTP_STRIPE_SIGNATURE='bad')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(WebhookEvent.objects.exists())

    def test_paid_records_one_online_payment(self):
        self.assertEqual(self.webhook(self.checkout_event(self.attempt)).status_code, 200)
        payment = Payment.objects.get(method=Payment.Method.ONLINE)
        self.assertEqual(payment.amount, Decimal('126.00'))
        self.assertEqual(payment.provider_payment_id, 'pi_1')
        self.assertEqual(payment.platform_fee, Decimal('0.63'))
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.Status.PAID)
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.state, CheckoutAttempt.State.PAID)
        event = WebhookEvent.objects.get()
        self.assertIsNotNone(event.processed_at)
        self.assertEqual(event.organisation_id, self.invoice.organisation_id)

    def test_replay_and_a_second_event_of_the_same_payment(self):
        self.webhook(self.checkout_event(self.attempt))
        self.webhook(self.checkout_event(self.attempt))
        self.webhook(self.checkout_event(self.attempt, kind='checkout.session.async_payment_succeeded'))
        self.assertEqual(Payment.objects.filter(method=Payment.Method.ONLINE).count(), 1)

    def test_bank_payment_is_processing_then_paid(self):
        self.webhook(self.checkout_event(self.attempt, status='unpaid'))
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.state, CheckoutAttempt.State.PROCESSING)
        self.assertFalse(Payment.objects.filter(method=Payment.Method.ONLINE).exists())
        page = self.client.get(self.link.get_absolute_url())
        self.assertContains(page, 'is on its way')
        # A second press while it is on its way does not open a second page.
        response = self.client.post(reverse('payments:pay_start', args=[self.link.key]))
        self.assertEqual(response.status_code, 302)
        self.webhook(self.checkout_event(self.attempt, kind='checkout.session.async_payment_succeeded'))
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.Status.PAID)

    def test_bank_payment_failed(self):
        self.webhook(self.checkout_event(self.attempt, status='unpaid'))
        self.webhook(self.checkout_event(self.attempt, kind='checkout.session.async_payment_failed'))
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.state, CheckoutAttempt.State.FAILED)
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.Status.SENT)

    def test_the_amount_is_what_stripe_took(self):
        self.webhook(self.checkout_event(self.attempt, amount=5000))
        self.assertEqual(Payment.objects.get(method=Payment.Method.ONLINE).amount, Decimal('50.00'))
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.balance_due, Decimal('76.00'))

    def test_unknown_account_does_nothing(self):
        response = self.webhook(self.checkout_event(self.attempt, account='acct_someone_else'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Payment.objects.filter(method=Payment.Method.ONLINE).exists())
        self.assertEqual(WebhookEvent.objects.get().error, 'No yard has this account.')

    def test_paid_after_cancel_is_kept_with_a_note(self):
        Invoice.objects.filter(pk=self.invoice.pk).update(status=Invoice.Status.CANCELLED)
        self.webhook(self.checkout_event(self.attempt))
        payment = Payment.objects.get(method=Payment.Method.ONLINE)
        self.assertIn('cancelled', payment.notes)

    def test_paid_more_than_was_owed_tells_the_yard(self):
        # The owner opens the page for £126.00, the yard records £100.00 in
        # cash, then the owner pays the £126.00.
        make_admin(username='office')
        Payment.objects.create(invoice=self.invoice, date=date(2026, 7, 2), amount=Decimal('100.00'))
        with self.captureOnCommitCallbacks(execute=True):
            self.webhook(self.checkout_event(self.attempt))
        payment = Payment.objects.get(method=Payment.Method.ONLINE)
        self.assertEqual(payment.amount, Decimal('126.00'))
        self.assertIn('£100.00 more than was owed', payment.notes)
        told = Notification.objects.get(kind='payment_problem')
        self.assertIn('£100.00 more than was owed', told.body)

    def test_the_exact_amount_has_no_note(self):
        make_admin(username='office')
        with self.captureOnCommitCallbacks(execute=True):
            self.webhook(self.checkout_event(self.attempt))
        self.assertEqual(Payment.objects.get(method=Payment.Method.ONLINE).notes, '')
        self.assertFalse(Notification.objects.filter(kind='payment_problem').exists())

    def test_lost_session_id_is_found_from_the_metadata(self):
        CheckoutAttempt.objects.filter(pk=self.attempt.pk).update(session_id='')
        event = self.checkout_event(self.attempt)
        event['data']['object']['id'] = 'cs_fake_recovered'
        self.webhook(event)
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.session_id, 'cs_fake_recovered')
        self.assertEqual(self.attempt.state, CheckoutAttempt.State.PAID)

    def test_account_updated_refreshes_the_state(self):
        FakeProvider.accounts[self.account.account_id]['active'] = False
        self.webhook({'id': 'evt_acct', 'type': 'account.updated', 'account': self.account.account_id,
                      'data': {'object': {'id': self.account.account_id}}})
        self.account.refresh_from_db()
        self.assertEqual(self.account.state, PaymentAccount.State.RESTRICTED)

    def test_off_is_404(self):
        with override_settings(PAYMENTS_ENABLED=False):
            response = self.webhook(self.checkout_event(self.attempt))
        self.assertEqual(response.status_code, 404)


# ── One yard kept from another ──────────────────────────────────────────────

class TwoYardTests(Base):
    def test_link_and_webhook_work_in_their_own_yard(self):
        active_account('acct_fake_yard1')
        horse, (alice, _bob) = shared_horse()
        invoice_1 = sent_invoice(alice)
        yard_2 = Organisation.objects.create(name='Vale Yard', slug='vale', status='active')
        with organisation_context(yard_2):
            BusinessSettings.get_settings()
            active_account('acct_fake_yard2')
            _horse, (carol,) = shared_horse(names=('Carol',), shares=('100.00',), horse_name='Vale')
            invoice_2 = sent_invoice(carol)
            link_2 = services.link_for(invoice_2)
        page = self.client.get(link_2.get_absolute_url())
        self.assertContains(page, invoice_2.invoice_number)
        self.assertNotContains(page, 'Alice')
        attempt = self.start(link_2)
        self.assertEqual(attempt.account_id, 'acct_fake_yard2')
        # An event that names yard 1's account cannot pay yard 2's checkout.
        self.webhook(self.checkout_event(attempt, account='acct_fake_yard1', event_id='evt_wrong'))
        with organisation_context(yard_2):
            self.assertFalse(Payment.objects.filter(method=Payment.Method.ONLINE).exists())
        self.webhook(self.checkout_event(attempt))
        with organisation_context(yard_2):
            invoice_2.refresh_from_db()
            self.assertEqual(invoice_2.status, Invoice.Status.PAID)
        invoice_1.refresh_from_db()
        self.assertEqual(invoice_1.status, Invoice.Status.SENT)


# ── The yard's pages ────────────────────────────────────────────────────────

class YardPagesTests(Base):
    def setUp(self):
        super().setUp()
        self.admin = make_admin()
        self.client.force_login(self.admin)

    def test_connect_onboarding_and_return(self):
        response = self.client.get(reverse('payments:settings'))
        self.assertContains(response, 'Connect Stripe')
        self.assertContains(response, '0.5% of each payment')
        response = self.client.post(reverse('payments:connect'))
        self.assertRedirects(response, 'http://testserver' + reverse('payments:onboarding_return'),
                             fetch_redirect_response=False)
        account = PaymentAccount.current()
        self.assertTrue(account.account_id.startswith('acct_fake_'))
        self.assertEqual(account.connected_by, self.admin)
        response = self.client.get(reverse('payments:onboarding_return'), follow=True)
        self.assertContains(response, 'Stripe is connected')
        account.refresh_from_db()
        self.assertTrue(account.can_take_payments)

    def test_connect_twice_keeps_one_account(self):
        self.client.post(reverse('payments:connect'))
        first = PaymentAccount.current().account_id
        self.client.post(reverse('payments:connect'))
        self.assertEqual(PaymentAccount.current().account_id, first)
        self.assertEqual(len(FakeProvider.accounts), 1)

    def test_invoice_panel_shows_link_and_who_has_paid(self):
        active_account()
        horse, (alice, bob) = shared_horse()
        a = sent_invoice(alice)
        b = sent_invoice(bob)
        b.mark_as_paid()
        response = self.client.post(reverse('payments:invoice_link', args=[a.pk]), follow=True)
        self.assertContains(response, 'data-testid="payment-link-url"')
        link = PaymentLink.objects.get(invoice=a)
        self.assertContains(response, f'https://app.example.com/pay/{link.key}/')
        self.assertContains(response, 'Who pays for Trio')
        self.assertContains(response, 'Bob · 40%')
        self.assertContains(response, 'badge-success">Paid')
        # Making it again gives the same link.
        self.client.post(reverse('payments:invoice_link', args=[a.pk]))
        self.assertEqual(PaymentLink.objects.filter(invoice=a).count(), 1)
        self.client.post(reverse('payments:invoice_link_stop', args=[a.pk]))
        self.assertFalse(PaymentLink.objects.open().filter(invoice=a).exists())

    def test_no_link_for_a_draft(self):
        active_account()
        horse, (alice, _bob) = shared_horse()
        draft = InvoiceService.create_invoice(alice, *PERIOD)
        self.client.post(reverse('payments:invoice_link', args=[draft.pk]))
        self.assertFalse(PaymentLink.objects.exists())

    def test_viewer_cannot_make_a_link_or_connect(self):
        active_account()
        horse, (alice, _bob) = shared_horse()
        a = sent_invoice(alice)
        self.client.force_login(make_viewer())
        self.client.post(reverse('payments:invoice_link', args=[a.pk]))
        self.assertFalse(PaymentLink.objects.exists())
        self.client.post(reverse('payments:connect'))
        self.assertEqual(PaymentAccount.objects.exclude(account_id='acct_fake_yard1').filter(
            account_id__startswith='acct_fake_').count(), 0)

    def test_panel_is_not_on_the_page_while_off(self):
        horse, (alice, _bob) = shared_horse()
        a = sent_invoice(alice)
        with override_settings(PAYMENTS_ENABLED=False):
            response = self.client.get(reverse('invoice_detail', args=[a.pk]))
        self.assertNotContains(response, 'data-testid="payment-panel"')

    def test_staff_cannot_record_an_online_payment_by_hand(self):
        from invoicing.forms import PaymentForm

        horse, (alice, _bob) = shared_horse()
        form = PaymentForm(invoice=sent_invoice(alice))
        self.assertNotIn('online', [value for value, _label in form.fields['method'].choices])


class EmailTests(Base):
    def test_invoice_email_has_the_pay_link(self):
        from notifications.emails import send_invoice_email

        active_account()
        horse, (alice, _bob) = shared_horse()
        invoice = InvoiceService.create_invoice(alice, *PERIOD)
        self.assertTrue(send_invoice_email(invoice))
        link = PaymentLink.objects.get(invoice=invoice)
        html = mail.outbox[0].alternatives[0][0] if mail.outbox[0].alternatives else mail.outbox[0].body
        self.assertIn(f'https://app.example.com/pay/{link.key}/', html)
        self.assertIn('View and pay £126.00', html)

    def test_no_pay_link_before_stripe_is_connected(self):
        from notifications.emails import send_invoice_email

        horse, (alice, _bob) = shared_horse()
        invoice = InvoiceService.create_invoice(alice, *PERIOD)
        self.assertTrue(send_invoice_email(invoice))
        self.assertFalse(PaymentLink.objects.exists())
