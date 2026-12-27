# Go-live checklist

The work that is left is all in dashboards, not in code. This is the order
to do it in, and why that order.

Tick each box as you go. You can stop after any phase and come back — each
one leaves the app in a working state.

**Last checked: 27 December 2026.** A tick from that check means that the
step was seen to be done: on the public site, in GitHub, in the backup
records or in the settings. A box with no tick means "not confirmed". It
does not mean "not done".

For more than one yard, do this checklist first, then
[MULTI_YARD_GO_LIVE.md](MULTI_YARD_GO_LIVE.md).

| Phase | What | Time |
|---|---|---|
| 1 | Quick wins | 20 min |
| 2 | Turn backups on | 1 hour |
| 3 | **Prove the restore works** | 1 hour |
| 4 | Get down to one host | 1–2 hours |
| 5 | Real domain and email | 1 hour + DNS wait |

**Why this order.** Phase 3 comes before phase 4 on purpose. Phase 4 is the
riskiest thing on the list, and you want a backup you have actually
restored *before* you touch hosting, not after.

---

## Phase 1 — Quick wins (20 min)

### 1.1 Turn on GitHub secret scanning

- [x] Go to the repository → **Settings** → **Code security**
- [x] Turn on **Secret scanning**
- [x] Turn on **Push protection** (this blocks a secret before it is committed)

**Done:** GitHub reports both as on (27 December 2026).

Two toggles. Free on public repos and on GitHub Advanced Security plans.

### 1.2 Set the encryption key

**Set on the web service (seen in December 2026).** Tick the other boxes
when you have confirmed them.

Without this setting, the key that encrypts your Xero tokens is derived
from `SECRET_KEY`. That works, but it means rotating `SECRET_KEY` in phase 4
would make the stored token unreadable. Set a dedicated key first.

- [x] Generate a key:

  ```bash
  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
  ```

- [ ] Save it in your password manager, **next to your backups**. A restored
      database is unreadable without it.
- [ ] Set `FIELD_ENCRYPTION_KEYS` to that value on **every** service
      (`web`, `worker`, `beat`)
- [ ] Redeploy

> **Expect Xero to disconnect.** The stored token was encrypted with the old
> derived key, so after this change it cannot be read. The app handles that
> by showing "not connected" rather than erroring.
>
> - [ ] Go to **Settings → Integrations** and reconnect Xero (2 minutes)
>
> This happens once. Do it now, deliberately, rather than by accident during
> phase 4.

### 1.3 Turn on Sentry

- [x] Create a free account at sentry.io
- [x] Create a project, platform **Django**
- [x] Copy the DSN (looks like `https://abc123@o12345.ingest.sentry.io/678`)
- [ ] Set `SENTRY_DSN` on **web and worker** (the worker is where the
      invoicing and reminders run — that is the half nobody watches)
- [ ] Leave `SENTRY_TRACES_SAMPLE_RATE` unset. The default `0.0` is right;
      tracing every request burns the free tier in days.
- [ ] Redeploy

**Check it works.** Visit a URL that does not exist on your site, then look
in Sentry. Nothing after a few minutes means the DSN did not take.

### 1.4 Watch the site and the scheduled tasks from outside

Sentry sees errors. It cannot see a worker or beat that has stopped, because
a stopped process sends nothing. These two checks can.

Two services, because each does one of the two jobs. Healthchecks.io only
waits for pings from your scheduled tasks; it does not visit a page. An
uptime service (Better Stack Uptime or UptimeRobot) visits a page.

- [ ] Create a free account at healthchecks.io, and one at Better Stack
      (or UptimeRobot)
- [ ] **Uptime (Better Stack):** add an HTTP check on
      `https://<your domain>/_health/` every 5 minutes. It returns 503 when the database or Redis is down,
      when no scheduled task has finished in 26 hours, when a scheduled
      task failed on its latest run, or (with `BACKUP_ENABLED` on) when the
      latest backup failed, the last good one is older than 26 hours, or
      `pg_dump` is older than the database (see 2.3).
