# Multi-tenancy plan: build and run

Date: 18 November 2026. Status: proposal. Replaces the outline in [`LAUNCH_READINESS_PLAN.md`](LAUNCH_READINESS_PLAN.md) P2 items 1–5 and 11 when approved.

**Changed on 10 December 2026:** the owner chose to start now, with the onboarding parts (import tool, setup checklist, sample data, support login, move one yard) in scope from the start. Section 7 has the reasons, the conditions, the new size and the new order. It replaces "When to start" below.

## Summary

- **Goal:** one C-gate platform serves many yards. Each yard sees only its own data. Owners, farriers and vets can work across yards.
- **Design:** one shared Postgres database. Every yard-owned row has an `organisation` key. Two guards stop leaks: a default query filter in Django, and Postgres row-level security (RLS) under it.
- **Time with one developer:** 19–23 weeks.
- **Time with parallel AI agents:** **7–10 weeks elapsed.** It is not 1–2 weeks. The code is fast to write, but four steps cannot run in parallel: the foundation, human review of security code, the move of live data, and the external penetration test. Section 4 explains this.
- **Do first:** steps 1–3 of [`MODULES_PLAN.md`](MODULES_PLAN.md). Wave 1 gives one agent per app, and today half the code is in `core`.
- **When to start:** ~~add the organisation key now (wave 0, about 1 week). Start the full build when Launch plan P1 is done and 3–5 yards have agreed to pay. Until then, give each new yard its own deployment.~~ **Now** (10 December 2026, section 7).

## 1. The code today

| Item | Count | What changes |
|---|---|---|
| Data models | 66 | Yard-owned models get an `organisation` key |
| ORM calls (`.objects.`) | 3,634 | Filtered by the default manager. Each call site is checked. |
| Raw SQL | 2 | Rewritten or given an explicit filter |
| Celery tasks | 17 | Run once per organisation |
| Management commands | 16 | Take `--org`, or loop over organisations |
| Unique rules (`unique=True`, `UniqueConstraint`) | 26 | Become unique per organisation |
| Settings singletons | 3 (`BusinessSettings.get_settings()`, `XeroConnection.get_connection()`, `SiteSettings`) | Read the current organisation. About 30 call sites. |
| Templates | 256 | Little change. Branding and names come from the organisation. |
| Test files | 172 | Gain a default organisation in the test base class |

Already in place: C-vet keeps the practice as a separate organisation (`cvet.Practice`). `PracticeYardLink` already notes that it will get a yard key.

## 2. Design

### 2.1 Choice

| Option | For | Against | Decision |
|---|---|---|---|
| **Shared database, `organisation` key on each row, plus RLS** | Owners, farriers and vets across yards (roadmap 4.2, 4.7). One deploy, one migration. | One missed filter leaks data. Two guards fix this. | **Use this** |
| Schema per yard (`django-tenants`) | Fewer query changes | Cross-yard owners and suppliers are hard. Each migration runs once per yard. | No |
| Deployment per yard | Strongest separation | Does not scale past about 10 yards. No cross-yard owner view. | Only as a stopgap, before the build |

### 2.2 Parts

1. **`Organisation`**: name, slug, plan, status (trial, active, suspended, closed), data region, created date.
2. **`Membership`**: user, organisation, role. One user can belong to many yards. This replaces the global `UserRole` for yard roles.
3. **Current organisation**: a middleware runs after `AuthenticationMiddleware` and MFA. It reads the subdomain (`<slug>.<domain>`) or the session, checks membership, and sets a `contextvars` value.
4. **Default manager**: `OrgScopedManager` filters every query by the current organisation. **It fails closed:** with no organisation set, it raises an error. It does not return all rows. Code that must see all yards (platform admin, nightly loops) uses `Model.all_orgs` and is reviewed.
5. **Postgres RLS**: each yard table has a policy `organisation_id = current_setting('app.current_org')`. The request sets that value at the start of each transaction. The app's database user cannot bypass RLS. A missed Django filter then returns no rows instead of another yard's rows.
6. **Save guard**: a `pre_save` check refuses a row whose `organisation` is not the current organisation.
7. **Settings**: `BusinessSettings.get_settings()` and `XeroConnection.get_connection()` read the current organisation. Their call sites do not change.
8. **Files**: storage keys start with `org/<id>/`. Signed URLs check the organisation before they are issued.
9. **Background jobs**: each beat entry runs a small loop that starts one task per active organisation. Each task sets the organisation context first. Failed tasks record the organisation.
10. **Numbering**: invoice and credit note sequences become per organisation, still gap-free.
11. **Cross-yard people** (later, roadmap 4.2 and 4.7): an owner account and a supplier account sit above organisations. Each yard keeps its own `Owner` record. A link connects the account to that record. A yard never sees another yard's record.

## 3. Build plan in waves

Each wave ends with all tests green on `main`. The app keeps working for our yard after every wave. Work goes to `main` in small PRs behind tests, not on one long branch.

