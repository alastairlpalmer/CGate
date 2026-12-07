# Staff page and charge requests: a plan

Status: **Proposal. Nothing is built.** The decisions in section 1 are open.

**The request (7 December 2026):** "Would this app benefit from having a Staff page? Inside the Office section? I also think perhaps the Charges section should live in the Manage section? So each of Manage and Office have 3 sub-sections. The office would then approve the Charges that are put on by the yard users. So in a way we are creating the 3 tiers of user? Think about this idea. Critique it. Iterate a plan."

---

## 0. Summary

| Idea | Verdict | Why, in one line |
|---|---|---|
| A **Staff** page | **Yes. Start small.** Put it in **Manage**, not Office. | It is about who works on the yard and when. That is yard management. It also fills the Manage group, which is nearly empty today (fault R5). |
| **Hours and work days** on the Staff page (added 7 December 2026) | **Yes.** Phase S2, before the rota. | The law tells an employer to keep records of hours. Grooms often work long days, and live-in grooms are a known risk for the minimum wage. The app records time. It does not calculate pay. |
| Move **Charges** to Manage | **No.** Keep it in Office. | The Charges page is a money page: amounts, the yard's margin, invoiced or not, and Costs. Yard staff must not see the margin. |
| The Office **approves** charges from yard staff | **Yes**, as **charge requests**. | Today a person without Full on Charges cannot type a cost at all, so extras are not billed. A request lets them put the charge in, and the Office checks it. |
| **3 tiers** of user | **No new tier system.** Add 3 starter roles. | The role matrix already does this. The sidebar shows areas of work, not seniority. On a small yard, one person does all 3 jobs. |

**Result:** Manage and Office each get 3 links, as asked, with fewer changes:

| Group | Today | After |
|---|---|---|
| **Yard** | Horses, Locations, Health, Feed | No change |
| **Manage** | Training, Breeding | Training, Breeding, **Staff** |
| **Office** | Owners, Invoices, Charges | Owners, Invoices, Charges (with **To approve**) |

---

## 1. Decisions needed

| # | Question | Recommendation |
|---|---|---|
| 1 | Where does Staff go: Manage or Office? | **Manage.** See 3.4. Office is acceptable if the person who makes the rota is the office manager. |
| 2 | Charges: keep in Office, or move to Manage? | **Keep in Office.** See 3.1. |
| 3 | Who can approve a charge request? | **A role with Full on Charges.** This is the Office, and any yard manager that the yard trusts with money. |
| 4 | Must every charge be approved? | **No.** Only charges from a role without Full on Charges. A person with Full on Charges puts charges in directly, as today. |
| 5 | How many staff work across Somerford and Colgate? Do part-time or weekend staff work? | Needed to size the rota (phase S3). With fewer than 4 people, the rota can wait. |
| 6 | Who makes the rota today, and on what (paper, WhatsApp, a spreadsheet)? | Needed before phase S3. |
| 7 | Training's **Riders** list: join it to Staff? | **Yes, in phase S1.** One list of people, not two. See 6.5. |
| 8 | Hours: clock in and out on a phone, typed timesheets, or both? | **Both.** Staff with a login clock in. The manager types hours for staff without a login, and for a missed day. |
| 9 | Does any member of staff have an age under 18? | Needed for S2. The rules for young workers are stricter (6.2). |
| 10 | Do staff live on the yard, or do night checks or foaling watch? | Needed for S2. Time on call at the yard can count as working time. Night checks get their own kind of entry. |
| 11 | Which payroll software does the yard use? Xero Payroll? | Needed for the hours download (6.2). The app already connects to Xero for invoices. |

---

## 2. What the code does today

These facts drive the critique. Each was checked in the code on 7 December 2026.