- [ ] **Scheduled tasks:** in Healthchecks.io, create a project and copy its
      **ping key**. Create one check per task, with the slug set to the
      task's function name (for example `run_nightly_backup`,
      `sync_xero_invoice_statuses`, `check_invoice_status`). Daily tasks: a
      1-day period with a 2-hour grace. Reminder tasks: a cron schedule of
      weekdays only.
- [ ] Set `CRON_HEARTBEAT_URL=https://hc-ping.com/<ping key>/{task}` on the
      **worker**. Keep `{task}` as written; the app fills it in.
- [ ] Send the alerts to your phone (the app, or SMS).

**Check it works.** Open `/_health/`. Every check reads `ok`, or
`none yet` for scheduled tasks on a new deploy. The next morning, each
check in Healthchecks.io shows a ping.

**Failed tasks.** A task that fails every retry shows on **Settings →
Background Tasks**, with **Run again**. The Settings page shows a red count
when there are any.

---

## Phase 2 — Turn backups on (1 hour)

**Done:** the nightly backup runs on the worker, and each night from 11 to
26 December 2026 shows **Success** with a size for the database and for the
media. `/_health/` can still show the backup as `disabled`: that page reads
the setting of the **web** service, and `BACKUP_ENABLED` is on the worker.

### 2.1 Create the bucket

Use **Cloudflare R2**. Free tier is 10 GB, which is far more than a yard
needs, and it is a different company from Supabase — that is the point.

- [x] Sign in to Cloudflare → **R2** → **Create bucket**
- [x] Name it `yardway-backups`
- [x] Note your **Account ID** (shown on the R2 overview page)
- [x] **Manage R2 API Tokens** → **Create API token**
- [ ] Permission: **Object Read & Write**, scoped to that one bucket
- [x] Copy the **Access Key ID** and **Secret Access Key** — the secret is
      shown once only

### 2.2 Set the variables

On the **worker** service:

```
BACKUP_ENABLED=True
BACKUP_S3_ENDPOINT=https://<your-account-id>.r2.cloudflarestorage.com
BACKUP_S3_BUCKET=yardway-backups
BACKUP_S3_ACCESS_KEY=<access key id>
BACKUP_S3_SECRET_KEY=<secret access key>
```

- [x] Set those five
- [x] **Encrypt the backups.** Run `python manage.py backup --new-key` once
      (locally, or in the Railway shell). It prints a key. Set it as
      `BACKUP_ENCRYPTION_KEY` on the worker.
- [ ] **Save the same key in your password manager now.** The provider
      never sees this key. If the server is lost and the key with it, no
      backup can be read. Never change the key without moving the old one
      into `BACKUP_DECRYPTION_KEYS`, or the older backups become unreadable.
- [x] **If your `DATABASE_URL` contains `pooler.supabase.com`**, also set
      `BACKUP_DATABASE_URL`.

  The safe way to build it: **copy `DATABASE_URL` and change the port from
  `6543` to `5432`.** Change nothing else. The username and password come
  across correct, which is the point.

  Do **not** use Supabase's *Direct connection* here. That name resolves to
  an IPv6 address only, and Railway has no route to it — you get
  `Network is unreachable`. The **Session pooler** (port 5432) is IPv4 and
  is what `pg_dump` needs.

  Two errors worth recognising:

  | Error | Cause |
  |---|---|
  | `Network is unreachable` | Using the direct connection. Switch to the session pooler. |
  | `password authentication failed for user "postgres"` | The username, not the password. The pooler needs `postgres.<project-ref>`. |

- [ ] Redeploy

### 2.3 Run one by hand

Do not wait until 02:00 to find out whether it works.

- [ ] Open a shell on the Railway `web` service
- [ ] Run:

  ```bash
  python manage.py backup
  ```

- [x] It should print the sizes and the object keys it wrote
- [ ] Check the bucket in Cloudflare — two files, under
      `backups/database/` and `backups/media/`

