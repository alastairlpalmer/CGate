# Multi-yard go-live guide

This guide is for the platform owner. It tells you how to start using EquiTab
with more than one yard, and how to add the last database guard.

For the single-yard launch steps (backups, domain, email, hosting), use
[GO_LIVE_CHECKLIST.md](GO_LIVE_CHECKLIST.md). Do that first.

The technical plan is in [MULTI_TENANCY_PLAN.md](MULTI_TENANCY_PLAN.md).

---

## The parts, in order

| Part | What | Who does it | Time |
|---|---|---|---|
| 1 | Check the Railway settings | You | 10 min |
| 2 | Check your own account | You | 5 min |
| 3 | Add a yard | You | 5 min for each yard |
| 4 | Help a new yard start | You and the yard | 1 hour |
| 5 | Add the database guard (wave 3) | You, staging first | 2 hours |
| 6 | Before you sell to more yards | You | Some weeks |
| 7 | Track and manage each yard | You | 10 min each week |
| 8 | Apple's reviewer login (after part 5) | You | 20 min |

You can stop after each part. Each part leaves the app in a working state.

**What protects the yards now (parts 1 to 4):** the app adds the yard to
each database query. A person sees only the yards that they are a member
of. Part 5 adds a second guard in the database itself.

---

## Part 1. Check the Railway settings (10 min)

Do this on each Railway service: **web**, **worker** and **beat**.

- [ ] **`SITE_URL`** is your real address, for example
  `https://app.example.com`. Invitation links in emails use it. If it is
  not set, the app uses the first name in `ALLOWED_HOSTS`.
- [ ] Email works. Send yourself a password reset from the sign-in page.
  A new yard's Administrator gets an invitation by email.
- [ ] **`ORGANISATION_SCOPE`** is not set (the default is `warn`). Do not
  set `strict` yet. Part 5 tells you when.
- [ ] **`ORGANISATION_RLS`** is not set (the default is off). Part 5 tells
  you when.
- [ ] Optional: **`PLATFORM_SUPPORT_EMAIL`**, for example
  `support@example.com`. The "paused" page of a suspended yard shows it
  (part 7). Set it on the **web** service only.
- [ ] Optional, for the iPhone app: **`APPLE_TEAM_ID`** on the **web**
  service makes email links open the app. For notifications in the app,
  also **`APNS_KEY_ID`** and **`APNS_PRIVATE_KEY`**: set all three on the
  **web** and **worker** services (beat does not need them). How:
  [`ios-app/README.md`](../ios-app/README.md), "One time: the key for
  notifications" and "One time: email links". The key is a secret: never
  put it in GitHub, email or chat.

---

## Part 2. Check your own account (5 min)

- [ ] Your account is a **superuser**. You made it with `createsuperuser`.
- [ ] Your account has the **Administrator** role in your own yard
  (yard 1). The first superuser got it automatically.
  - A superuser now gets access **only** through a role in a yard. A new
    superuser in a yard that has an Administrator gets no role. Give them
    a role in **Settings → Users**.
- [ ] **Two-step sign-in** is on for your account. An Administrator of any
  yard must use it.
- [ ] You know the address of the Django admin. It is `ADMIN_URL` (the
  default is `/admin/`).

---

## Part 3. Add a yard (5 min for each yard)

Use one of the 2 methods.

### Method A: the Django admin (easiest)

1. Open the Django admin.
2. Go to **Organisations → Add organisation**.
3. Write the yard's **name**. The **slug** is made from the name if you
   leave it empty.
4. Set **Status** to **Trial**.
5. Tick **Racing** only for a racing yard (part 7, "Switch racing on or
   off"). Tick **Training** only for a yard that plans ridden work (part 7,
   "Switch Training on or off"). A new yard starts with both off.
6. Write the email, first name and last name of the yard's
   **first Administrator**.
7. Click **Save**.

What happens:

- The yard gets its starting data: 8 roles, 12 service items and 18 work
  types. This is the same data as a new install.
- The yard's business name is the yard's name.
- The Administrator gets an invitation email. They click the link and set a
  password.
- If the email fails, the admin page shows the link. Send it to the person
  yourself.
- If the email belongs to a person who is in another yard, that person
  keeps their password. They get the Administrator role in the new yard.