| # | Fact | Where |
|---|---|---|
| F1 | **A cost needs Full on Charges.** A person without it gets no cost field on a farrier, vet, vaccination, worming or egg count record. A training price follows the same rule. | `health/views.py` `can_set_cost`; `training/views.py` `can_set_price` |
| F2 | **So a groom who records a farrier visit cannot bill it.** The Office must find the record later and add the cost. Nothing lists "records with no cost". Extras that are not billed are lost money. | — |
| F3 | **A charge has no "who made it".** `ExtraCharge` has no `created_by`, and the audit trail does not track charges. It tracks invoices, payments, owners, horses and roles. | `billing/models.py`; `core/audit.py` `TRACKED_MODELS` |
| F4 | **Every invoice is a draft first.** The Office page counts "Drafts to review". This is already one check on charges, but it comes once a month, for all charges together. | `invoicing/models.py` `Status.DRAFT` |
| F5 | **The farrier's visits already have a check.** The yard marks a finished visit as checked (`checked_at`, `checked_by`). After that, the farrier cannot change it. | `health/farrier_yard.py` `mark_checked` |
| F6 | **At least 12 queries read "not billed"** (`invoiced=False`): invoicing, the Office figures, the margin tool, owners, costs. | `invoicing/services.py`, `core/dashboard/money.py`, `billing/margin.py` and others |
| F7 | **The Charges page shows the yard's margin:** "cost £x" under the amount, and the **Add margin** tool. | `templates/billing/charge_list.html` |
| F8 | **Users and logins live in Settings → Users & Roles,** with the rules for two-step sign-in and "the last Administrator". | `core/views/users.py` |
| F9 | **Training has a Riders list:** a name and an optional login. It is a list of people who ride, not a list of staff. | `training/models.py` `Rider` |
| F10 | **An earlier decision (4 September 2026): "Tiers of user: one tier, keep it simple."** Also: "Operations and management are the same people." | `docs/DASHBOARD_REDESIGN_PLAN.md`, section 0 |
| F11 | **The market notes list "staff rota" as a thing the app does not do.** | `docs/market/uk-market-sizing.md` |

---

## 3. Critique

### 3.1 Move Charges to Manage: no

**For the move:**
- The yard side knows which extras were done: a rug change, extra hay, a clip.

**Against the move:**
- **The Charges page is a money page.** It shows amounts, invoiced or not, the yard's cost and its margin (F7). A groom or a yard manager must not see the margin.
- **Costs goes with Charges.** Today's Phase 2 put a **Charges | Costs** switch on one page. Costs is the yard's running costs and the farrier's pay. That is Office work. A move splits the switch that was built today.
- **The Office page needs Charges.** Its "Unbilled" figure and its Timeline read charges (`core/sections.py`).
- **A charge does not start on the Charges page.** Most charges start on a health record, a feed-out or a training session. Yard staff need a way to put a charge in **where they work**, not a page of all charges.

**Better:** keep the Charges page in Office. Give yard staff **Request a charge** where they work (section 5).

### 3.2 The Office approves charges: yes, as requests

**This is the strongest part of the idea.** Today the rule is all or nothing (F1): a person can bill, or a person cannot type a cost. A request adds a middle step: "I did this; please bill it."

**What it fixes:**
- **Lost extras (F2).** The groom puts the charge in at the time. The Office does not need to find it later.
- **Trust.** The yard does not need to give money access to every groom.
- **Errors found early.** The Office sees each request in the week it was made, not in a pile at the end of the month (F4).

**What can go wrong, and the answer:**

| Risk | Answer |
|---|---|
| A request waits and nobody approves it, so it is never billed. | It shows in the Office **Notifications**. A request older than 7 days is marked. The monthly invoice run says "4 charge requests for this month still wait". |
| A small yard: the same person makes and approves the charge (F10). | A person with Full on Charges does not make requests. Their charges go in directly, as today. Nothing changes for them. |
| The request changes 12 queries (F6), and one is missed. | **A request is a separate record, not a status on a charge.** Invoicing does not see it. On approval, the app makes the charge with the code it uses today. The 12 queries do not change. |
| The groom types a wrong price. | The request offers the **Services & Prices** list first. The price comes from the Office's list. A typed price is marked "not from the price list". |
| Two checks for farrier visits (F5) and requests. | One **To approve** list on the Charges page. It holds the charge requests and the farrier visits to check. |

### 3.3 Three tiers of user: no new system

**The idea behind it is correct:** there are 3 kinds of work on a yard: the daily care (Yard), the programmes and the people (Manage), and the money (Office).

**But the tiers are not a ladder.** The Office is not "above" the yard manager. They do different jobs. Approval is a check on money, not a sign of rank.