**No shell?** Django admin can run it instead: **Periodic Tasks → Periodic
tasks**, tick `nightly-backup`, action **Run selected tasks**, **Go**. The
result appears under **Core → Backup runs**.

**If it fails**, the error says which of the four causes it is: no
`pg_dump` in the image, a `pg_dump` older than the database, wrong
credentials, or the pooler problem above.

**`pg_dump` older than the database.** `pg_dump` cannot dump a server of
a newer major version. The image installs the operating system's
`postgresql-client` package. The database's version is Supabase's: an
upgrade there is one click, and the image does not follow it. The app
makes the check itself: `/_health/` shows `"backup": "pg_dump too old"`
and the backup stops with a message that gives the two versions. The
cure is in the image: in `horse_management/railpack.json` and
`horse_management/railpack.worker.json`, change `postgresql-client` to
the package for the database's version (for example
`postgresql-client-18`), then deploy. If that package is not in the
image's operating system, do not upgrade the database before it is.

**A `Success` row with a dash under Media is not a pass.** It means the
media archive found nothing. Do 2.4 before ticking this phase off.

### 2.4 Put uploads in a bucket, not on a volume

Skip this only if **Core → Backup runs** shows a real size under Media.

A host volume attaches to **one service**. Uploads written by `web` sit on
`web`'s volume, and the backup runs on `worker` — which sees an empty
directory, archives nothing, and still records **Success**. A restore from
that backup gives you every record with no documents attached.

- [x] Cloudflare R2 → **Create bucket** → name it `yardway-media`
- [ ] Leave it **private**. No public development URL, no custom domain —
      it holds passports and insurance documents
- [ ] **Manage R2 API Tokens** → **Create API token** → **Object Read &
      Write**, scoped to that one bucket
- [ ] Set these on **web, worker and beat**:

  ```
  MEDIA_S3_BUCKET=yardway-media
  MEDIA_S3_ENDPOINT=https://<your-account-id>.r2.cloudflarestorage.com
  MEDIA_S3_ACCESS_KEY=<access key id>
  MEDIA_S3_SECRET_KEY=<secret access key>
  ```

- [ ] Copy the files already on the volume across, **on the service the
      volume is attached to**:

  ```bash
  python manage.py migrate_media_to_s3 --dry-run
  python manage.py migrate_media_to_s3
  ```

  No shell on that service? Put it in front of the start command for one
  deploy — `python manage.py migrate_media_to_s3 && gunicorn ...` — then
  take it out. Running it twice is harmless; it skips what is already
  there.

- [ ] Redeploy all three
- [ ] Open a horse with a photo and a document. Both must still load.
- [x] Run the backup again. **Core → Backup runs** must now show a size
      under Media, not a dash.
- [ ] Once that passes, detach the volume

Uploads are then reachable from every service, and `web` holds no data —
which makes phase 4 considerably easier.

### 2.5 Set a reminder to check it

- [x] Django admin → **Core → Backup runs**
- [x] Confirm there is a row with status **Success**
- [ ] Put a monthly reminder in your calendar: *"Check EquiTab backup runs"*

That table exists because a backup job that stopped three weeks ago looks
exactly like one that is working.

---

## Phase 3 — Prove the restore works (1 hour)

**Last test: 9 September 2026, passed.** The result is in the test log at
the bottom of [`BACKUP_RESTORE.md`](BACKUP_RESTORE.md). Do the test again
every six months, and after a change to the backups, the keys or the database.
Clear the ticks below before you start the next one.

**This is the most valuable hour on this list.** A backup nobody has
restored is not a backup, and it is the first thing your security reviewer
will ask about.

Full procedure with commands: [`BACKUP_RESTORE.md`](BACKUP_RESTORE.md).

The short version:

- [x] Download the newest `.dump` from the R2 bucket
- [x] Create a scratch database (**not** production):

  ```bash
  createdb yardway_restore_test
  ```