| Wave | Work | Can run in parallel? | Elapsed time |
|---|---|---|---|
| **0. Foundation** | `Organisation` and `Membership` models. `organisation` key on all yard models, nullable. Fill every row with organisation 1. Make the key required. Context variable and middleware. `OrgScopedManager` (logs a warning only at this stage). Test base class with a default organisation. | **No.** One agent, then a careful human review. Everything else depends on it. | 1–1.5 weeks |
| **1. Scope the queries** | One agent per app: `core`, `core/dashboard`, `billing`, `health`, `invoicing`, `notifications`, `xero_integration`, `cvet`. Each agent checks every query, view, form choice list, report and CSV export in its app. Each agent adds tests that try to read another yard's rows. | **Yes**, 8 agents | 1.5–2 weeks (review is the limit) |
| **2. Shared parts** | (a) Settings singletons and Xero per organisation. (b) File storage prefix and signed URL check. (c) Celery loop per organisation and commands with `--org`. (d) Unique rules and numbering per organisation. (e) Membership, yard switcher and invites. | **Yes**, 5 agents | 1.5 weeks |
| **3. Hard guards** | Turn the manager to fail closed. Add RLS policies and a database user that cannot bypass them. CI job that runs the full test suite with two organisations and checks every list page for leaks. | Partly. RLS and the CI job in parallel. | 1 week |
| **4. SaaS parts** | (a) Self-serve sign-up and setup steps. (b) Stripe Billing: plans by horse count, trial, failed payment, suspend. (c) Support login as a yard with an audit record. (d) Export and delete one organisation's data. | **Yes**, 4 agents | 1.5–2 weeks |
| **5. Go live** | Restore the live database to staging and run the migration there. Soak for one week with our yard's real use. Move production. External penetration test. Data processing agreement and updated privacy terms. | **No** | 2–3 weeks, plus lead time for the pen test |
| **Total** | | | **about 7–10 weeks** |

## 4. Why parallel AI agents do not make it 2 weeks

Parallel agents cut the coding time a lot: from about 20 weeks to a few weeks of agent work. They do not cut these steps:

1. **The foundation is serial.** Every other change depends on the `Organisation` model, the manager and the context. If agents start before it is stable, they all build on a moving base.
2. **Conflicts in large shared files.** `core/models.py` holds most models. Eight agents that each edit it cause merge conflicts. Wave 0 makes all model changes in one PR, so that later waves edit views, not models.
3. **Human review is the limit.** This is the most security-critical change in the app. One missed filter shows one yard's owners and invoices to another yard. A person must read each wave. The Launch plan still lists "no named reviewer" as a gap. Fix this first.
4. **Agents mark their own work as correct.** A test written by the same agent that wrote the code can miss the same case. Wave 3 adds guards that do not depend on any agent being right: fail-closed manager, RLS, and a two-organisation leak test across every page.
5. **Live data and outside parties.** The migration needs a staging rehearsal and a soak period. The pen test firm, the solicitor and Stripe's live-mode checks have their own lead times.

The honest range is **7 weeks** if review is fast and nothing surprising appears, and **10 weeks** if review takes 2–3 days for each wave or the staging rehearsal finds problems.

## 5. Running the platform after the build

### 5.1 New yards

1. The yard signs up at `<domain>/signup`: name, email, horse count.
2. C-gate creates the organisation in **trial** status, makes the person the administrator, and asks them to set up MFA.
3. Setup steps, in order: business details and VAT, sites and fields (Land App or RPA import), rates, horses and owners (import wizard), Xero link, invite staff, invite owners.
4. A checklist on the dashboard shows what is left. Support sees the same checklist.
5. Trial ends after 30 days. Stripe asks for a card or Direct Debit. With no payment method, the yard goes **read-only** for 14 days, then **suspended**.

Measure: days from sign-up to first invoice sent (activation). Target: under 14 days.

### 5.2 Releases and database changes

- One deployment serves every yard. Every release reaches every yard.
- Staging holds a copy of production with personal data anonymised. Every release runs there first.
- Database changes follow **expand, then contract**: add the new column, deploy code that writes both, backfill, then remove the old column in a later release. No release locks a large table.
- Risky features go behind a per-organisation feature flag (`core/features.py`). Turn them on for our yard first, then for pilot yards, then for all.
- Railway "Wait for CI" and branch protection stay on.

### 5.3 Monitoring

- Every log line, Sentry event and failed task carries `org_id`. Never the yard name in a log line.
- Dashboards per organisation: request errors, slow pages, task failures, Xero sync errors, email bounces.
- Alerts: any cross-organisation access refused by RLS is a **page-level alert**. It means a filter was missed, even though RLS stopped the leak.
- Noisy yards: rate limits per organisation on imports, exports and PDF generation. A large import runs as a background task.

### 5.4 Support

- Staff at C-gate use **support login** to see a yard as its administrator. Each use needs a reason, lasts at most 60 minutes, shows a banner, and writes an audit record that the yard can see.
- Support never edits money records (invoices, payments) in support login. The yard does this, or support uses a logged admin action.
- One help inbox, tagged by organisation.