**And the sidebar is not an org chart.** On a small yard one person does all 3 jobs (F10). The groups must make sense to that person too. So:

- **The sidebar groups stay areas of work.**
- **Roles say what a person can open.** The role matrix (Settings → Users & Roles) already does this, area by area.
- **Add 3 starter roles** (section 7), so a yard does not build them from nothing.
- **Phase 4 of the section pages already does the rest:** a role that can open one section only opens on that section's page.

This keeps the 4 September decision ("one tier, keep it simple") true for yards that want it.

### 3.4 A Staff page: yes, but small first

**Is it helpful?** Yes, for the person who runs the yard. But a Staff page can mean 6 different things. Some are high value and small. Some are a full product of their own.

| Part | Value to the yard office | Size | Recommendation |
|---|---|---|---|
| **People list:** name, job, phone, sites, login or not | High. One place for every number. | S | **Phase S1** |
| **Emergency contacts** | High. Needed on the day of an accident. | S | **Phase S1** |
| **Certificates and expiry:** first aid, trailer licence, BHS stages | High. Insurers ask for them. They feed the existing reminders. | S–M | **Phase S1** |
| **Hours and work days:** clock in and out, typed hours, days worked, holiday and days off | High. See 3.5. | M–L | **Phase S2** |
| **Who is on, planned (the rota)** | High with 4 or more staff, or with part-time staff. Low with 2 or 3. | M | **Phase S3**, after decision 5 |
| **Hours for payroll** | Medium. | S | **Phase S2**, as a download. A push to Xero Payroll is later. |
| **Daily jobs** (feed, muck out, turn out) | — | L | **Not Staff.** This is Yard work. Turnout and Feed already exist. |
| **Pay, contracts, reviews, sickness reasons** | — | — | **Never.** An HR system does this. A sickness reason is health data (special category under UK GDPR). |

**Why Manage, not Office:**
- **The daily use is "who is on today",** which is yard management. The yard manager makes the rota, not the bookkeeper.
- **It fixes R5** (`SECTION_DASHBOARDS_PLAN.md`): Manage holds only Breeding when Training is off. With Staff, the Manage page is never nearly empty.
- **The Office can still see staff** with View on Staff (see the note on home pages in section 7).

**Staff is not Users & Roles.**
- Some staff have no login (a weekend helper).
- Some logins are not staff (the farrier, the vet, the accountant).
- So a Staff record can link to a login, and the Staff page shows "Login: Office role". **Logins and access stay in Settings** (F8), with their security rules.

### 3.5 Hours and work days: why they fit

**The line:** the app records **time** (when, where, how long). It does not record **pay** (rates, wages, contracts). The payroll software calculates the pay from the hours.

**Why it is worth it:**
- **The law asks for these records.** An employer must keep records that show the working time limits are met (Working Time Regulations 1998, regulation 9: kept for 2 years). Minimum wage records must be kept for at least 6 years if made on or after 1 April 2021 (HMRC).
- **Grooms are a known risk.** Long days, early starts, and live-in staff on a salary can go below the minimum wage for each hour. The hours are the evidence that the yard paid correctly.
- **Holiday for irregular hours.** For leave years that start on or after 1 April 2024, a worker with irregular hours builds up holiday at 12.07% of the hours worked in each pay period (GOV.UK). With the hours in the app, this is one sum.
- **It replaces paper.** Many yards keep hours on paper or in a WhatsApp chat.

**What it must not become:**
- **Not tracking.** No GPS, no photos at clock-in, no fingerprints. The ICO's guidance on monitoring workers (October 2023) asks employers to tell staff what is recorded and why, and to do an impact assessment (DPIA) for high-risk monitoring. A clock-in button with a site is low risk. Location tracking is not.
- **Not legal advice.** The app shows warnings (6.2). The yard decides. The numbers live in one table, so a change in the law is a change in one place.

---

## 4. The sidebar after the change

| Group | Links | Group page shows |
|---|---|---|
| **Yard** | Horses, Locations, Health (Farrier, Vet, Conditions), Feed | No change |
| **Manage** | Training, Breeding, **Staff** | Training, Breeding, and a **Staff** card: on today, certificates due |
| **Office** | Owners, Invoices, Charges | No change, plus a **To approve** figure |