- [x] Restore into it:

  ```bash
  pg_restore --no-owner --no-privileges \
    --dbname "postgres://user:pass@host:5432/yardway_restore_test" \
    yardway-db-YYYY-MM-DDTHHMM.dump
  ```

- [ ] Run the app locally against it, with your **production**
      `SECRET_KEY` and `FIELD_ENCRYPTION_KEYS`
- [ ] Check all five:
  - [x] Sign in with a real account
  - [x] Horse list count matches production
  - [x] Open an invoice and export the PDF
  - [x] A horse photo loads (needs the media archive restored too)
  - [ ] Settings → Integrations shows Xero as connected
- [x] Write the date and how long it took in the log table at the bottom of
      `BACKUP_RESTORE.md`, and commit that
- [ ] Drop the scratch database

The Xero check is the one that catches a wrong encryption key. If it shows
disconnected, your keys did not match — find out now, not during a real
emergency.

---

## Phase 4 — Get down to one host (1–2 hours)

**Railway is live.** `c-gate.app` is served by Railway, and the last
deployment on Vercel was on 9 September 2026. Go to 4B, then 4C.

The app ran on Vercel and Railway at the same time before that. Vercel has
no worker process, so reminders and invoice automation did not run there.

### 4A — If Railway is not live yet

Not needed now. It stays here as a record.

Follow [`CUTOVER.md`](CUTOVER.md). It is a complete runbook: services,
variables, volume, smoke tests, DNS swap and rollback. Do not improvise
around it.

Its advice still stands: **leave Vercel alone until DNS has moved**, and
decommission only after Railway has been stable for about a week including
one full weekday reminder cycle.

Come back here for 4C when that week is up.

### 4B — If Railway is already live

- [ ] Confirm Railway is genuinely serving: check that a reminder email
      actually went out this week
- [x] Confirm `worker` and `beat` are both running
- [ ] Confirm the `worker` and `beat` start commands begin with
      `python manage.py wait_for_migrations && `. The files in
      `horse_management/railway/` have it; a start command typed in the
      Railway service settings overrides the file. Without it, new task code
      can run before the web deploy has migrated.

Then go to 4C.

### 4C — Decommission Vercel

- [ ] Check no preview URL points at your production database. If one does,
      that is a live exposure — do this step today.
- [ ] **Delete** the Vercel project. Not pause — a paused project keeps its
      environment variables.

### 4D — Rotate the secrets

Anything that lived in two dashboards has twice the exposure history. You
cannot prove the old value is gone, so treat it as burnt.

Do these **one at a time**, checking the app after each:

- [ ] **Database password** — rotate in Supabase, update `DATABASE_URL`
      (and `BACKUP_DATABASE_URL`)
- [ ] **Xero client secret** — regenerate in the Xero developer portal,
      update `XERO_CLIENT_SECRET`, then reconnect Xero
- [ ] **SMTP password** — revoke the Gmail app password. Better: move to
      Resend or Postmark (see phase 5) and use an API key instead of a
      password to your personal mailbox.
- [ ] **`SECRET_KEY`** — generate a new one. **Do this last, at a quiet
      hour**: it signs everyone out and invalidates pending password-reset
      links.

  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(50))"
  ```

> `FIELD_ENCRYPTION_KEYS` was set in phase 1.2, so rotating `SECRET_KEY`
> here does **not** affect the Xero token. That was the whole reason for
> doing 1.2 first.

### 4E — Delete the dead code

Once Vercel is gone, ask for this as a PR — roughly 40 lines of
host-detection branching in `settings.py` and `vercel.json` become dead.
(The `migrate`-on-cold-start block in `wsgi.py` is already gone: it let a
preview build change the production schema.) Dead conditional logic
around security settings is exactly what a reviewer flags.

---

## Phase 5 — Real domain and email (1 hour + DNS wait)

### 5.1 The domain

- [x] Buy the domain
- [x] Add it to Railway: `web` → **Settings → Networking → Custom Domain**
- [x] Point the DNS record at the CNAME target Railway gives you
- [ ] Set `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` to that domain only —
      no wildcards
- [ ] Update `XERO_REDIRECT_URI` on Railway **and** in the Xero developer
      portal
- [ ] If Google sign-in is on: add
      `https://<domain>/accounts/google/callback/` to the OAuth client's
      authorised redirect URIs in the Google Cloud console, and the domain
      to its authorised domains (`docs/GOOGLE_SIGN_IN_PLAN.md`, section 7)