### Method B: the command line (Railway shell)

```bash
python manage.py create_yard "Hill Farm" --admin-email sam@hillfarm.example --admin-first-name Sam --admin-last-name Carter
```

The command prints the invitation link. Send it to the person.

### A sample yard, to show or to test

```bash
python manage.py create_sample_yard --admin-email you@example.com
```

It makes a yard called "Sample Yard" with 2 sites, 6 stables, 6 owners,
10 horses, rates, vaccinations and farrier visits. You get the
Administrator role in it.

### Change yard

A person who is in 2 or more yards sees a **yard switcher** in the side
menu. They choose the yard to work in.

### Yard status

- **Trial**: the dashboard shows the setup checklist. The yard works.
- **Active**: a paying yard. The yard works.
- **Suspended**: the yard stops. Its data is kept. Its people see a
  "paused" page (part 7).
- **Closed**: the yard left. The same as suspended, and the page says that
  the data is kept until the yard asks EquiTab to delete it. Nothing is
  deleted automatically. When the yard asks, make a backup, then delete it.

To change the status, see part 7, "Pause or start a yard".

---

## Part 4. Help a new yard start (1 hour)

### The setup checklist

The dashboard of a **trial** yard shows a checklist to an Administrator:
business details, locations, rates, owners, horses, placements, Xero and
staff. Each step shows a tick when it is done. The Administrator can hide
it.

### Import owners (a CSV file)

1. Go to **Owners → Import owners**. (Use a computer. The button is not on
   a phone screen.)
2. Choose a CSV file (2 MB and 2,000 rows or less). The first row has the
   column names. A **Name** column is necessary. The app also knows
   email, phone, address (in 1 or more columns), invoice email and account
   code, and the usual other names for them. Each other row is one owner.
3. Read the check page. It shows new owners, owners that are already in
   the yard, rows that are in the file 2 times, and rows with problems.
4. Click **Save**.
5. To undo an import, use **Undo** on the same page. You can undo for
   14 days. An owner who has records by then (a horse, a stay, an invoice)
   stays.

### Import horses

1. Go to **Horses → Fill in records → Import a file**.
2. Add an **Owner** column to the file. Write the owner's name exactly as
   it is in EquiTab. Import the owners first.
3. A horse with an owner, and with no placement, gets that owner as its
   owner.

### Support login (to see a yard's screens)

Use this when a yard asks for help.

1. In the side menu, click **Support login**. Only an active superuser
   sees it.
2. Choose the yard.
3. Write the reason (10 characters or more). The yard's audit log keeps it.
4. Choose the time (60 minutes or less).
5. You see the yard as its Administrator. Money records are **view only**.
   An amber banner shows on each page.
6. Click **End** in the banner when you finish. It also ends when the time
   runs out, or when you change yard.

---

## Part 5. Add the database guard (wave 3)

**Do this on staging first** ([`STAGING.md`](STAGING.md)). Do it in
production only after staging works for 1 week.

### Why

Now, the app adds the yard to each query. If one place in the code forgets
the yard, that query can read all yards. Wave 3 adds 2 more guards:

- **Row-level security** (`ORGANISATION_RLS`): the database itself refuses
  a row of another yard.
- **Strict mode** (`ORGANISATION_SCOPE=strict`): the app refuses a query
  with no yard, and does not read all yards.

### Step 5.1: read the warnings in the logs

1. In Railway, open the **web** service, then **Logs**.
2. Search for `No current organisation`. Each line names one place in
   the code, with one of 2 problems:
   - "a query on ... is not filtered by yard": the code reads with no yard.
   - "a new ... row ... goes to organisation 1": the code makes a row with
     no yard, and the row goes to your own yard.
3. Send the lines to your developer. Each place must be fixed before
   strict mode (step 5.8). Do the same for the **worker** and **beat**
   services.

No lines for 1 week of normal use: you are ready for step 5.8.

A line from a command that you ran yourself in the Railway shell (for
example `loaddata`) is not a problem for the pages.

### Step 5.2: make a backup

Make a backup and prove that you can restore it
([BACKUP_RESTORE.md](BACKUP_RESTORE.md)).

### Step 5.3: check the `postgres` user