### 5.5 Backups, restore and data rights

- The whole database is backed up as today, plus Supabase point-in-time recovery.
- **Restore one yard:** a command exports one organisation's rows and files to an encrypted archive, and imports it into a fresh organisation. Test this every quarter, as `BACKUP_RESTORE.md` does for the full database.
- **Leaving yard:** the yard downloads a full export (CSV and PDFs). C-gate keeps the data for 30 days, then deletes it. A deletion record goes to the audit log. (Built: the data is kept until the yard asks for it to be deleted. Nothing deletes it automatically. The closed-yard page says this.)
- Owner data requests (access, erasure) stay the yard's job. The yard is the controller and C-gate is the processor. The tools in `core/gdpr.py` work per organisation.

### 5.6 Billing for yards

- Stripe Billing holds the subscription. The plan comes from the horse count on the first day of each month.
- Add-ons (payments, breeding, maps, C-vet link) are Stripe subscription items.
- Failed payment: Stripe retries for 14 days and emails the yard. Then the yard goes read-only. C-gate never deletes data because of a failed payment.
- Owner payments (payments plan) use Stripe Connect. Each yard's money goes to its own Stripe account.

### 5.7 Security

- The two-organisation leak test runs in CI on every PR.
- Every query that uses `all_orgs` needs a code owner review (`CODEOWNERS`).
- Quarterly: access review of C-gate staff, support login log review, restore test.
- Yearly: external penetration test, update of the security questionnaire answers.
- Incidents: a status page, and email to the affected yards' administrators within 24 hours of a confirmed data incident. The ICO gets a report within 72 hours if personal data is at risk.

### 5.8 Legal

- Terms of service for yards.
- Data processing agreement for each yard, signed on sign-up.
- Public list of sub-processors (Railway, Supabase, storage, email, Sentry, Stripe, Xero).
- Data region: UK or EU for all providers. Check each one (Launch plan P1 dashboard item 8).

### 5.9 Weekly numbers

| Number | Why |
|---|---|
| New sign-ups, and activated yards | Shows if sign-up and setup work |
| Weekly active yards | Shows real use |
| Invoices sent and money collected through C-gate | The core value |
| Owners signed in | The growth loop (roadmap phase 2 and 4) |
| Yards invited by owners | The growth loop |
| Churned yards and the reason | Shows what to fix |
| Support tickets per yard | Shows where the product is hard |

### 5.10 When to scale further

| Trigger | Action |
|---|---|
| Database CPU above 60% at peak for a week | Larger database plan. Read replica for reports. |
| One yard is more than 20% of all rows | Check its indexes and queries. Consider its own database later. |
| More than 1,000 yards, or a customer requires it | Move that customer to a dedicated database with the same code (the `organisation` key makes this a copy, not a rebuild) |
| A non-UK customer | Region choice per organisation |

## 6. Decisions needed

1. **Who reviews each wave?** Without a named reviewer, the 7–10 weeks becomes longer, or the risk goes up.
2. **Start wave 0 now?** It is about 1 week and it does not change the app for users. It makes every later step cheaper.
3. **Web address per yard:** a subdomain per yard (`yourfarm.<domain>`), or one address with a yard switcher? Subdomains are clearer for owners. One address is simpler for staff who work at many yards. This plan supports both.

## 7. Start now (10 December 2026)

The owner chose to start now, not when 3–5 yards pay. The board's order
(`market/board-review/BOARD.md`: pay-now links, then owner updates, then
multi-tenancy) changes. The iPhone app's part is in
[`TESTFLIGHT_PLAN.md`](TESTFLIGHT_PLAN.md).

### 7.1 Why now

**The work grows each week.** The same count, made on the two dates
(tests and migrations not counted):

| Item that must learn about yards | 18 Nov 2026 | 10 Dec 2026 | Growth |
|---|---|---|---|
| Data models | 69 | 111 | +61% |
| Queries (`.objects.`) | 890 | 1,534 | +72% |
| Unique rules | 30 | 55 | +83% |
| Background tasks | 20 | 26 | +30% |

The table in section 1 counted in a different way (with tests), so its
numbers are not comparable with these.

Also:

1. Each separate install is a merge job later. The board plan allowed
   up to 10.
2. One platform is easier to run: one deploy, one backup, one restore
   test, one set of secrets, one monitor.
3. The iPhone app opens one address, and the sign-in finds the yard.

### 7.2 Conditions

1. **A named person reviews each wave** (decision 1 in section 6). Without
   a reviewer, no second yard's real data goes onto the platform.
2. **Guards first, not last.** The fail-closed manager, Postgres RLS and
   the two-yard leak test start in waves 0 and 1, not in wave 3. The
   safety must not depend on tests written by the agent that wrote the
   code.