- [ ] Optional: put Cloudflare in front (free) for DDoS protection and a WAF

### 5.2 Email that arrives

You send invoices. Gmail SMTP with an app password will land them in spam,
and anyone can spoof your address.

- [ ] Sign up for **Resend** or **Postmark**
- [ ] Verify your domain there
- [ ] Add the three DNS records they give you:
  - [ ] **SPF** — says which servers may send as you
  - [ ] **DKIM** — signs your mail so it cannot be forged
  - [ ] **DMARC** — tells receivers what to do with mail that fails
- [ ] Set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` on
      **web and worker**. Without it the app uses the console backend: an
      invoice "sent" only goes into the logs. Send now refuses that and
      says "Email is not set up on this server".
- [ ] Update `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and
      `DEFAULT_FROM_EMAIL` on **web and worker**
- [ ] Send yourself a test invoice and confirm it lands in the inbox, not
      spam
- [ ] Set `SITE_URL` to the app's address (for the unsubscribe link)
- [ ] Add the bounce webhook in the provider, so addresses that bounce are
      flagged on the owner's page:
  - Postmark: set `EMAIL_WEBHOOK_TOKEN` to a long random string and add a
    Bounce + Spam Complaint webhook to
    `https://<your domain>/email/events/postmark/<that token>/`
  - Resend: add a webhook for `email.bounced` and `email.complained` to
    `https://<your domain>/email/events/resend/`, and set
    `RESEND_WEBHOOK_SECRET` to its signing secret
- [ ] Optional: photos and notes from Telegram. Off until `TELEGRAM_BOT_TOKEN`
  and `TELEGRAM_WEBHOOK_SECRET` are set. The steps are in
  `docs/MESSAGING_CAPTURE_PLAN.md`, section 5

---

## Phase 6 — Hardening (30 min)

### 6.1 Give the app its own database user

Today the app signs in to Supabase as `postgres`, the most powerful user.
If the app is ever tricked into running a query, that query can do anything
`postgres` can. A separate user owns the app's tables and can do nothing
else: it cannot create users, databases or extensions.

**Take a backup first (phase 2.3).** Then, in Supabase → **SQL Editor**:

```sql
-- 1. The user. Use a long random password (a password manager makes one).
create role yardway_app login password '<long random password>'
  nosuperuser nocreatedb nocreaterole;
grant connect on database postgres to yardway_app;
grant usage, create on schema public to yardway_app;
-- Lets postgres hand tables to the new user in step 2.
grant yardway_app to postgres;

-- 2. Hand it the existing tables. Their sequences follow.
do $$
declare r record;
begin
  for r in select tablename from pg_tables where schemaname = 'public' loop
    execute format('alter table public.%I owner to yardway_app', r.tablename);
  end loop;
end $$;
```

- [ ] Run the SQL above
- [ ] Change `DATABASE_URL` on **web, worker and beat**: user
      `yardway_app.<project-ref>` (the pooler needs the `.<project-ref>`)
      and the new password. Change `BACKUP_DATABASE_URL` the same way.
- [ ] Redeploy, sign in, open an invoice, and run one backup by hand
- [ ] Keep the `postgres` password in the password manager only, for
      emergencies. It is no longer on any service.

The connection is encrypted (`sslmode=require`) unless `DATABASE_SSLMODE`
says otherwise. If a database without TLS refuses it, set
`DATABASE_SSLMODE=disable` for that database only.

