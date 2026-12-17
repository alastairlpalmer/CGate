# Payment portal plan

Date: 17 December 2026. Status: **phase 1 built** (this branch). Builds on
[`payments-plan.md`](payments-plan.md), which chose the provider and the
fees. This page is the design of the code.

## 1. The goal

A yard sends a link. The person who opens it sees:

- the items on their invoice, grouped by horse;
- the full cost of each item and their share of it (for example
  "£400.00 · your 25% · £100.00");
- how the horse's costs are split between its owners;
- what they have paid, and what they owe now;
- one button: **Pay £100.00**.

They pay on Stripe's page. The yard sees the payment on the invoice
with no work. The yard also sees, for each horse with more than one
owner, which owners have paid their part.

### Who needs what

| Person | Needs | How the design gives it |
|---|---|---|
| The yard (the business that bills) | Get paid on time, with no chasing and no matching by hand | One link for each invoice. The webhook records the payment on the invoice. "Who has paid" for each shared horse. The money goes to the yard's own Stripe account. |
| The syndicate member or part owner | See what they pay for, and that their share is correct, then pay in one step | The payer page shows the full cost, the share and the amount, then Stripe Checkout. No sign-in. Works on a phone. |
| The platform | One integration for every yard, fees on each payment, no money held | Stripe Connect, one connected account for each yard, direct charges, an application fee. |

## 2. Decisions

| Question | Decision | Why |
|---|---|---|
| Provider | **Stripe** | Cards, Apple Pay, Google Pay, Bacs Direct Debit and Pay by Bank in one hosted page. Connect gives one account for each yard and a fee for the platform. GoCardless is better for Direct Debit only, but cannot take a card. See `payments-plan.md`, section 1. |
| Connect model | **SaaS: direct charges** on the yard's account, created with the **Accounts v2 API**, `dashboard: full`, `fees_collector: stripe`, `losses_collector: stripe` | Stripe's own guidance for a SaaS platform whose businesses own their customers. The yard is the merchant of record. Stripe owns negative balances and disputes go to the yard. The platform never holds money, so it stays outside FCA payment-institution rules. |
| Platform income | `application_fee_amount` on each payment: a percent, with an optional cap (settings) | The standard fee for direct charges. The rate shows in the yard's settings before it connects. |
| Payment methods | Not set in code. The yard turns methods on in its Stripe Dashboard | Stripe shows the best methods for each payer. A new method needs no release. |
| What one link pays | **One invoice**, its whole balance now | Each co-owner already gets their own invoice with their share (`InvoiceService`). So "the split" is already correct in the ledger, and a link never has to divide money. |
| Amount | Worked out again each time the button is pressed, from the invoice's balance | A credit note or a cash payment after the email changes the amount. A stored amount would be wrong. |
| Source of truth | **The webhook**, never the return page | A Bacs or Pay by Bank payment completes days later. A person can close the tab. |
| Co-owner names on the payer page | **Off by default.** A yard setting shows them | Members of a syndicate often know each other, but some part owners do not want their names or debts shown. The yard decides. |

## 3. The parts

A new app, `payments`, inside the module lines of
[`MODULES_PLAN.md`](../MODULES_PLAN.md). It reads `invoicing`. `invoicing`
does not import it, except for one template tag and one optional link in
the invoice email.

```
payments/
  models.py        PaymentAccount, PaymentLink, CheckoutAttempt, WebhookEvent
  providers/
    base.py        the interface every provider gives (Provider, value types)
    stripe.py      Stripe Connect: Accounts v2, Account Links, Checkout, webhooks
    fake.py        a provider with no network, for tests and for a demo yard
  split.py         the split of an invoice: items, full cost, shares, co-owners
  services.py      start a payment, record a payment (idempotent), links
  webhooks.py      check, store and apply provider events
  views.py         the yard's pages and the payer's pages
  urls.py          /payments/... for the yard, /pay/<key>/ for the payer
```

### Models

| Model | Group | What it holds |
|---|---|---|
| `PaymentAccount` | Yard settings (one for each yard) | The provider, the yard's connected account id, its state (not started, onboarding, active, restricted), whether it can take payments, the last check, and the yard's choice to show co-owner names. |
| `PaymentLink` | Yard data | One for each invoice: a random key (32 bytes), when it stops, when the yard stopped it, when it was last opened. One open link for each invoice (a database rule). |
| `CheckoutAttempt` | Yard data | Each press of **Pay**: the provider's session id, the amount and fee in pence, the state (open, paid, processing, failed, expired), and the `Payment` it made. |
| `WebhookEvent` | Platform, with a yard key that can be empty | Each event, once (unique event id): type, account, when received, when applied, and the error if it failed. Replays do nothing. |
| `Payment` (changed) | Yard data | A new method, **Paid online**, and three fields: `provider_payment_id` (unique in the yard), `provider_fee` and `platform_fee`. |

### The provider interface

`payments.providers.base.Provider` has six methods. The rest of the code
knows only these, so a second provider (GoCardless for Direct Debit, or
another country) is one new file.

| Method | Does |
|---|---|
| `create_account(yard, email)` | Makes the yard's connected account. Returns its id. |
| `onboarding_url(account_id, return_url, refresh_url)` | A one-time link to the provider's onboarding. |
| `account_status(account_id)` | Can it take payments now? What is missing? |
| `create_checkout(account_id, request)` | A hosted payment page for one amount. Returns its id and address. |
| `expire_checkout(account_id, session_id)` | Closes an older page, so one invoice is not paid twice. |
| `parse_event(body, headers)` | Checks the signature and gives a plain event. Refuses a bad one. |

## 4. How a payment moves

1. The yard connects Stripe in **Settings → Online payments**. The app
   makes an Accounts v2 account and sends the yard to Stripe's onboarding.
   Stripe checks the business (KYC). The page shows the state.