In Supabase, open the **SQL editor**. Run:

```sql
select rolname, rolbypassrls from pg_roles where rolname = 'postgres';
```

Write down the value of `rolbypassrls` (`true` or `false`). You need it in
step 5.5.

### Step 5.4: make the app's database user

In the Supabase **SQL editor**, run this. Change the password to a long
random password, and keep it in your password manager.

```sql
create role cgate_app login password 'CHANGE-ME-TO-A-LONG-RANDOM-PASSWORD'
  nosuperuser nobypassrls nocreatedb nocreaterole;

grant usage on schema public to cgate_app;
grant select, insert, update, delete on all tables in schema public to cgate_app;
grant usage, select, update on all sequences in schema public to cgate_app;

-- Tables and sequences that later migrations make:
alter default privileges for role postgres in schema public
  grant select, insert, update, delete on tables to cgate_app;
alter default privileges for role postgres in schema public
  grant usage, select, update on sequences to cgate_app;
```

`cgate_app` cannot bypass row-level security, and it does not own the
tables. The tables stay with `postgres`.

### Step 5.5: a user for the backups

`pg_dump` (the nightly backup) must read every row of every yard.

Use the **Session pooler** (Supabase → **Connect** → **Session pooler**,
port `5432`). Do not use **Direct connection**: Railway has no route to it
([`GO_LIVE_CHECKLIST.md`](GO_LIVE_CHECKLIST.md), step 2.2). The pooler needs
the project in the user name: `postgres.<project-ref>`.

- If `rolbypassrls` was **true** in step 5.3: set **`BACKUP_DATABASE_URL`**
  to the session pooler address of the `postgres` user. If it is already
  set, do not change it.
- If it was **false**: make a backup user in the SQL editor, and set
  `BACKUP_DATABASE_URL` to the session pooler address with the user
  `cgate_backup.<project-ref>`.

  ```sql
  create role cgate_backup login password 'ANOTHER-LONG-RANDOM-PASSWORD' bypassrls;
  grant pg_read_all_data to cgate_backup;
  ```

  If Supabase refuses `bypassrls`, stop here and ask Supabase support.
  Do not turn on row-level security without a backup that works.

### Step 5.6: the new connection settings

1. In Supabase, open **Connect → Transaction pooler**. Copy the
   connection string.
2. Change the user name to **`cgate_app.<your-project-ref>`** and the
   password to the password from step 5.4. Keep the host, port and
   database name. This is the **app URL**.
3. The connection string that the app uses now (with `postgres`) is the
   **owner URL**.
4. In Railway, set these variables:

| Variable | web | worker | beat |
|---|---|---|---|
| `DATABASE_URL` | the app URL | the app URL | the app URL |
| `MIGRATE_DATABASE_URL` | the owner URL | not needed | not needed |
| `ORGANISATION_RLS` | `True` | `True` | `True` |

5. Deploy. On the web service, `migrate` runs first (with the owner URL).
   It makes the row-level security rules on each yard table.

`MIGRATE_DATABASE_URL` is used only by `migrate`. The web pages, the
worker, the beat and each other command use `DATABASE_URL`.

### Step 5.7: test

- [ ] Sign in. Open the dashboard, horses, owners, invoices and settings.
- [ ] Change yard (with 2 yards). Each yard shows only its own data.
- [ ] Start and end a support login.
- [ ] The next nightly backup works (or run `python manage.py backup`).
- [ ] Logs: no database errors.

### Step 5.8: strict mode (after 1 week with no warnings)

1. Set **`ORGANISATION_SCOPE=strict`** on web, worker and beat.
2. Deploy.
3. Test again (step 5.7).

In strict mode, the app refuses a query with no yard, and a new row with
no yard. The person sees an error page, and Sentry gets the error. It does
not show another yard's data.

`migrate` and the nightly clean-up read all yards also in strict mode, so a
data migration and the clean-up still work for every yard.

### To go back

- **From strict mode:** remove `ORGANISATION_SCOPE`. Deploy.
- **From row-level security:** set `DATABASE_URL` back to the owner URL.
  **Keep `ORGANISATION_RLS=True`.** The rules stay in the database after
  they are made. With the setting off, the app does not tell the database
  the yard, and a user that does not bypass row-level security sees no
  rows.

