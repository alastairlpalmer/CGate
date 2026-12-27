# Staging: a test copy of EquiTab

**Status (15 December 2026):** the code is built. You make the copy on
Railway and on a second database (part 3). Time: about 1 to 2 hours.

## 1. In short

- Staging is a second copy of EquiTab. It has its own database and
  made-up data.
- It cannot reach the real people of a yard. Email and phone
  notifications go only to the testers that you name.
- Use it to test a change first, to rehearse the database guard (wave 3)
  and the move to the platform address (wave 5), and for testers and
  reviewers.
- Give Claude or a reviewer a **staging** login only. Never give them
  production access.

## 2. What staging does

One variable, `STAGING=True`, turns on all of these guards
(`core/staging.py`, `horse_management/settings.py`):

| Part | On staging |
|---|---|
| Email | Goes only to the addresses in `STAGING_EMAIL_ALLOWED`. Other addresses are taken off each message, and the log says how many. A message with no address left is not sent. Each subject starts with `[Staging]`. |
| Phone notifications | Web push, iPhone push and Telegram go only to people whose email is in `STAGING_EMAIL_ALLOWED`. |
| Backups | Off. The heartbeat pings are off. |
| Usage events (PostHog) | Off. |
| Errors (Sentry) | Go to the environment `staging`. |
| Xero | Off. `STAGING_XERO=True` turns it on: connect the **Xero Demo Company** only. |
| Telegram | Off. `STAGING_TELEGRAM=True` turns it on: use a **second bot**. With the live bot's token, one "connect" on staging moves the live bot's messages to staging. |
| Uploads bucket | Must have `staging` in its name. If not, the app does not start. Or set no bucket. |
| Search engines | Kept out on each page (`noindex`, and `robots.txt` says `Disallow: /`). No email-link file for the iPhone app. |
| Each page | Shows a brown band at the top: "Staging: a test copy of EquiTab. The data is made up. Email goes only to the testers." |
| `setup_staging` | Works only here. It refuses a database with horses in another yard (part 3, step 6). |

The guards also work with a copy of the live data in staging (a
rehearsal, part 6). But a copy of live data has other rules: see part 6.

## 3. Set it up (you)

### Step 1: choose the address

Use `staging.c-gate.app`. You add the DNS record in step 7.

### Step 2: make the database (20 minutes)

Make a **second Supabase project**, for example `cgate-staging`. It is
the same type of database as production (Postgres behind the pooler).

1. In Supabase, select **New project**. Use the same region as
   production.
2. Save the database password in your password manager.
3. Get the **session pooler** connection string (not the direct one:
   the direct address is IPv6 only, and Railway cannot reach it).

> A free Supabase project pauses when nobody uses it for some days.
> Then staging shows an error until you restore the project in the
> Supabase dashboard. Check the current Supabase rules and prices.

Another possibility is a Postgres service from Railway, in the staging
environment. It is quicker to make, but it is not the same as production.

### Step 3: make the Railway environment (10 minutes)

1. Open the app's project on Railway.
2. Open the environment menu (at the top). Select **New environment**.
3. Select **Duplicate** `production`. Name it `staging`.

> **Warning: Railway copies the live variables.** A duplicated
> environment gets the services, the variables and the settings of
> production. Railway keeps the services as "staged" until you select
> **Deploy**.
>
> **Do not deploy yet.** If staging starts with the live variables, it
> uses the live database. Its `beat` service then sends the scheduled
> emails a second time, to the real people.
>
> First do step 4. Then deploy.

If you see a service in staging that runs with the live variables, open
it and remove its deploy at once. Then do step 4.

### Step 4: change the variables (30 minutes)

Change these on **each** staging service: `web`, `worker` and `beat`.
Railway shows the environment name at the top. Make sure it says
`staging`.

**Must change:**