- **Nav table** (`core/nav.py`): add `('staff', 'manage', ('/staff/',))`.
- **Section table** (`core/sections.py`): add `staff` to Manage's `features`, and a `staff` collector (certificates due).
- **Phone:** the More sheet's Manage part lists Staff.

---

## 5. Charge requests: the design

### 5.1 Who does what

| Role has | On a health record, feed-out or training session | On the Charges page |
|---|---|---|
| **Full on Charges** | Types a cost. The charge goes in. (Today.) | Sees all charges and **To approve**. Approves or refuses. |
| **Request charges** (new) | Types a cost, or picks a priced service. A **request** goes in. | Has no Charges page. Sees **My requests** on their section page. |
| Neither | No cost field. (Today.) | No Charges page. |

### 5.2 The model

- **New model `ChargeRequest`** (app `billing`): horse, suggested owner, charge type, date, description, amount, service item (optional), receipt photo, notes, the linked record (optional), `requested_by`, `requested_at`, status (**waiting**, **approved**, **refused**), `decided_by`, `decided_at`, reason, and the charge that was made.
- **On approval:**
  - With a linked health or training record: set the record's cost, then call `sync_record_charge`. This keeps one definition of "a record becomes a charge".
  - Without one: make the charge with the Charges form's save path.
  - The approver can change the amount or the owner first.
- **On refusal:** the requester sees the reason under **My requests**.
- **First, add `created_by` to `ExtraCharge`, and add charges to the audit trail** (F3). This is useful without requests too.

### 5.3 Access

- **New feature key `charge_requests`** in `core/features.py`: binary (Hidden or Full), group "Finance", label "Request charges", text "Put in a charge for the Office to approve. Shows only the person's own requests."
- **A person with Full on Charges never makes a request.** The cost goes in directly.
- **A requester sees only their own requests,** and never the margin.

### 5.4 The Office side

- **Charges page:** a **To approve** tab, with the count. It lists charge requests and farrier visits to check (F5).
- **Office page:** a **To approve** figure (`is-alert` when a request is older than 7 days).
- **Notifications:** a new attention collector `charge_request` in the Office section.
- **Invoice run:** before it makes drafts, it says how many requests in the period still wait.

---

## 6. The Staff page: the design

### 6.1 Phase S1: people and certificates

- **New app `staff`**, model `StaffMember`: name, job title, phone, email, sites, start date, active, photo (optional), login (optional, one-to-one to a user), notes.
- **Emergency contact:** name, phone, relationship. Encrypted, as the owners' contact details are (`core/encryption.py`).
- **`Certificate`:** staff member, type (first aid, trailer licence, BHS stage, other), number, expiry date, a file (optional).
- **Page `/staff/`:** the list (a card for each person on a phone), with sites, phone (tap to call) and certificate state. A person's page shows their details and certificates.
- **Reminders:** a certificate that expires in 30 days shows in Notifications, as a vaccination does.
- **Feature key `staff`:** Hidden, View, Full. View shows names, jobs, phones and certificate state. Full also shows emergency contacts and can edit.

### 6.2 Phase S2: hours and work days

**What a person records:**
- **`WorkSession`:** staff member, site, start, finish, break minutes, kind (**work**, **night check**), how it was made (**clocked** or **typed**), who typed it, notes. A night check or foaling watch is its own kind, because time on call at the yard can count as working time.
- **`DayMark`:** staff member, date, kind (**holiday**, **day off**, **absent**), all day or half day. No reason for an absence: a reason can be health data.
- **A work day** is a day with at least one session. The person's month shows each day as worked, holiday, day off or absent.

**How it gets in:**
- **Clock in on a phone.** A person whose login is linked to a staff record sees a **Start work** bar at the top of their home page (the Yard page for a groom). **Finish** asks for the break minutes, with the yard's usual break filled in. The site is the chosen site, and the person can change it.
- **Typed hours.** A person with Full on Staff types hours for staff without a login. Any person can type a day they forgot to clock. A typed entry is marked "typed".
- **No GPS, no photo, no fingerprint** (3.5).
- **Later, if wanted:** start work from the yard's QR code, as the farrier page does. It shows that the person was at the yard, without location tracking.