3. **Before our live data moves:** backups on and a tested restore
   (`GO_LIVE_CHECKLIST.md`, phases 2 and 3), and a rehearsal of the move
   on staging.
4. **An external penetration test before a second yard's real data goes
   in.** Book it now: test firms have a wait. About £5,000 to £8,000 (CTO
   estimate, `market/board-review/CTO.md`, section 7).

### 7.3 Size

Section 3 was sized for 66 to 69 models. The code now has 111. Estimate:
**9 to 12 weeks elapsed**, with Christmas, so the platform is live in
about **March 2027**. Wave 0 ends with a list of every model (yard data,
shared data, platform data) and a new size. The list is
[`MULTI_TENANCY_MODELS.md`](MULTI_TENANCY_MODELS.md): 87 of the 111
models get the key.

Not every model needs the key. For example, `marketing.ContactMessage`
is platform data. `pedigree.PedigreeHorse` is shared by the horses of
one yard today; wave 0 decides if a stallion's record is shared by all
yards or kept for each yard.

### 7.4 Onboarding in scope from the start

These were wave 4, at the end. They now run beside waves 1 to 3, in
their own apps, so that they do not conflict with the work on the
queries.

| Part | What it does | Start | Size |
|---|---|---|---|
| **Import tool** | Brings a yard's data in from Yardman, miStable or a spreadsheet (section 7.5) | After wave 0 | 2 to 3 weeks |
| **Setup checklist** | A list on the dashboard of what is left: business details and VAT, sites and fields, rates, horses and owners, Xero, staff. Support sees the same list (section 5.1). Built, 13 December 2026 (`core/setup_checklist.py`): it shows to a person who can change Settings while the yard is in its trial, and goes away when each step is done or when they hide it. | After wave 0 | 1 week |
| **Sample yard** | A demo organisation with made-up horses and owners: for trials, sales demos, Apple's reviewer and screenshots. Built, 13 December 2026 (below). | After wave 0 | 2 to 3 days |
| **Support login** | Section 5.4: a reason, at most 60 minutes, a banner, an audit record that the yard sees. Built, 13 December 2026 (below). | With wave 2 (memberships) | 1 week |
| **Move one yard** | Export one organisation's rows and files, and import them into a new organisation (section 5.5). Our own yard, and any temporary install, move onto the platform with it. | With wave 2 | 1 to 1.5 weeks |

Self-serve sign-up and Stripe Billing stay later: we set up the first
yards ourselves.

**New yard and sample yard: built, 13 December 2026**
(`organisations/new_yard.py`, `organisations/sample_yard.py`):

- Django admin, Organisations, **Add**: the yard's name, slug, status
  and its first Administrator's email. The yard gets its starting data
  and a business name. A new person gets an invitation email to set a
  password. A person of another yard keeps their sign-in, and gets the
  Administrator role in the new yard too.
- The same from the command line: `manage.py create_yard "Name"
  --admin-email ...` (it prints the invitation link).
- Starting data: the 8 roles, 12 service items and 18 work types that
  the migrations seed in a new install. Each yard gets its own copy, from
  `organisations/starting_data.json`. CI checks the file after the
  migrations of an empty database (`manage.py starting_data --check`),
  so a new seed migration cannot be forgotten.
- `manage.py create_sample_yard --admin-email ...`: a yard with made-up
  data (2 sites, a barn, 6 owners, 10 horses, rates, vaccinations,
  farrier visits). The person opens it with the yard switcher.

**Support login: built, 13 December 2026** (`organisations/support.py`):

- Only a superuser (Cgate staff, with two-step sign-in) can use it:
  account menu, **Support login**. A yard's people get "not found".
- Each use needs a reason (10 characters or more) and lasts at most 60
  minutes. A banner shows on each page, with **Close support login**.
- The yard's audit log shows "Cgate support opened this yard" (who, for
  how long, why) and "closed this yard" (closed, or the time ran out).
  Each change support makes has their name, as any change has.
- Support sees the yard as its Administrator, but invoices, costs,
  charges and Xero are view only, and the finance pages are hidden.
- It is kept in the session, not as a membership: when it ends, nothing
  is left that gives access to the yard.

### 7.5 The import tool

Goal: a yard that leaves its old system works in Cgate on the same day.

**Sources, first to last:**

1. **Yardman (Stable IT)**, the main incumbent. Its export format is not
   known yet; the owner is finding out. We need: a sample export (a few
   rows, made-up or with names removed), the list of files and columns,
   and whether it exports health records and balances.
2. Our own first import (`core/management/commands/load_csv_data.py`)
   read the columns `HorseName`, `CurrentOwnership`, `CurrentKeepStatus`
   and `Location`. Find out which system made those files: it can be the
   first preset.
3. miStable, and spreadsheets of any shape.

**What it brings in, in this order:**

1. Owners: name, email, phone, address.
2. Horses: name, sex, colour, date of birth, passport and microchip.
3. Who owns which horse, and the shares.
4. Sites, fields and stables.
5. Where each horse is now, and its rate (placements).
6. Health history: vaccinations, farrier, worming.
7. An opening balance for each owner. Old invoices stay in the old
   system and in Xero.