| Variable | Staging value | Why |
|---|---|---|
| `STAGING` | `True` | Turns on the guards in part 2. |
| `STAGING_EMAIL_ALLOWED` | Your address and the testers' addresses, with commas. Or `@` and a domain, for example `@c-gate.app`. | Only these get email. Empty: nobody gets email. |
| `DATABASE_URL` | The staging session pooler string (step 2) | **Never the live database.** |
| `MIGRATE_DATABASE_URL` | Remove it, or the staging owner string (wave 3) | The live one changes the live tables. |
| `CELERY_BROKER_URL`, `CACHE_URL` | The staging Redis | With the live Redis, the live worker runs staging's jobs on the live database. A reference to the Redis service (`${{Redis.REDIS_URL}}`) points at the staging Redis. A typed-in address does not: change it. |
| `SECRET_KEY` | A new value | Not the live one. |
| `FIELD_ENCRYPTION_KEYS` | A new key (command in `GO_LIVE_CHECKLIST.md`, step 1.2) | The live key opens the live Xero tokens. |
| `SITE_URL` | `https://staging.c-gate.app` | Links in emails. |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | The staging address only | — |
| `ADMIN_URL` | A value that is not the live one | — |

**Remove (or give staging its own):**

| Variable | What to do |
|---|---|
| `BACKUP_S3_*`, `BACKUP_DATABASE_URL`, `BACKUP_ENCRYPTION_KEY`, `BACKUP_DECRYPTION_KEYS`, `RESTORE_TEST_*` | **Remove all.** These keys open the live backups. |
| `MEDIA_S3_*` | Remove, or use a second bucket with `staging` in its name and its own key. Without a bucket, uploads are lost at each deploy. That is OK for tests. |
| `EMAIL_HOST_PASSWORD` (or the email provider key) | Make a **second** sending key for staging. Then you can stop it without a change to production. |
| `EMAIL_WEBHOOK_TOKEN`, `RESEND_WEBHOOK_SECRET` | Remove. |
| `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` | Remove at first. Password sign-in works. To test Google sign-in, make a second OAuth client with `https://staging.c-gate.app/accounts/google/callback/`. |
| `XERO_*` | Remove. Or a second Xero app, `STAGING_XERO=True`, and the Xero Demo Company. |
| `TELEGRAM_*` | Remove. Or a second bot and `STAGING_TELEGRAM=True`. |
| `APNS_KEY_ID`, `APNS_PRIVATE_KEY` | **Remove.** The APNs key is a secret. Put it on staging only if nobody else can read the staging variables. |
| `CRON_HEARTBEAT_URL`, `POSTHOG_API_KEY` | Staging turns them off. You can remove them. |
| `INDEXNOW_KEY`, `GOOGLE_SITE_VERIFICATION`, `BING_SITE_VERIFICATION` | Remove. |

**Can stay:** `SENTRY_DSN` (staging errors go to the environment
`staging`), the switches such as `RACING_ENABLED`, and the times.

`CVET_ENABLED`: keep it off, or keep `CVET_TEST_MODE=True`.

### Step 5: deploy (10 minutes)

1. Select **Deploy** in the staged-changes bar.
2. The `web` service runs `migrate` on the staging database first. This
   can take some minutes on a new database.
3. Open the `web` service's address. You see the brown band at the top.

**If the band is not there, stop.** `STAGING` is not `True` on that
service.

### Step 6: the made-up data and the logins (5 minutes)

1. Open a shell on the staging `web` service.
2. Run:

   ```bash
   python manage.py setup_staging --admin-email you@yourmail.example
   ```

3. The command makes:
   - the **Sample Yard**: 10 horses, 6 owners, 2 sites, vaccinations,
     farrier visits. Every name and number is made up.
   - **you** as its Administrator. It prints a link: open it to set your
     password. Then set up the two-step code.
   - a **demo login** `demo@example.com` with the role "Yard manager".
     It prints the password one time. Save it in your password manager.

Run it again: it changes nothing, and shows what is there.
`--new-password` gives the demo login a new password.
`--demo-email` uses another address.

**If it says "This database has horses in ... yard(s)": stop.**
`DATABASE_URL` can be the live database. Check step 4.

### Step 7: the address (10 minutes, then the DNS wait)

1. Staging `web` service: **Settings → Networking → Custom Domain**.
   Add `staging.c-gate.app`.
2. Add the CNAME record that Railway gives you at your DNS provider.
3. Open `https://staging.c-gate.app`. Sign in with the demo login.

### Step 8: a test email (2 minutes)

1. Sign in as you. Send an invite or a password reset to your own
   address.