**The weekly check:**
- A person with Full on Staff checks each person's week and marks it **checked**, as the yard checks a farrier visit (F5).
- After the check, the week is locked. A change needs a reason. Every change stays in the audit trail: these records can be evidence.
- **Notifications:** "Hours to check: 3 weeks" and "Did Sam forget to finish? Started 06:30 yesterday."

**Warnings (show only, never block).** The numbers live in one table, `staff/rules.py`:

| Check | Age 18 or more | Age under 18 |
|---|---|---|
| Break in a day | 20 minutes when the day is more than 6 hours | 30 minutes when the day is more than 4.5 hours |
| Rest between 2 work days | 11 hours | 12 hours |
| Rest in each week | 24 hours in 7 days (or 48 hours in 14 days) | 48 hours in 7 days |
| Most hours | 48 a week, as an average over 17 weeks, unless the person opted out | 8 a day and 40 a week |

- **The staff record gets:** date of birth (optional, Full only; the app needs it only to know "under 18"), and the 48-hour opt-out (yes or no, with a date and an optional file of the signed form).

**Holiday:**
- **Regular hours:** the Office types the allowance for the year. The page counts the days used and the days left.
- **Irregular hours** (a box on the staff record): the page shows the holiday built up, at 12.07% of the hours worked in each pay period (leave years from 1 April 2024), with a link to the GOV.UK guidance. The Office decides. The app does not give legal advice.

**For payroll:**
- **Month view:** hours for each person, each day, with night checks apart, and a total.
- **Download:** a CSV for the payroll software or the accountant. No pay, no rates.
- **Later:** send the hours to Xero Payroll as timesheets, if the yard uses it (decision 11). The app connects to Xero today for invoices only, so this needs its own check of the Xero API and its permissions.

**Access:**
- **A person's own hours:** every person with a login linked to a staff record. No feature key is needed.
- **Feature key `staff_hours`** (Hidden, View, Full). View: see everyone's hours and download the month. Full: type, change and check hours. **It is not in a section's `features`,** so it does not change a role's home page (section 7). The Office gets an **Hours for payroll** link on its page with View.

### 6.3 Phase S3: who is on (the rota)

Do this only after decisions 5 and 6.

- **`Shift`:** staff member, date, site, part of day (all day, morning, afternoon). Holiday and days off come from S2's day marks.
- **Week view:** people down the side, days across the top. On a phone: one day at a time, as a list.
- **Copy last week**, so the rota is quick to make.
- **Yard page:** a figure "On today: 3" for the chosen site.
- **Planned and worked:** the week view shows the rota next to the hours from S2.

### 6.4 Later, if the yard asks

- "Recorded by" on the person's page: the health records, feed-outs and charge requests they put in.

### 6.5 Riders (training)

- A rider can be a member of staff, an owner or another person. So **Rider stays**, and gets an optional link to a `StaffMember`.
- **Add staff** offers "Also a rider". **Add rider** offers to pick a member of staff.
- A later change can join the two lists, if the yard finds two lists confusing.

### 6.6 Personal data

- **Staff are a new group of people whose data the app holds.** Add them to `docs/DATA_RETENTION.md`: how long to keep a leaver's record (the yard decides; common UK guidance is 6 years after the person leaves), and what to delete sooner (emergency contacts on the day they leave).
- **The data export and erase tools** (`core/gdpr.py`) cover staff.
- **Hours, day marks and the opt-out** are minimum wage and working time records. Keep them for at least 6 years (the longest rule, 3.5), then delete them.
- **No health data.** No sickness reasons, no medical notes.
- **Tell staff** what the app records and why, before S2 goes live. Write down the decision on an impact assessment (DPIA), as the ICO asks.

---

## 7. Starter roles

New yards get these as examples. A yard can change them, or delete them. Existing roles do not change.

| Role | Opens on | Can open |
|---|---|---|
| **Yard staff** | The Yard page (one section, Phase 4) | Horses (View), Locations (View), Health (Full), Feed (Full), Request charges |
| **Yard manager** | The main dashboard (Yard, Manage and Office) | All of Yard (Full), Training and Breeding (Full), Staff (Full), Owners (View), Request charges |
| **Office** | The Office page (one section) | Owners, Invoices, Charges, Costs, Finances overview (Full), Xero (Full) |
| **Administrator** | The main dashboard | Everything (today) |

