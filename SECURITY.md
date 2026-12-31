# Security

How to report a problem with EquiTab, what the app protects, and what it
does not protect yet.

## Reporting a vulnerability

Email the address in `/.well-known/security.txt` on the live site (set
by `SECURITY_CONTACT`). Do not open a public GitHub issue for a security
problem — an open issue tells everyone about the hole before it is closed.

What happens next:

- We reply within **3 working days** to say we have it.
- We tell you within **10 working days** whether we can reproduce it, and
  what we will do.
- We fix serious problems first, and tell you when the fix is live.
- We name you in the release notes if you want us to.

Include what you did, what happened, and what you expected. A short
reproduction is worth more than a scanner report.

## What this application holds

One deployment serves many yards. It holds:

| Data | Sensitivity |
|---|---|
| Horse owner names, email addresses, postal addresses, phone numbers | Personal data (UK GDPR) |
| Invoices, rates, payments, bank details on invoice templates | Commercial and financial |
| Horse passports and insurance documents (uploaded files) | Personal and identifying |
| Vaccination and veterinary records | Operational |
| Staff sign-in credentials | Account security |

Each yard's data is kept apart from every other yard's. That boundary is
the most important one in the app (see "Separation of yards").

## Controls in place

**Separation of yards**
- Each yard row has the key of its yard. The yard comes from the signed-in
  person's membership, never from what a browser sends
  (`organisations/middleware.py`).
- Each query on a yard model is for the current yard
  (`organisations/managers.py`), and a save that links two yards is refused
  (`organisations/guards.py`).
- PostgreSQL can check the yard of each row again with row-level security
  (`organisations/rls.py`), when `ORGANISATION_RLS` is on. The PostgreSQL
  tests run with it on.
- A person of two yards keeps one sign-in. A yard can change only their
  role in that yard, not their password, name or email address.
- A C-vet practice is for one yard. Only that yard sets it up, and it opens
  only there (`cvet/access.py`, `practices_of_yard`).

**Authentication and authorisation**
- Sign-in accepts an email address, a username or a mobile number, with
  the password (`core/auth_backends.py`, `core/sign_in_name.py`). One
  number signs in one person. The number is not checked with a text
  message, so it never replaces the password and never resets it. Failed
  attempts count against the account, whichever name was typed.
- Django's password validators are on: length, common passwords, numeric
  only, and similarity to the user's own details.
- Sign-in locks after 5 failed attempts for 30 minutes (django-axes,
  keyed on the username). The person can unlock it themselves with a
  password reset, because that needs their mailbox. An administrator can
  press **Unlock** on Settings → Users, or run
  `python manage.py axes_reset_username <email>`.
- Two-step sign-in (TOTP authenticator app) with 10 single-use recovery
  codes (`core/mfa.py`, django-otp). Required for Administrators
  (`MFA_REQUIRED_FOR_ADMINS`). Wrong codes are throttled with a doubling
  wait. Setting it up signs out every other session. Only an Administrator
  can turn it off for another user, and that signs the user out
  everywhere. From a shell: `python manage.py mfa_reset <email>`.
- An Administrator can excuse a user from two-step sign-in, for their own
  yard only (`Membership.two_step_excused`). An Administrator of two yards
  needs it unless both yards excuse them. Only platform staff can excuse
  platform staff.
- "Confirm it is you" (`core/reauth.py`): the password or a two-step code,
  at most 10 minutes ago (a sign-in counts). It is needed to replace the
  authenticator, to make new recovery codes, to change your own email
  address, and to connect Google or Apple.
- "Remember this device": after a correct code, a device can be
  remembered for `MFA_REMEMBER_DAYS` (14). The next sign-in on it asks for
  the password only. The device holds a signed, HttpOnly cookie. It stops
  working after the 14 days, when the password changes, when the
  authenticator is replaced or removed, and when the account is signed out
  everywhere (the answer to a lost device). The box is ticked when the code
  page opens; a person on a shared device must clear it. Each use is in the
  account events. `MFA_REMEMBER_DAYS=0` turns it off.
- Password reset links expire after 1 hour and work once. Reset requests
  are limited per address and per IP address (`core/ratelimit.py`).
- Sign in with Google is optional (`core/google_oidc.py`, off until
  `GOOGLE_OAUTH_CLIENT_ID` is set). It never creates a user: the Google
  account must be linked to a user already, and the link is by Google's
  permanent account ID, not by email address. No Google token is stored.
  Two-step sign-in rules apply after a Google sign-in as they do after a
  password.