2. It arrives, and the subject starts with `[Staging]`.
3. Invite a person with an address that is **not** in
   `STAGING_EMAIL_ALLOWED`. The email does not arrive. The `web` log says
   `Staging: 1 address(es) taken off`.

## 4. Who gets what

| Person | Gets | Never gets |
|---|---|---|
| You | Everything | — |
| Claude | A staging login (the demo login, or a person in the sample yard). If needed, a read-only user on the staging database. | Production logins, production variables, the Railway project, the APNs key, backup keys. |
| The security reviewer (`REVIEWER_PACK.md`) | A staging login, and a read-only user on the staging database. | Production. |
| Testers | A staging login of their own (invite them in the sample yard). | — |

**Do not give anybody access to the Railway project.** The project holds
production too, and a person with access can read the production
variables. If a person must deploy staging, move staging to a Railway
project of its own first.

## 5. Use staging

- **Test a change first.** Both environments deploy `main`. To test a
  branch on staging first: staging service → **Settings → Source**, set
  the branch, then deploy. Set it back to `main` after the test.
- **The database guard (wave 3).** Do `MULTI_YARD_GO_LIVE.md`, part 5,
  on staging first.
- **The iPhone app.** Make a staging build (`CGATE_APP_URL`,
  `ios-app/README.md`) for internal testers only.
- **A load test** (`LAUNCH_READINESS_PLAN.md`): run it against staging,
  never against production.

## 6. A rehearsal with a copy of the live data (wave 5)

The move to the platform address is rehearsed with a restored backup.
Then staging holds **real people's data**. The guards stop email and
phone notifications to them. But the data is still personal data:

1. Before the restore: check `STAGING=True` and `STAGING_EMAIL_ALLOWED`.
2. During the rehearsal, staging is like production: no Claude access,
   no reviewer access, no testers.
3. To read the encrypted fields (the Xero tokens), staging needs the
   live `FIELD_ENCRYPTION_KEYS` (`BACKUP_RESTORE.md`). Do not add them:
   the rehearsal does not need Xero.
4. After the rehearsal: delete the staging database data. Then run
   `migrate` and `setup_staging` again for made-up data.

## 7. Apple's reviewer login: on the live platform, not on staging

Apple's reviewer (Beta App Review, and later App Review) uses the
**same build** that the testers get. That build opens the live address
(`c-gate.app` until go-live, then `app.c-gate.app`). So the reviewer
signs in on the **live** platform, not on staging.

So the reviewer login is:

- a person in the **Sample Yard on the live platform** (made-up data);
- with a role that is **not** Administrator (an Administrator must use
  a two-step code, and the reviewer cannot);
- made **after wave 3** (the database guard). Then a mistake in a page
  cannot show the reviewer another yard's data.

`setup_staging` works on staging only. On the live platform, use
`setup_review_login` after wave 3 (`MULTI_YARD_GO_LIVE.md`, part 8).
The Sample Yard is a **demo yard**: its email goes only to its own
people with a sign-in, on staging and on the live platform.

Our own staff are **internal** testers. Apple does not review internal
builds, so they need no reviewer login. Only the farm's staff (external
testers) need Beta App Review.

## 8. Problems

| What you see | What to do |
|---|---|
| The app does not start. The log says `STAGING is on, and MEDIA_S3_BUCKET is ...` | Remove `MEDIA_S3_*`, or use a bucket with `staging` in its name. |
| No band on the pages | `STAGING` is not `True` on that service. |
| No email arrives | Add the address to `STAGING_EMAIL_ALLOWED`. Check the email key (step 4). |
| `setup_staging` says "This is not a staging copy" | Run it on the staging `web` service. |
| `setup_staging` says "horses in ... yard(s)" | Check `DATABASE_URL` (step 4). Only if the other yards are made up too: add `--other-yards-ok`. |
| Google sign-in says `redirect_uri_mismatch` | Use a second OAuth client for staging (step 4), or remove the Google variables. |
| An error page on every page after some days | The free Supabase project paused. Restore it in the Supabase dashboard. |

## 9. Cost

About £40 to £70 a month (`TESTFLIGHT_PLAN.md`, section 8). Railway
charges for what the staging services use. A paid Supabase project has
its own price. Check the current prices.