**The steps for the person:**

1. Upload one or more CSV or Excel files.
2. Choose the source. A preset (for example "Yardman") matches the
   columns. For a spreadsheet, the tool suggests a match for each column,
   and the person corrects it.
3. **Check.** A dry run shows what will be made, each row with a problem
   (no name, a date it cannot read, an owner twice), and records that are
   already in the yard. Nothing is saved.
4. **Import.** One batch, in one transaction.
5. **Undo.** Delete the whole batch in the first 14 days, while nothing
   (for example an invoice) is built on it.

**Reuse:** `core/csv_import.py` (reads UTF-8, Windows and Latin-1
files), the colour and owner rules in `load_csv_data.py`, and the
dry-run pattern of the import commands.

**Safety:** only Administrators. The uploaded file is personal data: it
is kept only until the batch is imported or undone, then deleted. Every
row is made for the current organisation from the first line of code.

**Built, 13 December 2026 (first part):**

- Owners, **Import owners** (`core/owner_import.py`), Administrators
  only: upload a CSV, check (new, already in the yard by name or email,
  twice on the file, a problem), import in one transaction, undo in the
  first 14 days (an owner with records by then is kept). It reads the
  usual column names of spreadsheets and of other systems ("Client
  Name", "Mobile", "Postcode" and more). The file is not kept: the
  checked rows wait in the session until Import or Cancel.
- Horses: the horse import that was there (Horses, Fill in records,
  Import a file: review, then Apply) now reads an **Owner** column. A
  new horse gets that owner of the yard (by name), and its place and
  rate when the file has them.
- Built, 17 December 2026: **Import from Yardman** (`core/yardman_import.py`,
  [YARDMAN_IMPORT_PLAN.md](YARDMAN_IMPORT_PLAN.md)). Upload the Yardman
  reports together: owners, horses, shares, locations, rates, current
  stays and a keep-history note on each horse. Check, correct, import,
  undo in 14 days.
- Still to do: placements
  for each row (each horse its own field and rate), health history, and
  opening balances.

**Later:** AI help for columns that no preset knows (CTO plan, item 7).

**Size:** 2 to 3 weeks for the tool with one preset, then 2 to 3 days for
each new preset.

### 7.6 Order of work

| When | Work |
|---|---|
| Now (week of 14 December) | Owner: name the reviewer, book the penetration test, enrol with Apple. Staging. Backups and a tested restore. The server part of the Google sign-in sheet (`TESTFLIGHT_PLAN.md`, step 2). |
| Wave 0 (about 2 weeks, with Christmas) | `Organisation` and `Membership`. The key on every yard model, filled with organisation 1. The context and the middleware. The fail-closed manager in the tests. **A CI test that fails when a new yard model has no key**, so the work stops growing at once. The list of models and the new size. Few other model changes in these weeks. |
| Waves 1 and 2, with wave 4 beside them (about 3 to 4 weeks) | Scope the queries, app by app, with RLS and the two-yard leak test from the start. The shared parts. Beside them: the import tool, the setup checklist, the sample yard, then support login and "move one yard". |
| Wave 3 (about 1 week) | The rest of the guards: a database user that cannot bypass RLS, with `ORGANISATION_RLS` on in production (staging first), and the leak test on every page. Remove wave 0's fall-backs to organisation 1 (`organisations/fields.py`). The steps for the platform owner: [MULTI_YARD_GO_LIVE.md](MULTI_YARD_GO_LIVE.md), part 5 (`MIGRATE_DATABASE_URL` for `migrate`; `migrate` reads all yards). |
| Wave 5 (2 to 3 weeks) | Rehearse the move on staging. Move our yard to the platform address. Use it for one week. The penetration test. Then the farm, through the import tool. |

Wave 0 in steps:

| Step | Work | Status |
|---|---|---|
| 1 | The `organisations` app: `Organisation`, `Membership`, organisation 1 (migration `0002`, its name from `BusinessSettings`), the context and the middleware, and the list of models in code with its CI test (`MULTI_TENANCY_MODELS.md`). No change to the existing tables. | Built, 10 December 2026 |
| 2 | The key on the 87 models (`organisations/fields.py`), one migration for each app. **Take a backup of production before this merges.** | Built, 11 December 2026 |
| 3 | The yard manager (`organisations/managers.py`), in warn mode. With a current yard it filters by it; with none it logs the place in the code once (`ORGANISATION_SCOPE=warn`). It found 55 places in forms that build a yard list at import: the wave 1 work list (`MULTI_TENANCY_MODELS.md`, section 5). | Built, 11 December 2026 |

Step 2 uses one migration for each app, not three (add, fill, make
required). Each migration adds the column with the database default 1:
PostgreSQL fills every existing row in the same step, without a rewrite
of the table. The default stays in the database for all of wave 0, so the
old code, which serves requests while the release migrates, can still add
rows. A rehearsal on PostgreSQL 16 with the browser tests' sample data
(786 rows in 34 tables): every row got organisation 1, the old code could
still add rows, and the migrations went back and forward again.

Organisation 1 is in every database: migration `0002` in production, and
a `post_migrate` handler after `migrate` and `flush` (a test database).
So no test base is needed for it.

Wave 1 in steps:

| Step | Work | Status |
|---|---|---|
| 1 | The yard manager reads the yard **when a query runs**, not when Python makes the queryset. This closes the 55 places of the work list (`MULTI_TENANCY_MODELS.md`, section 5) with no change to the forms, and a test checks the list of yard rows in every form. The save guard (section 2.2, part 6; `organisations/guards.py`). The body of a streaming response is made in the request's yard. | Built, 11 December 2026 |
| 2 | People: each list of people that a yard sees shows only the members of the current yard (`organisations/people.py`): Settings, Users and a person's page; the logins to choose for staff, riders and farriers; the vets of C-vet; who is told about an event. Each person belongs to a yard: everyone today is a member of organisation 1 (migration `0003`), and a new person is a member of the yard where they are made. A membership gives no access by itself; the role does. | Built, 11 December 2026 |
| 3 | Settings for each yard (moved forward from wave 2, part a). `BusinessSettings`, `XeroConnection` and `TrainingSettings` had one row for the whole install (id 1). Now each yard has its own row, with a database rule (`organisations/yard_settings.py`). With no current yard, the code reads organisation 1's row. Without this, a second yard cannot open most pages. `SiteSettings` waits for the unique rules (wave 2, part d). | Built, 11 December 2026 |
| 4 | App by app: raw SQL, history tables, saved values in the cache, reports and CSV exports, and what a yard sees of `AuditEvent` and `FailedTask`. A two-yard leak test: a person of yard B opens every page and sees none of yard A's rows. | Built, 11 December 2026 |
| 5 | Postgres RLS: a policy on each yard table, and the yard set at the start of each transaction. CI runs the tests with a database user that cannot bypass the policies. Production keeps its user until wave 3. | Built, 11 December 2026 |

Step 1 changes when the yard is read. Before, a queryset kept the yard of
the moment that Python made it; a form's list made at import had no yard,
and so no filter. Now each query reads the yard when it runs. So a query
must run while its yard is current: a queryset made inside
`organisation_context` and read after the block has no yard (in wave 3 it
is refused).

Step 4 found and closed these:

- **History lists.** The audit log (Settings, Audit), the deleted invoices
  of the reconciliation page, and the list of failed background tasks read
  tables with no yard manager. `organisations/history.py`
  (`for_current_yard`) filters them. The history of one row (a horse's
  changes) needs nothing: the yard manager found the row.
- **The cache.** The yard name in the sidebar had one cache key for the
  install. Now it has one key for each yard. The live numbers of the About
  page are always counted for organisation 1, whoever opens the page.
- **Raw SQL.** None reads yard rows (a health check, the schema check and
  the backup test only).
- **`AuditEvent` and `FailedTask` with no yard.** None today: the release
  that added the key filled organisation 1 into each old row. A row with
  no yard is not shown to any yard.

The leak test (`organisations/tests/test_leaks.py`) makes one row of each
yard model in yard A, with a marker word in each text field
(`organisations/testing.py`). An Administrator of yard B then opens each
page that the app names (about 390), with id 1 for each id. No page shows
the marker or fails. A control test opens the same pages as yard A's
Administrator: more than 100 show the marker. Reports and CSV exports are
pages, so the crawl opens them too. Pages that need a word or a date in
the address (not an id) are not opened yet.

Step 5 (`organisations/rls.py`):

- **The policy.** Each table with an `organisation` key (104 tables: the
  yard models, their history tables, `AuditEvent` and `FailedTask`) has
  RLS on and forced, so the table's owner is checked too. The policy
  `organisation_isolation` lets a statement read or write a row only when
  the row's yard is the current yard, or when the app reads all yards.
- **The yard for each statement.** The app puts
  `set_config('app.current_organisation', ...)` in front of each statement
  that reads or writes rows, in the same message to Postgres. The value
  ends with the statement's transaction. A value kept on the connection is
  not safe: the Supabase pooler gives each transaction to any client.
- **No current yard.** All yards, as the yard manager reads them in waves
  0 to 2. In `strict` mode (wave 3): no yard, so no row. A client that
  sets nothing (not the app) sees no row.
- **Off in production.** The setting `ORGANISATION_RLS` is off by default.
  CI's Postgres job turns it on and connects as `cgate_app`, a user that is
  not a superuser and cannot bypass RLS; a test fails if the user can.
  Wave 3 gives production a user like it and turns the setting on.
- **The many-to-many guard** now counts the linked rows that it finds in
  the row's own yard. Before, it looked for rows of another yard, which
  RLS hides.

Wave 2 in steps:

| Step | Work | Status |
|---|---|---|
| 1 | Unique rules for each yard (part d). 13 rules are unique for the whole install, so yard B cannot use a value that yard A has: invoice and credit note numbers, Xero ids, role, lot, venue and work type names, the site name of `SiteSettings`, one day note for each date, one locked month, the "dismissed" marks of the attention list, and the dedupe key of a notification. Each rule gets the yard. A CI test fails when a new unique rule on a yard model has no yard and no link to a yard row. Random keys (owner links, form tokens, Telegram codes, the horse `uid`) stay unique for the install: the code finds the row by the key before it knows the yard. The numbers themselves are already for each yard (`BusinessSettings`, wave 1 step 3). | Built, 13 December 2026 |
| 2 | Background tasks for each yard (part c). A task carries the yard of the code that queued it. Each scheduled task runs once for each yard in its trial or active, in that yard. A command takes `--organisation`. `FailedTask` and `ScheduledRun` record the yard. The nightly backup and the platform's own clean-up stay for the whole install. | Built, 13 December 2026 |
| 3 | Files for each yard (part b). A new file goes under `org/<id>/`. The files of today stay where they are; "move one yard" moves them. A signed link is made only for a row that the yard manager found. | Built, 13 December 2026 |
| 4 | Roles on `Membership` (part e). A person has one role in each yard. Access is read from the role in the current yard. `UserRole` is kept as a copy of the role in organisation 1 until wave 3; no code reads it. A superuser has access only through a role (decision 1). The starting roles and settings of a new yard (`organisations/new_yard.py`) move to the onboarding work, with the sample yard. | Built, 13 December 2026 |
| 5 | Choose the yard (part e). The middleware reads the yard from the person's session, from their memberships; a person in two yards gets a yard switcher. Settings, Users can add a person who already has an account. A page with no signed-in person (an owner's link, the Telegram webhook, a public page) gets its yard from the row it opens. | Built, 13 December 2026 |

