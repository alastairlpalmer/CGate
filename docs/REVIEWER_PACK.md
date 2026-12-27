# Reviewer pack

For the developer and the security reviewer. Read this first — it should
save you a day of orientation.

Related: [`SECURITY.md`](../SECURITY.md) (controls and known gaps),
[`BACKUP_RESTORE.md`](BACKUP_RESTORE.md), [`CUTOVER.md`](CUTOVER.md)
(the Vercel → Railway migration).

## What the application does

EquiTab manages a horse livery yard. Horses, their owners, which field each
horse is in, what that costs, monthly invoicing, health records, and
automated email reminders. One deployment serves many yards, and each
yard's data is kept apart (`SECURITY.md`, "Separation of yards").

## Architecture

```
                        ┌─────────────────────────────┐
   Browser ── HTTPS ──▶ │ Railway: web                │
                        │ gunicorn + WhiteNoise       │
                        │ Django 5.2 / Python 3.11    │
                        └──┬────────┬─────────┬───────┘
                           │        │         │
              ┌────────────▼──┐  ┌──▼─────┐  ┌▼──────────────┐
              │ PostgreSQL    │  │ Redis  │  │ Private bucket│
              │ (Supabase)    │  │(broker)│  │ (R2): media   │
              └───────────────┘  └──┬─────┘  └───────────────┘
                                    │
                     ┌──────────────┴──────────────┐
                     │                             │
             ┌───────▼────────┐            ┌───────▼────────┐
             │ Railway: worker│            │ Railway: beat  │
             │ celery worker  │            │ celery beat    │
             └───────┬────────┘            └────────────────┘
                     │
        ┌────────────┼─────────────┐
        │            │             │
   ┌────▼────┐  ┌────▼─────┐  ┌────▼──────┐
   │ SMTP    │  │ Xero API │  │ PostHog   │
   │ invoices│  │ OAuth2   │  │ analytics │
   │reminders│  │ invoices │  │ (proxied) │
   └─────────┘  └──────────┘  └───────────┘
```

**Note on hosting.** Railway serves the live site. The app ran on Vercel
before that, and the last deployment there was on 9 September 2026. Some
code for Vercel is still in `settings.py`. `CUTOVER.md` is the record of
the move.

## Where to look first

The highest-value files for a security review, in order:

| File | Why |
|---|---|
| `horse_management/horse_management/settings.py` | Every security setting, and roughly 40 lines of host-detection branching worth a second opinion. |
| `core/permissions.py` + `core/features.py` | The single authorisation seam. Every view declares a feature and a level. |
| `horse_management/horse_management/urls.py` | The gated `/media/` serving. Uploaded passports live behind this. |
| `core/auth_backends.py` | Sign-in by email or username. Handles the case where one string matches two accounts. |
| `core/encryption.py` + `core/fields.py` | Fernet encryption of the Xero tokens at rest. |
| `core/views/analytics_proxy.py` | A reverse proxy to PostHog. The upstream host is fixed by settings, so it is not an open proxy — please confirm that reading. |
| `xero_integration/client.py` | OAuth2 token refresh, under `select_for_update`. |
| `invoicing/services.py` | Money. Rate splitting between co-owners, partial periods, VAT. |

## Data map

| Data | Where | Retention today |
|---|---|---|
| Owner name, email, address, phone | PostgreSQL `core_owner` | See `DATA_RETENTION.md` |
| Invoices and payments | PostgreSQL `invoicing_*` | See `DATA_RETENTION.md` (UK: keep 6 years) |
| Horse passports, insurance documents | Private bucket, `documents/` | See `DATA_RETENTION.md` |
| Horse photos, receipts | Private bucket | See `DATA_RETENTION.md` |
| Staff accounts and password hashes | PostgreSQL `auth_user` | Until deleted |
| Failed sign-in attempts | PostgreSQL `axes_accessattempt` | Cleared after the cool-off |
| Product analytics events | PostHog EU cloud | PostHog default |

**Analytics and personal data.** PostHog runs for signed-in users only.
Session replay masks every input and all page text. Query strings are
stripped before events leave the browser, because the search box puts owner
and horse names into `?q=`. Usernames are not sent to person profiles by
default (`POSTHOG_SEND_USERNAMES=False`). This is worth checking — see
`templates/includes/posthog.html` and `core/analytics.py`.

**Retention.** [`DATA_RETENTION.md`](DATA_RETENTION.md) gives each period
and the job that removes the data.

## Threat list

Who would attack this, and what they would want. Ordered by how likely we
think each one is.

1. **A former employee with a live account.** Most likely by far. They know
   the URL, they know owner names, and their account may still work.
   *Control*: roles, and deactivation in Settings → Users.
   *Gap*: no automatic review of dormant accounts.

2. **Credential stuffing against a staff account.** Owner email addresses
   are printed on invoices, so the username half is not secret.
   *Control*: lockout after 5 failures (django-axes).
   Two-step sign-in is required for Administrators.
   *Gap*: it is optional for the other roles.

3. **An owner seeing another owner's data.** There is no owner-facing
   login today, so this is limited to staff with a restricted role.
   *Control*: `core/permissions.py`, re-checked on every view and on
   `/media/` paths.
   *Please review this specifically.* It is the control we most want a
   second pair of eyes on.

4. **Theft of the Xero refresh token.** It grants access to the yard's
   accounting data without touching this app.
   *Control*: encrypted at rest; masked in the admin.
   *Gap*: an attacker with the running app's environment has the key.

5. **Loss of the uploaded files.** Not an attack, but a high-impact
   failure. Passports and photos are in one private bucket.
   *Control*: the nightly backup copies them to a second bucket. See
   `BACKUP_RESTORE.md`.

6. **Invoice fraud through a bug, not a breach.** A rate-splitting or
   partial-period error silently bills the wrong amount. There is history
   here — see `docs/QA_REPORT.md`.
   *Control*: `invoicing/test_*.py` is the largest part of the suite.

## What we would most like from the review

1. Is `core/permissions.py` actually a complete seam? Find a view or a
   template that reaches data without going through it.
2. Is the `/media/` gating in `urls.py` correct for every prefix, including
   ones added later?
3. Is `core/views/analytics_proxy.py` genuinely not an open proxy?
4. Is the Vercel/Railway settings branching hiding a case where a
   production deployment runs with a development setting?
5. Is the money code right? Co-owner splits, partial periods, VAT.

## Running it

```bash
cd horse_management
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then set SECRET_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Tests (about 7,000):

```bash
DJANGO_SETTINGS_MODULE=horse_management.test_settings \
  python manage.py test --parallel auto
```

Security checks: see the last section of `SECURITY.md`.

## Access we will give you

- **Read-only** access to the GitHub repository.
- A sign-in on a **staging** deployment with made-up data
  ([`STAGING.md`](STAGING.md)). Staging sends email only to the
  testers, and each page shows a "Staging" band.
- A **read-only** database user on staging.

Not production, and not production secrets. If something can only be
reproduced on production, tell us and we will run it with you.