- A yard that trusts its yard manager with money gives that role **Full on Charges**. Then there are no requests from that role.
- **`charge_requests` must not be in the Office section's `features`.** If it is, a groom with Request charges can see the Office group.
- **The Phase 4 home rule counts View too.** One View area in a second section sends the role to the main dashboard. Example: Office with Staff (View) or Horses (View) has 2 sections. So the starter roles leave those Hidden. A yard can add them, and accept the main dashboard as home.
- **A question for later:** should the home rule count only sections where the role has Full on an area? Then View on Staff does not move the Office off its page. This changes Phase 4, so it is not part of this plan.

---

## 8. Order of work

| Phase | What | Size | Needs |
|---|---|---|---|
| **C0** | `created_by` on charges; charges in the audit trail | S | — |
| **C1** | Charge requests: model, Request a charge on health records, feed-outs, training and the horse page, **My requests** | M | C0 |
| **C2** | The Office side: To approve tab (with farrier checks), figure, Notifications, warning in the invoice run | M | C1 |
| **S1** | Staff: people, emergency contacts, certificates, reminders, the Manage link and card | M | Decisions 1 and 7 |
| **R** | Starter roles (a data migration that adds them only when no role of that name exists) | S | C1, S1 |
| **S2** | Hours and work days: clock in and out, typed hours, day marks, the weekly check, warnings, holiday, the month download | M–L | S1; decisions 8 to 11; staff told (6.6) |
| **S3** | Who is on: shifts, week view, the Yard figure, planned next to worked | M | S2; decisions 5 and 6 |

**Recommended order:** C0, C1, C2, then S1, R, S2, and S3 last. Charge requests come first because they bring in money that is lost today. Staff S1 is next because it is small and safe. Hours (S2) come before the rota (S3), because the law asks for the hours, and a small yard may never need a rota.

---

## 9. Risks

- **Requests that wait for ever** are lost money in a new place. The Notifications item, the 7-day mark and the invoice-run warning are part of C2, not an extra.
- **The stylesheet limit** is 48,000 bytes (`core/tests/test_phone_speed.py`). The new pages reuse the existing classes: `.metric`, `.card`, `.section-header`, the list cards.
- **The week view on a phone** is hard at 390 px. The phone gets one day at a time.
- **Scope.** A rota grows into an HR product fast. Section 3.4 says what the Staff page never does.
- **Two lists of people** (Staff and Riders) can confuse. Section 6.5 links them first, and leaves a join for later.
- **Hours are evidence.** A wrong or lost record can count against the yard in a dispute. So: the weekly check, the lock after it, a reason for each later change, and the audit trail. A deleted session goes to Recently Deleted, and the history keeps it.
- **A forgotten Finish** gives a 20-hour day. The Notifications item asks the next morning, and the weekly check catches the rest.
- **The law changes.** The working time numbers and the 12.07% rate live in `staff/rules.py`, with the source and the date checked next to each one.
- **Staff can feel watched.** Clock-in with a site only, no location tracking, and staff told first (6.6).

---

## 10. Tests

- **C0:** a new charge records who made it; the audit trail shows a charge change.
- **C1:** a role with Request charges makes a request from each record type; a role with Full on Charges makes a charge, not a request; a requester sees only their own requests and no margin; invoicing does not bill a waiting request.
- **C2:** approve (with and without a change of amount), refuse (with a reason); approve with a linked record calls `sync_record_charge` once; the To approve count; the 7-day mark; the invoice-run warning.
- **S1:** each access level on the Staff page; emergency contacts are encrypted and hidden at View; a certificate due in 30 days shows in Notifications; the Manage page shows the Staff card; the nav marks Staff.
- **R:** the starter roles open on the right page; the migration does not change a role that exists.
- **S2:** clock in and finish; a typed day is marked "typed"; a person sees only their own hours without `staff_hours`; each warning in the table, for an adult and for a person under 18, at the limit and one minute over; the 17-week average with and without the opt-out; a checked week is locked and a change needs a reason; the 12.07% sum for an irregular-hours person; the month CSV has no pay; `staff_hours` does not change a role's home page.
- **S3:** the week view on a computer and one day at a time on a phone; copy last week; the Yard figure for the chosen site.