Then, with wave 2: support login and "move one yard" (section 7.4).

Decisions for wave 2:

1. **A superuser** is counted as an Administrator of every yard today
   (`core.mfa.is_administrator`). Recommended: from step 4, a superuser
   has access only through a role in the yard, like everyone else.
   Platform staff use support login (with a reason, a time limit and an
   audit record) to open another yard.
2. **Notification choices** (`NotificationTopicPreference`): recommended
   one set for each person, the same at every yard. A choice for each
   yard can come later if a person asks for it.

Step 1: a model form does not check a unique rule that has a field not
on the form, and `organisation` is never on a form. So the forms of work
types, lots and venues use `UniqueInYardFormMixin`
(`organisations/forms.py`), which checks the name in the current yard
and shows the same message as before. A CI test finds each form that
needs it.

Step 2 (`organisations/background.py`, `core/jobs.py`,
`organisations/commands.py`):

- A task queued while a yard is current gets the `cgate_organisation`
  header (Celery's `before_task_publish`). The worker makes that yard
  current while the task runs.
- Beat queues one copy of a scheduled task, with no yard. That copy
  queues one copy for each yard in its trial or active, and does no
  work. Each yard's copy claims its own `ScheduledRun` (yard, task,
  day). A failure in one yard does not stop the others, and **Run
  again** runs that yard only. A suspended or closed yard gets no
  reminders and no invoices.