---

## Part 6. Before you sell to more yards

- [ ] A penetration test of the multi-yard parts: the yard switcher,
  support login, the public links (owner updates, unsubscribe, farrier QR
  code), the invitation links.
- [ ] A data processing agreement (DPA) and privacy terms for each yard.
  You process the data of their owners and staff.
- [ ] Part 5 is done in production.

---

## Part 7. Track and manage each yard

Everything is in the Django admin, **Organisations**. Only an active
superuser sees it. In the side menu of the app, click **All yards**.

### The list of yards

Each row is one yard. The columns:

| Column | What it shows |
|---|---|
| Status, Plan | Trial, active, suspended or closed. Filter on the right. |
| Racing | ✓ when racing is on for the yard. Filter on the right. |
| Training | ✓ when Training is on for the yard. Filter on the right. |
| People | The active people in the yard. |
| Signed in, 30 days | How many of them signed in in the last 30 days. |
| Last sign-in | The latest sign-in of a person in the yard, or "Never". |
| Horses | The active horses. |
| Owners | The owners that are not archived. |
| Invoices, 30 days | Invoices made in the last 30 days. |

**Each week, look for:**

- A trial yard with **Last sign-in: Never**. The Administrator did not
  start. Send the invitation again (below), or phone them.
- A yard with **Signed in, 30 days: 0**. The yard stopped using EquiTab.
- A yard with horses but **Invoices, 30 days: 0**. It does not invoice in
  EquiTab yet. Offer help.

### The page of a yard

Click the name of a yard. The **Overview** at the top shows:

- its status, plan and age (in days);
- the numbers from the list;
- the setup steps, with a ✓ for each step that is done;
- its people: name, email, role, last sign-in. "Invited, has not signed
  in yet" means that they did not open the invitation;
- the latest 10 account events (sign-ins, role changes, support logins);
- the failed background tasks of the yard, if there are some. Click the
  link to see them.

The buttons:

- **Support login to this yard**: opens the support login page with the
  yard chosen. Write the reason and start.
- **Its people**: the yard's memberships in the Django admin.
- **Status history**: who changed the status, the plan or racing, and when.

### Send the invitation again

1. In the list of yards, tick the yard.
2. In **Action**, choose **Send the invitation again**. Click **Go**.
3. Each person of the yard who has never signed in gets a new invitation
   email. People who signed in before get nothing.

### Switch racing on or off

Racing is racing colours on the owner page and door tags
(`docs/DOOR_TAGS_PLAN.md`). Only platform staff switch it, for one yard at
a time. The yard's own people cannot see or change the switch.

1. Click the name of the yard.
2. Tick or clear **Racing**. Click **Save**.
3. The history keeps who did it and when.

The yard's pages change at once. Its background messages (the daily
summary) can take up to 1 minute. Racing shows only while the server
switch `RACING_ENABLED` is also on (it is on by default). Off, no yard
sees racing.

Each yard that existed on 14 December 2026 has racing on. A new yard
starts with it off.

### Switch Training on or off

Training is the lot board, the planner, the training log and the Training
Overview (`docs/TRAINING_MODULE_PLAN.md`). Only platform staff switch it,
for one yard at a time, in the same way as racing:

1. Click the name of the yard.
2. Tick or clear **Training**. Click **Save**.
3. The history keeps who did it and when.

Training shows only while the server switch `TRAINING_ENABLED` is also on.
It is off by default: set `TRAINING_ENABLED=True` on the **web**, **worker** and
**beat** services first. Off, no yard sees Training, whatever its tick.

Organisation 1 (the first yard) has Training on. Every other yard, and a
new yard, starts with it off. So the server switch on shows Training in the
first yard only, until you tick it for another yard.

### Pause or start a yard

1. In the list of yards, tick the yard.
2. In **Action**, choose **Suspend** or **Make active**. Click **Go**.
3. The status history keeps who did it and when.

You can also change **Status** on the page of the yard. Use **Closed** for
a yard that left.

**What a suspended or closed yard does:**

- Its people see the "paused" page on each page of the app. The page
  shows no yard data. It gives `PLATFORM_SUPPORT_EMAIL`, if you set it.
  They can still sign out and change their password.