- A Google account is linked in one of two ways: by the user, from their
  Account Security page while signed in; or on the invitation page. The
  invitation link proves the mailbox, and the Google account must have the
  same verified email address. A leaked invitation link alone is not
  enough to link a Google account.
- An administrator can disconnect a user's Google account (Settings →
  Users), for example when the user loses it. This ends all the user's
  sessions. A user with no password then needs a new invitation.
- New users can be invited by email to sign in with Google or choose their
  own password, so an administrator never needs to know it. Invitation
  links expire after 3 days and work once.
- A farrier can sign in from the yard's QR code with no password, if the
  yard gave them a farrier-only login (`docs/FARRIER_PAGE_PLAN.md`,
  section 15). That session opens the farrier page only, and only in the
  yard of the code (`organisations/middleware.py`).
- Every feature area is gated by a role (`core/permissions.py`). Templates
  hide what a role cannot use, and every view re-checks — hiding is not
  enforcement.
- A person with Users & Roles who is not an Administrator gives only access
  that they have themselves: in a role, to a user, and when a role is
  deleted and its members move. They do not set the password or the email
  address of a person with more access (`core/views/users.py`).
- Sessions expire after 7 days without a request (`SESSION_COOKIE_AGE`).
  Expiry rolls forward, so weekly users are not signed out. A session also
  ends 30 days after sign-in, however busy (`SESSION_ABSOLUTE_AGE`).
- Users can sign out of every other device from Account Security. An
  administrator can sign any user out everywhere from Settings → Users.
- The Django admin path is set by `ADMIN_URL`, so it can be moved off the
  default that untargeted scanners try first.
- Uploaded files served from a local disk are gated by the same roles, not
  only by being signed in (`horse_management/urls.py`). Passports and
  receipts are not reachable by guessing a path.
- A new document or receipt must be what its extension says: the first
  bytes are checked, so an HTML page named `passport.pdf` is refused
  (`core/uploads.py`). PDFs and photos open in the browser; Word and HEIC
  files are served as downloads (`Content-Disposition: attachment`), from
  the bucket and from a local disk.
- An uploaded photo is opened as JPEG, PNG, WebP, HEIC or AVIF only, whatever
  its name says, and a photo of more than 50 million pixels is refused
  before it is decoded (`core/images.py`, `open_photo`). A JPEG between 50 and
  100 million pixels is decoded at a smaller size.
- With uploads in a bucket (`MEDIA_S3_BUCKET`), the bucket is private and
  every file is served through a signed link that expires after
  `MEDIA_S3_SIGNED_URL_TTL` seconds.

**Transport and browser**
- HTTPS redirect, HSTS for one year with subdomains and preload.
- Session and CSRF cookies: Secure, HttpOnly, SameSite=Lax.
- `X-Frame-Options: DENY` and a CSP `frame-ancestors 'none'`.
- Content-Security-Policy in **report-only** mode (see Known gaps).
- `Referrer-Policy: strict-origin-when-cross-origin`, so record IDs in URLs
  do not leak to third parties.