### 6.2 Say where to report a security problem

- [ ] Create `security@<your domain>` and forward it to two people
- [ ] Set `SECURITY_CONTACT=security@<your domain>` on the **web** service
- [ ] Open `https://<your domain>/.well-known/security.txt`. It names the
      address. It is a 404 until `SECURITY_CONTACT` is set.

---

## Phase 7 — Settings and first-day steps added by the pre-launch review

- [ ] **`SITE_URL`** — set to the real address, for example
      `https://app.example.com`. Password reset and invitation links use it.
      Without it they take the address from the request.
- [ ] **`CLIENT_IP_PROXY_COUNT`** — leave at `1` on Railway. It tells the
      app which `X-Forwarded-For` entry is the visitor, for the sign-in rate
      limits and the audit log. Set `0` only if nothing sits in front of the
      app.
- [ ] **`BACKUP_STALE_HOURS`** — default 26. `/_health/` reports the
      backup as `stale` when the last good one is older.
- [ ] **`MEDIA_S3_*`** — set all three of bucket, access key and secret
      key, or none. With only some, the app refuses to start.
- [ ] **Farrier QR code** — open **Farrier → Print QR code** and print it.
      Codes printed before the review no longer work. If a photo of the code
      gets out, select **Make a new QR code**.
- [ ] **C-vet** — the practice's first login is let in at once. Each later
      login waits until a member of the practice selects **Let in** under
      **C-vet → People**.
- [ ] **Livery check** — after a month-end run, open **Invoices → Livery
      check**. It lists livery that an invoice missed because a stay was
      recorded or changed after the invoice was made.

---

## Phase 8 — Marketing site goes live (1 hour + DNS wait, then 10 min a week)

Do this phase when phases M1 to M4 of
[`MARKETING_SITE_PLAN.md`](MARKETING_SITE_PLAN.md) are done. Until then, a
visitor at `/` gets the sign-in page, and `robots.txt` blocks all crawlers.

Only the main address can be in search results. Every other address of the
app (a Vercel preview, a Railway address) sends `X-Robots-Tag: noindex,
nofollow`. The sign-in page, password reset and the app pages send
`X-Robots-Tag: noindex` on every address.

### 8.1 Turn the site on

- [x] Set `SITE_URL=https://c-gate.app` on the **web** service
- [x] Set `MARKETING_SITE_ENABLED=True` on the **web** service
- [ ] Set the same `SITE_URL` on the **worker**. Links in emails use it.
- [x] When the feature page videos are in their storage folder
      (`horse_management/tools/demo_videos/README.md`), set
      `MARKETING_VIDEO_URL` to that folder on the **web** service. Until
      then, the feature pages show a picture of each video.
- [ ] Redeploy

### 8.2 Check the site

- [x] Open `https://c-gate.app/` in a private window. You see the Home
      page, not the sign-in page.
- [x] Open `https://c-gate.app/robots.txt`. It has `Allow` lines for
      the public pages, for example `/features/`, `/pricing/`,
      `/help-centre/`, `/contact/` and `/privacy/`. Its last line is
      `Sitemap: https://c-gate.app/sitemap.xml`.
- [x] Open `https://c-gate.app/sitemap.xml`. It names each public page
      (31 on 27 December 2026). Each address starts with
      `https://c-gate.app/`.
- [x] Look at the header of the sign-in page:

  ```bash
  curl -s -D - -o /dev/null https://c-gate.app/accounts/login/ | grep -i x-robots-tag
  ```

  It shows `X-Robots-Tag: noindex`.
- [x] Do the same for `https://c-gate.app/pricing/`. It shows nothing.
- [ ] Send the link `https://c-gate.app/` to yourself in a message app. The
      link preview shows the share picture.

**`robots.txt` shows only `Disallow: /`?** Then `MARKETING_SITE_ENABLED` is
off, or the address in the browser is not the host in `SITE_URL`.