- A person who is also in an open yard works in the open yard. The paused
  page has a button for each of their open yards.
- Its owner update links and its farrier QR code stop (the page is not
  found).
- Its Telegram link saves nothing. It replies "Your yard is paused".
  `/stop` still works.
- Its background tasks (reminders, invoice emails) do not run.
- Its data is kept. Nothing is deleted.
- **Support login still opens it.** Use it to export data for the yard.

Make the yard active again, and everything works again at once.

### Errors and use for each yard

- **Sentry**: each error has the tag `organisation` (the yard's number).
  In Sentry, search `organisation:3` to see the errors of yard 3. An
  error during a support login also has the tag `support_login: yes`.
- **PostHog**: each event has `organisation_id`, and the yard is a PostHog
  **group** (`organisation`) with its status and plan. In PostHog, you
  can break down a chart by the group. No yard name is sent. Events during
  a support login have no yard: they are not the yard's own use. The
  privacy page says this.
- The yard's number is the **ID** in the address of the yard's page in
  the Django admin.

---

## Part 8. Apple's reviewer login (after part 5)

Apple reviews a TestFlight build before **external** testers (the staff
of another farm) can install it. The reviewer signs in to the **live**
platform with a login that you give in App Store Connect. Our own staff
are internal testers: they need no review, and no reviewer login.

### What the reviewer login can do

| Item | The rule |
|---|---|
| Yard | The **Sample Yard** only. It is a **demo yard**: all of its data is made up. |
| Role | **Yard manager** (the default). It is not Administrator, so it needs no two-step code (the reviewer cannot get one). It cannot open Users or Settings. It can only see owners and staff. It cannot open invoices or Xero. |
| Email | The email of a demo yard goes only to the yard's own people with a sign-in, and to `PLATFORM_SUPPORT_EMAIL`. If the reviewer types a real address (for example a new vet), that address gets nothing. The log says how many addresses were taken off. |
| Other yards | The command refuses until part 5 is done in production. Then the database itself refuses the rows of other yards. |

The command refuses an Administrator role, a role that opens Users or
Settings, and a role with full access to owners, staff, invoices or
Xero. It also refuses an email address of a person of another yard, and
of platform staff.

### Step 8.1: the Sample Yard on the live platform

If there is no Sample Yard on the live platform, open the Railway shell
of the **web** service and run:

```bash
python manage.py create_sample_yard --admin-email you@yourmail.example
```

A Sample Yard made before this change is not marked as a demo yard yet.
Add `--mark-demo` in step 8.2. (In the Django admin, the list of yards
has a **Demo yard** column. You cannot change it there: a click must not
stop the email of a real yard.)

### Step 8.2: make the login

1. Choose an email address that you can read, for example an alias on
   your own domain: `review@<your domain>`. A password reset goes there.
2. In the Railway shell of the **web** service, run:

   ```bash
   python manage.py setup_review_login --email review@yourdomain.example
   ```

   Use the **web** service: it uses the app's database user. The
   command checks that this user cannot bypass row-level security.
3. The command prints the email and a password **one time**. Put them in
   your password manager.

**If it refuses:** it says why, and changes nothing. Usually part 5 is
not done ("ORGANISATION_RLS is not True", "BYPASSRLS"), or the shell is
not the web service.

### Step 8.3: test the login yourself

1. Open a private window. Open the live address. Sign in with the
   reviewer login.
2. Check: you see the Sample Yard only. There is no yard switcher. There
   are no Users, Settings or Invoices pages.
3. Sign out.

### Step 8.4: put the login in App Store Connect

Before this step, set up Sign in with Apple (`APPLE_SIGN_IN.md`, part 3).
The app shows "Sign in with Google", so Apple wants "Sign in with Apple"
next to it (guideline 4.8). Without the variables, the app has no Apple
button.

1. Open App Store Connect, then **Apps → EquiTab → TestFlight**.
2. Open **Test Information** (in the menu on the left). Find **Beta App
   Review Information**. (Apple can change the names on this page.)
3. Fill in:
   - the contact: your name, phone and email;
   - **Sign-in required**: on;
   - **User name**: the reviewer email (step 8.2);
   - **Password**: the password (step 8.2);
   - **Review notes**: the text below.
4. Click **Save**.

Text for the review notes:

> EquiTab is the management app for a horse yard. This login opens a
> sample yard: every horse, owner and record in it is made up. Sign in
> with the email and password above (not with Google or Apple). Try Horses,
> Health and Locations. The login is a yard manager: it cannot add
> people or send invoices, and the sample yard sends no email to
> outside addresses. To delete an account: Account Security (in the
> menu), then Delete Your Account.

### Step 8.5: after the review

- Apple can review each new version again. Keep the login on while
  builds go to external testers.
- To turn it off (for example, no review for some months):

  ```bash
  python manage.py setup_review_login --email review@yourdomain.example --off
  ```

  To turn it on again: the same command without `--off`, with
  `--new-password`. Then put the new password in App Store Connect.
- Apple's reviewer can test **Delete Your Account** with this login. Then
  the login is gone. Run step 8.2 again (the same email works) and put
  the new password in App Store Connect.
- 5 wrong passwords lock the login for 30 minutes. To unlock it now:

  ```bash
  python manage.py axes_reset_username review@yourdomain.example
  ```

### The options

| Option | What it does |
|---|---|
| `--email` | The sign-in (needed). |
| `--new-password` | A new password. The old one stops. |
| `--off` | Turns the login off. Only for a person of demo yards only. |
| `--role` | Another role of the Sample Yard. Refused if it has too much access. |
| `--yard` | The demo yard (its ID or slug), when there is more than one. |
| `--mark-demo` | Marks the Sample Yard as a demo yard first. Never yard 1. |

### Email to test domains

Since this change, the live platform sends no email to a domain that is
kept for tests: `example.com`, `example.net`, `example.org`, and each
address that ends in `.example`, `.test`, `.invalid`, `.localhost` or
`.local`. Email to them cannot arrive. It only makes bounces, and
bounces count against our sender address. `EMAIL_TO_TEST_DOMAINS=True`
sends to them (a developer's machine does this, with `DEBUG`).

---

## What changed for the people of a yard

- A superuser gets access only through a role in a yard (part 2).
- "Whole platform" tasks (the backup, the audit trail start) run once for
  all yards.
- New uploads are in a folder for each yard (`org/<id>/`). Old uploads
  stay where they are.
- An account event with no yard (for example a sign-in) shows in the audit
  log of each yard of that person.
- A person who is in 2 yards: one yard can change only their role, or
  remove them from that yard. Their name, email and password are their own.

## What is not built yet

| Item | Why it is not built |
|---|---|
| Move one yard to another platform (export and import) | Your yard is already yard 1 on this platform. No yard needs to move. |
| Placements in the horse import (one for each row) | Not needed for the first yards. Add placements in the app. |
| Import of health history | Not needed for the first yards. |
| Opening balances for owners | Enter them as charges. |
| Sign-up by the yard itself, and Stripe billing of the yards | You add each yard (part 3). Owners can pay a yard's invoices through Stripe. |
| An email when a person is added to another yard | Tell the person yourself. |
| Automatic suspend when a payment fails | It needs Stripe. Suspend the yard yourself (part 7). |
| Automatic delete of the data of a closed yard | The data is kept until the yard asks. Then delete it yourself, after a backup. |
| The sign-in page shows the branding of each yard | It shows the branding of yard 1. |

## Merges for this work

| PR | What | Migration |
|---|---|---|
| Wave 2 step 5 | Choose the yard | None |
| Onboarding | New yard, sample yard, support login, setup checklist | `core 0087`, `core 0088` (additive) |
| Import | Import owners, owner column in the horse import | `core 0089` (a new table) |
| Go-live | This guide, `MIGRATE_DATABASE_URL`, `migrate` reads all yards | None |
| Platform | Part 7: the list of yards, the overview, suspend, Sentry and PostHog tags | None |
| Reviewer login | Part 8: demo yards, the email check, `setup_review_login` | `organisations 0007` (one new column) |
| Delete my account | Account Security → Delete Your Account (Apple 5.1.1(v)) | `core 0091` (a new choice only) |
| Sign in with Apple | `APPLE_SIGN_IN.md` (Apple 4.8) | `core 0092` (a new table and new choices) |

Make a backup before each merge that has a migration.