- 18 of the 21 scheduled tasks run for each yard. Data retention runs
  for each yard too: it writes an audit record in the owner's yard.
  3 run once for the whole platform, with no yard
  (`INSTALL_WIDE_TASKS`): the backup, the purge of Recently Deleted and
  of old task records, and the removal of old Contact page messages.
  Settings, Background Tasks shows these 3 as "Whole platform", with no
  status and no **Run again**: a yard does not see or run the
  platform's backup. The health check and the Django admin show them.
- 11 commands that read or make yard rows take `--organisation` (the
  yard's id or slug). With one yard, the option can be left out; with
  more than one, the command stops and asks for it. 8 commands are for
  the platform (`INSTALL_WIDE_COMMANDS`). A CI test fails when a new
  command is in neither list.
- Before wave 3 (`strict`): the 3 install-wide tasks read yard rows
  with no yard current. They need an explicit "all yards" context then.
  Done (13 December 2026): the purge runs inside `all_organisations()`
  and purges each row in its own yard. The backup reads no yard rows
  (pg_dump), and the enquiries are platform data.
  The backup's failure email goes to yard 1's business address; it
  should go to the platform's address.

Step 3 (`organisations/files.py`):

- The 13 file fields of yard models use `upload_to=YardPath('<folder>/')`.
  A new file goes to `org/<yard id>/<folder>/...`, for example
  `org/1/documents/2026/12/passport.pdf`. A CI test fails when a yard
  model gets a file field without it.
- A person's photo (`UserProfile`, the same at every yard) and C-vet's
  clinical files (kept for one practice) keep their own folders.
- The files of today keep their names. The media view still serves
  them by the rules of their folder. "Move one yard" moves them.
- The media view (`SERVE_MEDIA`, files on the server's disk) refuses a
  file in another yard's folder, for a superuser too, before it checks
  the folder's own rules. With S3, a signed link is made from a row
  that the yard manager found, so a yard gets no link to another yard's
  file.
- The migrations change the fields only in Django's record. They
  change no table.

Step 4 (`organisations/roles.py`, `core/permissions.py`):

- `Membership.role`: the person's role in that yard. The role must be
  a role of the same yard (`Membership.save` refuses another).
- `access_map`, `is_administrator`, Settings, Users, and the checks
  that keep one Administrator and one user manager read the role in
  the current yard. With no current yard (a command, a test), they read
  organisation 1, as every row is in waves 0 to 2.
- `set_role(user, role)` gives a role. It also writes `UserRole` for
  organisation 1, so the code of before this step still works if a
  deploy goes back. A `UserRole` row written directly (a test, an older
  script) is copied onto the membership.
- A superuser gets no access by itself. Migration `organisations 0004`
  copies each role onto its membership. A superuser with no role gets
  the Administrator role. If after that the yard has no active
  Administrator, each active superuser becomes one. A superuser with
  another role keeps it, and gets that role's access only.
- A superuser made later (`createsuperuser`) gets the Administrator
  role only if the yard has no active Administrator: a new install then
  has someone who can give the roles
  (`organisations.roles.make_first_administrator`).
- A superuser still needs two-step sign-in (the Django admin needs no
  role), and only an Administrator can change a superuser's account.
- The history of a person's role (the user page, the audit log) still
  reads `UserRole`, which gets a copy of each change. Step 5, which
  gives a person a role in a second yard, reads the membership history.
- `organisations/new_yard.py` moves to the onboarding work: the
  starting roles are made in 5 migrations today (core 0026 and 0053,
  staff 0002 and 0004, training 0003). The sample yard needs the same.

Step 5 (`organisations/middleware.py`, `organisations/context.py`):

- The yard of a request is the yard that the signed-in person chose
  (kept in their session) while they are a member of it. Else it is
  their first yard with a role, and that yard is kept in the session.
  A person with no membership, and a request with no signed-in person,
  have no yard.
- A person in two or more yards gets a yard switcher in the side menu
  (`organisations/views.py`, `switch_yard`). It changes only to a yard
  that the person is a member of.
- A page with no signed-in person finds its row in every yard
  (`all_organisations()`), then works in that row's yard
  (`use_yard_of`): the owner's update link, the unsubscribe link, the
  farrier's QR code page, the Telegram link code and an email bounce.
  `all_organisations()` is the reviewed way to read every yard: the
  manager and the database setting (RLS) let it through.
- Settings, Users, **Add user**: an email that already has a Cgate
  sign-in in another yard adds that person to this yard with the role.
  Their name, email and password stay theirs: they get no invitation
  and no password is set. No email tells them yet.
- A person who is also in another yard: this yard changes only their
  role, or removes them from this yard. Their name, email, password,
  two-step sign-in and active state are theirs. "Remove from this
  yard" keeps their sign-in for their other yard.
- Audit: an event is recorded in the current yard. An event with no
  current yard (a sign-in, a password reset) gets one copy in each yard
  of the person it is about, so row-level security applies to it. A
  person in no yard (Cgate staff) gets one row with no yard, for the
  platform only. The role history reads `UserRole` before migration
  `organisations 0004`, and the membership history after it.
- Two-step sign-in is needed by an Administrator of any yard.
- `start_audit_trail` (it runs on each deploy) now runs once for every
  yard. With 2 yards it would stop and ask for `--organisation`, and
  the deploy would stop.
- A suspended or closed yard is stopped (`organisations/middleware.py`,
  `paused_response`): its members see the "paused" page, its public links
  (owner updates, farrier QR code, Telegram) stop, and its tasks do not
  run. Support login still opens it. `Organisation.is_open`,
  `is_open_yard()`.
- Platform view (`organisations/overview.py`, `organisations/admin.py`):
  counts for each yard in 4 queries, the overview of one yard, the
  actions suspend, make active and send the invitation again. Sentry tag
  and PostHog group `organisation` (the id, never the name).
- Notes for later: the sign-in page, with no yard, shows organisation 1's
  name and logo. Suspend on a failed payment (Stripe) is not built.

### 7.7 What moves back

Pay-now links (board plan: January to February 2027), owner updates v1
(February to April) and racing light move back by about 2 months. The
board's first 90 days change. Set-up fees can still be charged.

### 7.8 Decisions

1. **Who reviews each wave?** (Decision 1 in section 6.) It now blocks
   wave 1.
2. **One address** for the platform, for example `app.c-gate.app`?
   Recommended for the app (decision 3 in section 6;
   `TESTFLIGHT_PLAN.md`, section 2.5).
3. **The penetration test:** book now?
4. **The next farm:** wait for the platform (about March 2027), or a
   temporary install now that moves in at go-live?