- The app keeps copies of the last 10 pages in the browser's
  `localStorage`, so the Back button is fast (htmx's history store). They
  hold what the pages showed: names, phone numbers, amounts. They are
  deleted at sign-out, and each time the sign-in page loads, which covers
  a sign-in that ended by itself (`static/js/connection.js`,
  `templates/registration/login.html`). While a person is signed in, the
  copies stay on the device.
- The main app has a service worker (`/sw.js`, `static/js/app_worker.js`).
  It stores the app's own files on the device: styles, scripts, fonts,
  icons and one page that says "No signal". It stores no page of the app
  and no answer from it, so it holds no personal data and there is
  nothing to delete at sign-out. A page load always goes to the network.
  `APP_WORKER_ENABLED=False` removes the worker and its store from each
  device the next time that device asks for `/sw.js`. C-vet has its own
  worker, with its own rules (`docs/C_VET_PLAN.md`).
- The usage figures (PostHog, when a key is set) get four events from a
  phone: a request that failed, time with no signal, a slow tap, and
  "app installed". An event holds no name and no text of a record. Its
  address has the numbers and keys taken out (`/horses/:id/edit/`), and
  no query string (`static/js/connection.js`, `pathPattern`).
- The server opens an address that a person gives in two cases only, and
  only at hosts on a list: a Google short map link, where each redirect is
  checked again (`core/geo.py`, `FOLLOW_HOSTS`), and the push service of a
  browser (`notifications/push.py`, `allowed_endpoint`). Both read the host
  with `core/web_address.py`, which refuses an address that is not plain.
- `Permissions-Policy` on every response: location and camera for this
  site only (maps, photo uploads); microphone, payment, USB and the rest off
  (`core/middleware.py`). One exception: the C-vet page
  (`/c-vet/`, a 404 unless `CVET_ENABLED` is set) allows the
  microphone for this site, for voice recordings (`cvet/views.py`).
- C-vet (`docs/C_VET_PLAN.md`, sections 7a and 7b): a practice's clinical
  notes and files are read only by members of that practice
  (`cvet/access.py`). No yard login reads them, an administrator
  included: not in a page, the Django admin, an export or the media view.
  A Vet-role login is kept on `/c-vet/` and stays signed in for 90 days
  (`CVET_SESSION_*`); untick the login in its practice to cut off a lost
  phone at once. When a visit is finished, one module (`cvet/billing.py`)
  writes the yard's part into the yard's own records: item names, amounts
  and dates, never note text. A note made while `CVET_TEST_MODE` is on is
  a test note: it writes nothing there, and it is never on a real bill,
  also when the mode changes while its visit is open.
- The database connection requires TLS (`sslmode=require`), and so does the
  backup's `pg_dump`. `DATABASE_SSLMODE` changes it.

**Secrets**
- `SECRET_KEY` has no default. The app refuses to start without one.
- Xero OAuth access and refresh tokens are encrypted at rest with Fernet
  (`core/encryption.py`). They are shown masked in the Django admin.
- Supabase (the database) and Cloudflare R2 (uploads and backups) encrypt
  everything they store with AES-256. They hold those keys.
- Backups are also encrypted before they leave the server (AES-256-GCM,
  `core/backup/crypto.py`), with `BACKUP_ENCRYPTION_KEY`, which the storage
  provider never sees. A copy of that key must be kept off the server.
- Xero error responses are cut down to their reason fields before they are
  logged or shown. The body can echo an owner's details, so it is never
  kept (`xero_integration/client.py`).
- No secret is committed to the repository. CI runs gitleaks over the full
  history on every push.

**Data integrity and recovery**
- `DATABASE_URL` missing with `DEBUG=False` stops the boot. There is no
  silent SQLite fallback that would accept data and lose it on redeploy.
- Upload limits: 5 MB per photo or document (`validate_file_size` in
  `core/models.py`), 10 MB, 499
  boundaries and 20,000 points in one boundary for a field-boundary import, and 12 MB of
  form data per request, not counting files.
- Nightly off-site backup of the database **and** the uploaded media, with
  grandfather-father-son retention (`core/backup/`). Off until
  `BACKUP_ENABLED` is set. With `BACKUP_ENABLED` on and a storage
  credential missing, the nightly task records a failed run and raises.
  With backups off, it sends no heartbeat. Every attempt is recorded in
  `BackupRun`, and `/_health/` reports the last good backup, so a job that
  stops running is visible rather than assumed. `pg_dump` gets the
  database password in `PGPASSWORD`, never on its command line. See
  `docs/BACKUP_RESTORE.md`.

**Personal data (UK GDPR)**
- An owner's page can download everything held about them as a ZIP
  (subject access), and erase their contact details and documents,
  including earlier copies in the record history (erasure).
- Name and address stay while their invoices must be kept (six years for
  HMRC), then a weekly job anonymises the owner. Old sign-in events are
  dropped after two years. See `docs/DATA_RETENTION.md`.
- CSV exports are UTF-8 with a byte-order mark and guard against
  spreadsheet formulas in typed text.

**Mistakes and recovery**
- A payment entered by mistake is voided with a reason, not deleted. It
  stays on the invoice, struck through, and stops counting toward the
  balance. It can be restored.
- Deleted charges, yard costs and documents go to Settings → Recently
  Deleted, with an Undo button on the delete message. After
  `SOFT_DELETE_RETENTION_DAYS` (30) the nightly purge removes them, and a
  document's file with them (`core/softdelete.py`, `core/tasks.py`).
- A deleted document's file stays in storage until the purge. With
  uploads in a private bucket it is still only reachable through a
  short-lived signed link.

**Audit trail**
- Every save and delete of an invoice, payment, owner, role, role
  assignment or the business settings keeps a copy of the row and the
  user who made it (django-simple-history). A deleted payment can still be
  traced to who removed it.
- Sign-ins, sign-outs, password changes and resets, invitations, user
  changes, lockout clears, "sign out everywhere" and every two-step
  sign-in change are written to `AuditEvent` with the user, the target,
  the time and the IP address (`core/audit.py`).
- Administrators see it all on Settings → Audit Log. Invoice, owner and
  user pages have a History panel.
- Not covered: changes made by scheduled tasks with `QuerySet.update()`
  (overdue sweep, reminder flags), and who *viewed* a record.

**Monitoring**
- Sentry reports unhandled errors from both the web process and the Celery
  worker. Off until `SENTRY_DSN` is set.
- sentry-sdk 3: `DATA_COLLECTION` in `core/monitoring.py` turns off the
  signed-in user and IP address, cookies, request bodies, query strings,
  local variables, database query values and task arguments. Headers are
  an allow-list (no `X-Forwarded-For`, `Cookie` or `Referer`).
  `max_request_body_size='never'` is set too. `core/monitoring.py` also
  scrubs this app's own secrets, masks the key in the address of a private
  link, and strips query strings before an event is sent. Log lines are
  not copied to Sentry. The app holds personal data; the default Sentry
  configuration would send more of it than is acceptable.
  `core/tests/test_monitoring.py` sends a request error through the real
  SDK and checks that none of this leaves.

**Supply chain and CI**
- `.github/workflows/ci.yml` — lint, missing migrations, Django checks,
  about 7,000 Python tests on SQLite and again on PostgreSQL (with every
  migration from an empty database), JavaScript unit tests.
- `.github/workflows/security.yml` — `manage.py check --deploy` at
  production settings, `pip-audit`, `npm audit`, bandit, gitleaks. Also on
  a weekly timer, because a clean dependency today gets a CVE next month.
- `.gitleaksignore` lists the findings the secret scan may pass over. Each
  entry is a single fingerprint (commit, file, rule, line) with a written
  reason. A new secret in the same file still fails the scan. Review this
  file — a suppression is a decision, not a fix.
- Dependabot for pip, npm and GitHub Actions.
- Python packages are locked: `requirements.txt` pins every package and
  the hash of each download (`pip-compile`, from `requirements.in`), and CI
  installs with `--require-hashes`. GitHub Actions are pinned to commit
  SHAs, so a moved tag cannot change what runs.

## Known gaps

Listed on purpose. A reviewer should not have to discover these.

| Gap | Risk | Plan |
|---|---|---|
| **CSP allows `unsafe-inline` and `unsafe-eval` for scripts.** Inline `<script>` blocks and Alpine.js need them today. | Medium | Move to per-tag nonces and Alpine's CSP build, then set `CSP_ENFORCE=True`. |
| **`ADMIN_URL` still defaults to `admin/`.** The setting exists; a deployment that does not set it gains nothing. | Low | Set `ADMIN_URL` in production, or restrict by IP at the proxy. |
| **Two-step sign-in is optional for roles other than Administrator.** A stolen password is enough for those accounts. | Medium | Encourage it for staff who use Invoices or Owners. Make it required per role if needed. |
| **No record of who viewed a record.** Only changes are tracked. | Medium | Log views of passports, insurance documents and owner details (plan P2). |
| **Limited rate limiting outside sign-in.** Password reset is limited; report generation and PDF export are not. Rate-limit counters are per process unless `CACHE_URL` points at Redis. | Medium | Set `CACHE_URL`. Rate-limit expensive views at Cloudflare. |
| **Uploads on a local volume are a single point of failure** where `MEDIA_S3_BUCKET` is not set. Worse, a volume attaches to one service, so the backup job on the worker cannot read files written by the web service and archives nothing while still reporting success. | Medium (availability) | Set the `MEDIA_S3_*` settings so uploads go to a private bucket. |
| **The app signs in to the database as `postgres`** until Go-live step 6.1 is done. A query the app is tricked into running can do anything. | Medium | Run the SQL in `docs/GO_LIVE_CHECKLIST.md` step 6.1. |
| **No virus scan on uploads.** Content is checked against the extension, but a real PDF can still carry malware. | Low (staff upload their own files) | ClamAV in the worker, or the storage provider's scanner, before SaaS. |
| **The restore test is done by hand.** The last one passed on 9 September 2026 (the log is in `docs/BACKUP_RESTORE.md`). Nothing makes sure that the next one is done. | Medium (availability) | Repeat the five-point restore test every six months, and after a change to the backups or the keys. Record the date. |

## Running the security checks locally

```bash
cd horse_management
pip install --require-hashes -r requirements.txt
pip install bandit pip-audit ruff

# Production-shaped settings, so the deploy checks actually apply
SECRET_KEY=$(python -c "import secrets;print(secrets.token_urlsafe(50))") \
  DEBUG=False DATABASE_URL=postgres://u:p@localhost:5432/x ALLOWED_HOSTS=example.com \
  python manage.py check --deploy --fail-level WARNING

pip-audit --requirement requirements.txt --strict
bandit --configfile bandit.yaml --recursive . --severity-level medium
ruff check .
```