### 8.3 Google Search Console

Done on 8 December 2026 by option B below: the site is verified, it is in
Search Console with the business Google account as owner, and the sitemap
is submitted. Keep `GOOGLE_SITE_VERIFICATION` on the Railway Web service:
if the tag goes, Google takes the proof back. "Request indexing" and the
weekly look at the Pages report are still yours.

- [x] Go to `search.google.com/search-console`. Sign in with the business
      Google account.
- [x] Prove that the site is yours. Do **A** or **B**.

  **A. By DNS (covers every address of c-gate.app):**
  - Select **Add property**, then **Domain**. Type `c-gate.app`.
  - Copy the TXT record that Google shows.
  - Add the TXT record to the DNS of `c-gate.app`.
  - Select **Verify**. If it fails, wait 1 hour for DNS. Then select
    **Verify** again.

  **B. By a tag in the page (no DNS change):**
  - Select **Add property**, then **URL prefix**. Type `https://c-gate.app/`.
  - Choose **HTML tag**. Copy only the code in `content="..."`.
  - Set it as `GOOGLE_SITE_VERIFICATION` on the Railway **Web** service,
    or give it to Claude to set. Wait for the deploy.
  - Select **Verify**. Keep the setting: if the tag goes, Google takes the
    proof back.
- [x] Go to **Sitemaps**. Type `https://c-gate.app/sitemap.xml`. Select
      **Submit**.
- [ ] Go to **URL inspection**. Type `https://c-gate.app/`. Select
      **Request indexing**.
- [ ] Do the same for `https://c-gate.app/pricing/`, for the Features
      page (`/features/`; the old pages `/features/yard/`, `/features/manage/`
      and `/features/office/` send you there since 15 December 2026)
      and for each search page in the sitemap (for example
      `/xero-for-livery-yards/`, `/livery-yard-invoicing/` and
      `/racing-yard-software/`).
- [ ] Look at the **Pages** report each week for 4 weeks. Put the 4 dates
      in your calendar now.

In the **Pages** report, each page in the sitemap must move to **Indexed**.
App pages can show as "Blocked by robots.txt" or "Excluded by 'noindex'
tag". That is correct.

### 8.4 Bing Webmaster Tools

ChatGPT search and Microsoft Copilot use the Bing index. A site in Bing
can show in their answers. Bing also gives an **AI Performance** report: how
often Copilot cites the site, and for which questions
([`AI_SEARCH_PLAN.md`](AI_SEARCH_PLAN.md), part 2.1).

**Done (8 December 2026):** imported from Search Console; the sitemap was
read with 9 pages.

- [x] Go to `bing.com/webmasters`. Sign in.
- [x] Select **Import** under "Import your sites from GSC". Select
      `c-gate.app`. If the import is not offered, add the site by hand and
      choose **HTML Meta Tag**. Set its code as `BING_SITE_VERIFICATION` on the
      Railway **Web** service, wait for the deploy, then select **Verify**.
- [x] Go to **Sitemaps**. Make sure that `https://c-gate.app/sitemap.xml` is
      in the list. If it is not, submit it.

### 8.5 Watch the Home page

- [ ] In Better Stack (or UptimeRobot), add an HTTP check on
      `https://c-gate.app/` every 5 minutes. Put it next to the `/_health/`
      check from 1.4.
- [ ] Set the check to look for the words `The horse CRM for your yard`
      in the page, not only for status 200. A broken page can still answer 200.
      If you change the hero's heading, change these words too.

## When you are done

Give your two reviewers:

- Read-only access to the GitHub repository
- A staging login with made-up data — **not production**
  ([`STAGING.md`](STAGING.md), part 4)
- [`REVIEWER_PACK.md`](REVIEWER_PACK.md), which has the architecture, the
  data map, the threat list and the five questions worth their time
- [`SECURITY.md`](../SECURITY.md), which lists the gaps you already know
  about

A known gap earns respect. A surprise does not.