2. The yard sends an invoice. The email has a **View and pay** link. The
   invoice page has **Copy payment link** for WhatsApp or text.
3. The payer opens `/pay/<key>/`. The page finds the link in any yard,
   then works in that yard only (as the owner updates link does).
4. The payer presses **Pay**. The server reads the balance again, closes
   any older open Stripe page for this invoice, and makes a Checkout
   Session on the yard's account with:
   - the amount in pence, in GBP;
   - `application_fee_amount`;
   - `metadata`: the yard, the invoice and the attempt;
   - an idempotency key from the attempt, so a double press makes one
     session;
   - a statement description with the invoice number (fewer disputes).
5. Stripe sends `checkout.session.completed`. When `payment_status` is
   `paid` (card, Pay by Bank most times), the app records a `Payment` with
   method **Paid online**. When it is `unpaid` (Bacs), the attempt is
   **processing** and the page says so. `checkout.session.async_payment_succeeded`
   then records the payment. `..._failed` marks it failed and the payer
   can try again.
6. The invoice's status moves to **Paid** by the code that is there now
   (`refresh_payment_status`), so the notifications, the Xero push and
   the reminders work with no change.

### Safety rules

- Each Stripe event is applied once (`WebhookEvent.event_id` is unique).
- Each payment is recorded once (`provider_payment_id` is unique in the
  yard), also if two events for one payment come at the same time.
- The event names the connected account. The app finds the yard from the
  account, never from the metadata alone, and checks that the two agree.
- The amount recorded is what Stripe says it took, not what the page asked.
- A payment for an invoice that was cancelled, or paid in full another way
  in the meantime, is still recorded, and the yard gets a warning to
  refund or keep it as credit. Money is never lost from the record.
- The key is only in the address. The pages send `no-referrer`,
  `no-store` and `noindex`. A stopped link, a cancelled invoice and a
  suspended yard give the same "This link does not work" page.
- No card data touches the app (PCI SAQ A).

## 5. The split

`payments.split.invoice_split(invoice)` gives, for each horse on the
invoice:

- each line: what it is, the full cost, the share, and this payer's part;
- the owners of that horse for the same period: each co-owner's share,
  their invoice, and whether it is paid.

How the full cost is found: the line's extra charge amount when it has
one, else `line_total × 100 ÷ share`. The co-owners are the other live
invoices for the same period with lines for the same horse.

The yard's invoice page shows the full split with names and states. The
payer page shows the payer's own lines and shares, and the co-owners'
shares by name only when the yard turns that on.

## 6. Phases

| Phase | Scope | State |
|---|---|---|
| 1. Pay a link | Connect onboarding, payment link for each invoice, payer page with the split, Checkout, webhooks, "who has paid", link in the invoice email, fake provider | **Built here** |
| 2. Direct Debit by default | Save a Bacs mandate at the first payment, collect on the due date (nightly task), retry once, owner emails | Next |
| 3. Owner portal | All of a person's invoices at every yard on one page, with one sign-in (roadmap phase 2) | After phase 2 |
| 4. Syndicate cash calls | Ask members for money before the costs come, from a syndicate's member register (needs dated shares, `OWNERSHIP_WITH_DATES_PLAN.md`) | With roadmap R.6 |
| 5. Reconciliation | Stripe fees and payouts to Xero, refund and dispute events on the invoice | With phase 2 |

## 7. Settings (environment)

| Name | Default | What |
|---|---|---|
| `PAYMENTS_ENABLED` | off | The whole module. Off: every `/payments/` and `/pay/` address is 404. |
| `PAYMENTS_PROVIDER` | `stripe` | `fake` for a demo or for tests. |
| `STRIPE_SECRET_KEY` | empty | The platform's secret key. Test mode key (`sk_test_`) on staging. |
| `STRIPE_WEBHOOK_SECRET` | empty | The signing secret of the **Connect** webhook endpoint (`/payments/webhooks/stripe/`). |
| `STRIPE_API_VERSION` | the SDK's | Pinned in code; change it on purpose. |
| `PAYMENTS_PLATFORM_FEE_PERCENT` | `0.5` | The platform's fee on each payment. |
| `PAYMENTS_PLATFORM_FEE_CAP_PENCE` | `0` | A cap for the fee. 0: no cap. |
| `PAYMENTS_LINK_DAYS` | `120` | Days before a payment link stops. Paying or opening does not extend it; a new email does. |

## 8. Go-live steps (for the platform owner)

1. In Stripe, turn on Connect for the platform account. Choose the SaaS
   ("platform") profile. Do this in test mode first.
2. Add a Connect webhook endpoint for
   `https://<your address>/payments/webhooks/stripe/`, listening to events
   on **connected accounts**: `checkout.session.completed`,
   `checkout.session.async_payment_succeeded`,
   `checkout.session.async_payment_failed`, `checkout.session.expired`,
   `account.updated`. Copy its signing secret.
3. Set `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` and
   `PAYMENTS_ENABLED=true` on the **web** service.
4. Connect your own yard in **Settings → Online payments**, then pay one
   invoice of £1 with a test card (`4242 4242 4242 4242`).
5. Add the payments schedule (the fee, refunds) to the terms for yards
   before you charge a fee.

## 9. Open questions

1. **The fee.** 0.5% is in the settings now (from `payments-plan.md`).
   With `fees_collector: stripe`, the yard pays Stripe's fee too, so the
   yard pays about 2.0% + 20p on a card. A blended rate needs
   `fees_collector: application` and the platform's own Stripe pricing.
2. **Co-owner names.** Off by default. Should a racing syndicate yard
   have them on by default?
3. **Part payments.** Phase 1 pays the whole balance. Some syndicate
   members may want to pay in two parts.
