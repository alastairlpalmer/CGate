# Staff page and charge requests: a plan

Status: **Agreed (7 December 2026). Phase C0 is built** (section 8). Every decision in section 1 is made. Decisions 5, 6, 11 and 12 wait for later phases.

**Revision 2 (7 December 2026):** the Office types the hours for the staff and records what they were paid. Staff do not clock in. Rules for staff under 18 are not needed for this. Night checks wait. The payroll software is not known yet. So:
- **The Staff page moves to Office** (decision 1 changed). The Office is its main user.
- **Hours become a week sheet that the Office fills in** (6.2). No clock-in, no weekly check by a second person.
- **Pay is recorded as a Staff/Wages yard cost,** linked to the person. The app does not calculate pay.

**The request (7 December 2026):** "Would this app benefit from having a Staff page? Inside the Office section? I also think perhaps the Charges section should live in the Manage section? So each of Manage and Office have 3 sub-sections. The office would then approve the Charges that are put on by the yard users. So in a way we are creating the 3 tiers of user? Think about this idea. Critique it. Iterate a plan."

---

## 0. Summary

| Idea | Verdict | Why, in one line |
|---|---|---|
| A **Staff** page | **Yes. Start small.** Put it in **Office** (revision 2). | The Office types the hours, records the pay and keeps the contact list. It is the main user. |
| **Hours and work days** on the Staff page | **Yes.** Phase S2, before the rota. | The law tells an employer to keep records of hours. The Office types them from the timesheets. The app records time and what was paid. It does not calculate pay. |
| Move **Charges** to Manage | **No.** Keep it in Office. | The Charges page is a money page: amounts, the yard's margin, invoiced or not, and Costs. Yard staff must not see the margin. |
| The Office **approves** charges from yard staff | **Yes**, as **charge requests**. | Today a person without Full on Charges cannot type a cost at all, so extras are not billed. A request lets them put the charge in, and the Office checks it. |
| **3 tiers** of user | **No new tier system.** Add 3 starter roles. | The role matrix already does this. The sidebar shows areas of work, not seniority. On a small yard, one person does all 3 jobs. |

**Result:**

| Group | Today | After |
|---|---|---|
| **Yard** | Horses, Locations, Health, Feed | No change |
| **Manage** | Training, Breeding | No change |
| **Office** | Owners, Invoices, Charges | Owners, Invoices, Charges (with **To approve**), **Staff** |

Office gets 4 links and Manage keeps 2. Yard has 4 already, so the groups do not need the same count. Manage stays the light page that decision 3 of `SECTION_DASHBOARDS_PLAN.md` asked for.

---

## 1. Decisions

| # | Question | Answer or recommendation | State |
|---|---|---|---|
| 1 | Where does Staff go: Manage or Office? | **Office.** The Office types the hours and records the pay (revision 2). See 3.4. | Answered 7 Dec |
| 2 | Charges: keep in Office, or move to Manage? | **Keep in Office.** See 3.1. | Answered 7 Dec |
| 3 | Who can approve a charge request? | **A role with Full on Charges.** This is the Office, and any yard manager that the yard trusts with money. | Answered 7 Dec |
| 4 | Must every charge be approved? | **No.** Only charges from a role without Full on Charges. A person with Full on Charges puts charges in directly, as today. | Answered 7 Dec |
| 5 | How many staff work across Somerford and Colgate? Do part-time or weekend staff work? | Needed to size the rota (phase S3). With fewer than 4 people, the rota can wait. | Answered 7 Dec: only for the rota. S3 built as designed on 7 Dec (the yard asked for the whole plan); the rota shows nothing until the yard puts a shift in. Check the answer with the yard before they use it. |
| 6 | Who makes the rota today, and on what (paper, WhatsApp, a spreadsheet)? | Needed before phase S3. | Answered 7 Dec: only for the rota, later. As decision 5. |
| 7 | Training's **Riders** list: join it to Staff? | **Yes, in phase S1.** One list of people, not two. See 6.5. | Answered 7 Dec |
| 8 | Hours: clock in on a phone, or typed? | **The Office types the hours** for the staff. No clock-in. | Answered 7 Dec |
| 9 | Does any member of staff have an age under 18? | **Not for this.** No rules for young workers in the app. | Answered 7 Dec |
| 10 | Night checks or foaling watch? | **Not now.** No kind of entry for them. A later change can add one. | Answered 7 Dec |
| 11 | Which payroll software does the yard use? | **Not known.** It can vary, so it needs discovery. Until then, the hours download is a plain CSV. | Answered 7 Dec; discovery to do |
| 12 | Show pay for each hour (paid ÷ hours) next to the minimum wage? | **Later, as an estimate only.** The real rules have offsets (for example, accommodation) and different rates by age. | Answered 7 Dec: later. |
| 13 | When the approver approves a request, who pays? | **The approver chooses:** bill the owner, or the yard pays (no charge to the owner). When the yard pays, the approver can add the amount to the yard's costs. | Asked by the yard 7 Dec; built in C2 |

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

**The idea behind it is correct:** there are 3 kinds of work on a yard: the daily care (Yard), the programmes (Manage), and the money and the staff records (Office).

**But the tiers are not a ladder.** The Office is not "above" the yard manager. They do different jobs. Approval is a check on money, not a sign of rank.

**And the sidebar is not an org chart.** On a small yard one person does all 3 jobs (F10). The groups must make sense to that person too. So:

- **The sidebar groups stay areas of work.**
- **Roles say what a person can open.** The role matrix (Settings → Users & Roles) already does this, area by area.
- **Add 3 starter roles** (section 7), so a yard does not build them from nothing.
- **Phase 4 of the section pages already does the rest:** a role that can open one section only opens on that section's page.

This keeps the 4 September decision ("one tier, keep it simple") true for yards that want it.

### 3.4 A Staff page: yes, but small first

**Is it helpful?** Yes, for the person who runs the yard. But a Staff page can mean many different things. Some are high value and small. Some are a full product of their own.

| Part | Value to the yard office | Size | Recommendation |
|---|---|---|---|
| **People list:** name, job, phone, sites, login or not | High. One place for every number. | S | **Phase S1** |
| **Emergency contacts** | High. Needed on the day of an accident. | S | **Phase S1** |
| **Certificates and expiry:** first aid, trailer licence, BHS stages | High. Insurers ask for them. They feed the existing reminders. | S–M | **Phase S1** |
| **Hours and work days:** the Office types each person's hours, holiday and days off | High. See 3.5. | M | **Phase S2** |
| **What was paid:** a Staff/Wages yard cost, linked to the person | High. Hours and pay together show what each hour cost. | S | **Phase S2** |
| **Who is on, planned (the rota)** | High with 4 or more staff, or with part-time staff. Low with 2 or 3. | M | **Phase S3**, after decision 5 |
| **Hours for payroll** | Medium. | S | **Phase S2**, as a CSV download. A push to the payroll software waits for discovery (decision 11). |
| **Daily jobs** (feed, muck out, turn out) | — | L | **Not Staff.** This is Yard work. Turnout and Feed already exist. |
| **Pay calculation** (tax, National Insurance, payslips), **contracts, reviews, sickness reasons** | — | — | **Never.** Payroll software and an HR system do this. A sickness reason is health data (special category under UK GDPR). |

**Why Office (revision 2):**
- **The Office is the main user.** It types the hours, records the pay and keeps the contact list (decision 8).
- **Pay is Office work.** Wages are already a yard cost (category **Staff/Wages**), and Costs is in Office.
- **The home page stays simple.** With Staff in Office, the Office role keeps the Office page as its home (section 7). With Staff in Manage, the Office role had 2 sections and lost it.
- **R5 stays as it is.** Manage holds only Breeding when Training is off. Decision 3 of `SECTION_DASHBOARDS_PLAN.md` already accepts a light Manage page.

**Staff is not Users & Roles.**
- Some staff have no login (a weekend helper).
- Some logins are not staff (the farrier, the vet, the accountant).
- So a Staff record can link to a login, and the Staff page shows "Login: Office role". **Logins and access stay in Settings** (F8), with their security rules.

### 3.5 Hours and work days: why they fit

**The line:** the app records **time** (how many hours, on which days) and **what was paid**. It does not **calculate** pay: no rates, no tax, no National Insurance, no payslips, no contracts. The payroll software or the accountant does that.

**Why it is worth it:**
- **The law asks for these records.** An employer must keep records that show the working time limits are met (Working Time Regulations 1998, regulation 9: kept for 2 years). Minimum wage records must be kept for at least 6 years if made on or after 1 April 2021 (HMRC).
- **Grooms are a known risk.** Long days, early starts, and live-in staff on a salary can go below the minimum wage for each hour. The hours are the evidence that the yard paid correctly.
- **Holiday for irregular hours.** For leave years that start on or after 1 April 2024, a worker with irregular hours builds up holiday at 12.07% of the hours worked in each pay period (GOV.UK). With the hours in the app, this is one sum.
- **One place.** Many yards keep hours on paper or in a WhatsApp chat. The Office types them in once, and the record stays.

**What it must not become:**
- **Not tracking.** No clock-in, no GPS, no photos, no fingerprints. The Office types the hours. The ICO's guidance on monitoring workers (October 2023) still asks employers to tell staff what is recorded and why.
- **Not legal advice.** The app shows warnings (6.2). The yard decides. The numbers live in one table, so a change in the law is a change in one place.

---

## 4. The sidebar after the change

| Group | Links | Group page shows |
|---|---|---|
| **Yard** | Horses, Locations, Health (Farrier, Vet, Conditions), Feed | No change |
| **Manage** | Training, Breeding | No change |
| **Office** | Owners, Invoices, Charges, **Staff** | Plus a **To approve** figure, and a **Staff** figure: hours to enter for last month, or certificates due |

- **Nav table** (`core/nav.py`): add `('staff', 'office', ('/staff/',))`.
- **Section table** (`core/sections.py`): add `staff` and `staff_hours` to Office's `features`, and a `staff` collector (certificates due, a month with no hours).
- **Phone:** the More sheet's Office part lists Staff.

---

## 5. Charge requests: the design

### 5.1 Who does what

| Role has | On a health record, feed-out or training session | On the Charges page |
|---|---|---|
| **Full on Charges** | Types a cost. The charge goes in. (Today.) | Sees all charges and **To approve**. Approves or refuses. |
| **Request charges** (new) | Types a cost, or picks a priced service. A **request** goes in. | Has no Charges page. Sees **My charge requests** in the account menu. |
| Neither | No cost field. (Today.) | No Charges page. |

### 5.2 The model

- **New model `ChargeRequest`** (app `billing`): horse, suggested owner, charge type, date, description, amount, service item (optional), receipt photo, notes, the linked record (optional), `requested_by`, `requested_at`, status (**waiting**, **approved**, **approved: the yard pays**, **refused**), `decided_by`, `decided_at`, reason (or the note when the yard pays), the charge that was made, and the yard cost that was made (decision 13).
- **On approval:**
  - With a linked health or training record: set the record's cost, then call `sync_record_charge`. This keeps one definition of "a record becomes a charge".
  - Without one: make the charge with the Charges form's save path.
  - The approver can change the amount or the owner first.
  - Or the approver chooses **The yard pays**: no charge is made (decision 13).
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
- **Feature key `staff`:** Hidden, View, Full. View shows names, jobs, phones and certificate state. Full also shows emergency contacts and can edit. It does not show hours or pay: those need `staff_hours` (6.2).

### 6.2 Phase S2: hours, work days and pay

**What the Office records:**
- **`WorkDay`:** staff member, date, hours (for example 7.5), site (optional), notes. One row for each person for each day worked. A split day (morning and evening feeds) is one total.
- **`DayMark`:** staff member, date, kind (**holiday**, **day off**, **absent**), all day or half day. No reason for an absence: a reason can be health data.
- **On the staff record:** the **usual week** (hours for each day, for example Monday to Friday 8, Saturday 4), **irregular hours** (yes or no), the holiday allowance for the year, and the 48-hour opt-out (yes or no, with a date and an optional file of the signed form).

**How the Office puts hours in:**
- **The week sheet:** people down the side, days across the top. Each cell holds the hours, or **H** (holiday), **O** (day off) or **A** (absent). Tab moves to the next cell.
- **Fill from the usual week:** a new week starts with each person's usual hours. The Office changes only what was different, then saves the week. Nothing is saved before that, so a week that nobody saved shows as "not entered", not as usual hours. A cell that differs from the usual week is marked, so a typing error is easy to see.
- **Copy last week**, for staff with no usual week.
- **On a phone:** one person's week at a time.

**Pay (what was paid):**
- The Office records each payment as a **yard cost** in the category that exists today, **Staff/Wages**, with a new optional link to the staff member.
- The **Office page's "Costs this month"** already counts it. No change there.
- **The person's page** shows each month: hours worked, days of holiday, and what was paid.
- **The app does not calculate pay.** No rates, no tax, no National Insurance, no payslips.

**The month lock:**
- The Office marks a month **sent to payroll**. After that, the month is locked.
- A change to a locked month needs a reason. Every change stays in the audit trail: these records can be evidence.
- No weekly check by a second person: the Office types the hours itself, so a check by the same person adds nothing.

**Warnings (show only, never block).** The numbers live in one table, `staff/rules.py`, with the source and the date checked:
- **More than 48 hours a week**, as an average over 17 weeks, for a person without an opt-out.
- **Fewer than 2 days off in 14 days.** The law asks for weekly rest of 24 hours in each 7 days, or 48 hours in each 14 days. With hours for each day, a day off is the nearest the app can check.
- **Not checked** (the app has no start and finish times): breaks in a day and rest between 2 days. **No rules for young workers** (decision 9).

**Holiday:**
- **Regular hours:** the page counts the days used and the days left from the allowance.
- **Irregular hours:** the page shows the holiday built up, at 12.07% of the hours worked in each pay period (leave years from 1 April 2024), with a link to the GOV.UK guidance. The Office decides. The app does not give legal advice.

**For payroll:**
- **Month view:** hours for each person, each day, and a total.
- **Download:** a plain CSV for the payroll software or the accountant.
- **Later:** a format for the yard's payroll software, after discovery (decision 11).

**Access:**
- **Feature key `staff_hours`** (Hidden, View, Full), label "Staff hours and pay". View: see the hours, the pay and the month view, and download. Full: type and change hours, link pay, and lock a month.
- **Kept apart from `staff`,** so a yard manager can see the phone list without the pay.
- Both keys are in the Office section, so they do not move the Office role off its home page.

### 6.3 Phase S3: who is on (the rota)

Do this only after decisions 5 and 6.

- **`Shift`:** staff member, date, site, part of day (all day, morning, afternoon). Holiday and days off come from S2's day marks.
- **Week view:** people down the side, days across the top. On a phone: one day at a time, as a list.
- **Copy last week**, so the rota is quick to make.
- **Yard page:** a figure "On today: 3" for the chosen site.
- **Planned and worked:** the week view shows the rota next to the hours from S2.
- **Fill from the rota:** when a rota exists, the week sheet of S2 can start from it, not only from the usual week.

### 6.4 Later, if the yard asks

- "Recorded by" on the person's page: the health records, feed-outs and charge requests they put in.

### 6.7 Phase S4 (on hold: discovery): their horses

Asked by the yard on 7 December: on many yards, each member of staff has the horses they look after and ride every day. Not every yard works this way.

**The yard's answers (7 December):**

1. **One link only.** No separate "Looks after" and "Rides".
2. **A groom's login does not change.** It opens on the same page as now. No "My horses" home page.
3. **No "Cover needed" yet.**

**On hold.** The yard will do more discovery first. Do not build S4 until the discovery is done and the scope below is agreed again.

**What S4 can be, from these answers:**

- **Link:** a person and a horse. A horse can have more than one person. A person can have many horses.
- **Nothing shows until the yard links a horse.** A yard that does not work this way sees no change.
- **Horse page:** the people for this horse. **Person's page:** their horses.
- **Who changes it:** Full on Horses (normally the yard manager).

**Later, only if the discovery asks for it:** two kinds of link; a "My horses" filter or home page; "Cover needed" with the rota (S3).

**Questions for the discovery:**

- Who decides which person has which horse? How often does it change?
- Does a horse have one person, or a team?
- Do part-time staff and working pupils have horses too?
- What does a person need to see for their horses each day (feed, turnout, exercise, health)?
- When a person is off, who does their horses? How do they find out today?
- Do owners need to know who looks after their horse?

### 6.5 Riders (training)

- A rider can be a member of staff, an owner or another person. So **Rider stays**, and gets an optional link to a `StaffMember`.
- **Add staff** offers "Also a rider". **Add rider** offers to pick a member of staff.
- A later change can join the two lists, if the yard finds two lists confusing.

### 6.6 Personal data

- **Staff are a new group of people whose data the app holds.** Add them to `docs/DATA_RETENTION.md`: how long to keep a leaver's record (the yard decides; common UK guidance is 6 years after the person leaves), and what to delete sooner (emergency contacts on the day they leave).
- **The data export and erase tools** (`core/gdpr.py`) cover staff.
- **Hours, day marks and the opt-out** are minimum wage and working time records. Keep them for at least 6 years (the longest rule, 3.5), then delete them.
- **No health data.** No sickness reasons, no medical notes.
- **Tell staff** what the app records about them and why, before S2 goes live. Hours and pay typed by the Office are normal employment records, not monitoring. Write that down, as the ICO asks.

---

## 7. Starter roles

New yards get these as examples. A yard can change them, or delete them. Existing roles do not change.

| Role | Opens on | Can open |
|---|---|---|
| **Yard staff** | The Yard page (one section, Phase 4) | Horses (View), Locations (View), Health (Full), Feed (Full), Request charges, Add horse notes and photos (30 December 2026: they delete only their own) |
| **Yard manager** | The main dashboard (Yard, Manage and Office) | All of Yard (Full), Training and Breeding (Full), Staff (View), Owners (View), Request charges |
| **Office** | The Office page (one section) | Owners, Invoices, Charges, Costs, Finances overview, Xero, Staff, Staff hours and pay (all Full) |
| **Administrator** | The main dashboard | Everything (today) |

- A yard that trusts its yard manager with money gives that role **Full on Charges**. Then there are no requests from that role.
- **`charge_requests` must not be in the Office section's `features`.** If it is, a groom with Request charges can see the Office group.
- **The Phase 4 home rule counts View too.** One View area in a second section sends the role to the main dashboard. With Staff in Office, the Office role has one section and keeps the Office page. If a yard gives the Office View on Horses, it opens on the main dashboard. That is the yard's choice.

---

## 8. Order of work

| Phase | What | Size | Needs |
|---|---|---|---|
| **C0** | `created_by` on charges; charges in the audit trail | S | — |
| **C1** | Charge requests: model, Request a charge on health records, feed-outs and the horse page, **My requests** (training: no, D11) | M | C0 |
| **C2** | The Office side: To approve tab (with farrier checks), figure, Notifications, warning in the invoice run; the feed gap | M | C1 |
| **S1** | Staff: people, emergency contacts, certificates, reminders, the Office link and figure | M | Decisions 1 and 7 |
| **R** | Starter roles (a data migration that adds them only when no role of that name exists) | S | C1, S1 |
| **S2** | Hours, work days and pay: the week sheet, the usual week, day marks, pay linked to Staff/Wages costs, the month lock, warnings, holiday, the CSV | M | S1; staff told (6.6) |
| **S3** | Who is on: shifts, week view, the Yard figure, planned next to worked | M | S2; decisions 5 and 6 |
| **S4** | Their horses (on hold for discovery, 6.7): one link between a person and a horse, on the horse page and the person's page | S | S1; the discovery in 6.7 |

**C0 built (7 December 2026):**
- `ExtraCharge.created_by`. `save` fills it on the first save from the signed-in person of the request (`core.audit.request_user`, the same source as the audit trail's "who"). So every way a charge is made records it, with no change to the 6 places that make charges. A charge that a scheduled task makes has no one.
- Charges are in the audit trail (`TRACKED_MODELS`, the **Charges** filter on the audit log). The "invoiced" mark that an invoice puts on its charges is a `QuerySet.update()`, so it is not in the history.
- The charge's edit page says "Added 3 Dec 2026 by Sam Jones" and has the **History** panel. The pop-up sheet does not.
- `start_audit_trail` now gives a starting copy to soft-deleted rows too (a charge in Recently Deleted).
- **Found while building:** the nightly purge deletes a charge for good, but its history copies stayed. `ExtraCharge.purge` now deletes the charge's history too (`docs/DATA_RETENTION.md`).
- Tests: `billing/test_charge_created_by.py`.

**C1 built (7 December 2026):**
- **Access:** the new feature **Request charges** (`charge_requests`, Hidden or Full, group Finance). It is Hidden for every role until someone gives it. It is not one of the Office section's features, so it does not change a person's home page.
- **Do not give Request charges to a role before C2 is built.** Until then, nobody can approve or refuse a request. (C2 is now built.)
- **The model:** `billing.ChargeRequest` (migration `billing/0027`). A database rule allows only one waiting request for each health record.
- **Health records** (vaccination, farrier, worming, worm egg count, vet visit). A requester sees the cost field, with the note "The Office checks this cost before it is billed."
  - The cost goes into a request. The record keeps a cost of 0, so no later save bills it.
  - An edit changes the waiting request. A cost of 0 withdraws it.
  - A record that already has a cost or a charge shows no cost field, as before.
- **Feed-outs:** when a requester recharges feed, each horse's share becomes a request, not a charge.
- **Request a charge:** a tile and a **Record** menu item on the horse page (in the pop-up), and a full page. The price list comes first.
- **My charge requests:** in the account menu (sidebar and phone), not on a section page, because a requester can work in any section. Each row shows the status, who decided, and the reason for a refusal.
- **Not in C1:**
  - Training. The price comes from the work type (D11).
  - The bulk health sheet. A requester gets no cost field there, as before.
  - The Office does not yet see a waiting request on the record. **C2 must close the request** when the Office types a cost on a record that has a waiting request.
  - The help articles. They come with C2, when the full flow works.
- **Found while building:** a person with Full on Feed and no access to Charges can recharge a feed-out, and that makes charges directly. C1 does not change this. It is a question for the yard. (Answered 7 December: close it. Done in C2.)
- Tests: `billing/test_charge_requests.py`.

**C2 built (7 December 2026):**
- **Approve** (`billing.charge_requests.approve`). The approver can change the amount and the owner first.
  - A request for a health record sets the record's cost and calls `sync_record_charge`, the one rule that turns a record into a charge.
  - A feed share or a request from the horse page makes the charge directly, with the feed-out link and the receipt.
  - Another owner than the request's pays all of it (`split_by_ownership` off), as **Bill To** does on the Charges form.
  - If the horse has no owner, or its health record was deleted, nothing changes and the request waits.
  - Two people who approve at the same time make one charge: the request row is locked.
- **The yard pays** (`absorb`, decision 13). In the Approve pop-up, **Who pays** has two choices: **Bill the owner** and **The yard pays**.
  - The yard pays: no charge is made, and the request needs no owner. A health record keeps its cost of 0.
  - **Add it to the yard's costs** (optional) makes a yard cost for the amount: the category comes from the charge type (vet, farrier and similar go to Professional Services), with the provider as the supplier. A feed share has no box, because its feed-out is a yard cost already.
  - An optional note goes to the requester. **My charge requests** shows "Approved: the yard pays" and the note.
- **Refuse** (`refuse`) needs a reason. The requester sees it in **My charge requests**.
- **The Office types a cost on a record that has a waiting request:** the record form says who asked for what. The cost bills the owner, and `sync_record_charge` closes the request as approved (`close_for_record`). So a request cannot bill a record twice.
- **Charges, To approve** (`charge_approvals`): the tab has the count. It lists the waiting requests (oldest first; red after 7 days; "Price list" or "Typed price") and the farrier visits to check. Approve and Refuse open in the pop-up.
- **Office page:** a **To approve** figure (requests and farrier visits). It shows only when something waits, as the Xero figure does: a figure that is always there squeezed the others on a laptop screen. It is `alert` when a request has waited more than 7 days.
- **Notifications:** one row, "N charge requests to approve", for Full on Charges only. Overdue after 7 days. Topic **Charge requests** (on the phone by default).
- **Invoice run:** the **Generate Monthly** page lists the requests that wait, by month. After the run, a warning says how many for that month still wait.
- **The feed gap is closed:** recharging a feed-out needs Full on Charges (charges) or Request charges (requests). Others get no recharge option, and the server ignores one that is posted.
- **Help:** Charges and invoices (request, approve, the invoice run), Users and roles (Request charges).
- Tests: `billing/test_charge_requests_c2.py`.

**S1 built (7 December 2026):**
- **New app `staff`.** `StaffMember`: name, job, phone, email, sites (the site names of the yard's locations; no box for a yard with one site), start date, the day they left, photo, login (one-to-one; logins and access stay in Settings), notes, and the emergency contact (name, phone, relationship), encrypted with `core.fields.EncryptedTextField`. The record history is kept (`HistoricalRecords`).
- **`Certificate`:** type (first aid, trailer licence, BHS stage, other), name, number, expiry date (empty: it does not expire), a copy (PDF or photo). A newer certificate of the same person, type and name replaces the old one (`staff/certificates.py`).
- **Pages:** `/staff/` (a table on a computer, a card for each person on a phone, with tap to call and the certificate state), the person's page, Add and Edit in the pop-up (the emergency contact is in the first part), certificates in the pop-up, the leavers list, and **Certificates to renew** (`?certificates=due`).
- **Feature `staff`** (group Manage, View or Full). View: names, jobs, phones, emails, certificate state. Full: also the emergency contact, the notes, the certificate numbers and copies; add, change, delete, download.
- **A leaver:** Edit, **Left on**. The person leaves the list, and the emergency contact is deleted from the row and from its history. **Left on** cannot be after today, and there is no box when you add a person.
- **Reminders:** attention kind `certificate`, 30 days before the expiry date (overdue after it), for current staff, for View on Staff. It is on the Office page, in Notifications (topic **Staff certificates**, on the phone by default), and can be switched off in Settings, Reminders. Full gets an **Update** button.
- **Office:** a **Staff** link in the sidebar's Office group and the phone's More sheet (`core/nav.py`: `('staff', 'office', ('/staff/',))`), `staff` in the Office section's features, and a **Staff certificates** figure that shows only when a certificate expired or is due. It counts the page's attention items: no extra query.
- **Riders (6.5):** `Rider.staff` (optional, one-to-one). **Add a person** offers **Also a rider** (Training on, Full on Training). **Add rider** offers the current staff who are not riders yet (only for View on Staff); an empty name takes the person's name, and the person's login when it is free.
- **Personal data (6.6):** `staff/gdpr.py`. **Download all data** (a ZIP: details, history, certificates with the copies, the photo), **Delete** (the person, the certificates and files, the history), and the weekly retention job deletes a leaver `STAFF_RETENTION_YEARS` (6) after the day they left. `docs/DATA_RETENTION.md` has the rows and the subject access steps.
- **Help:** a new **Staff** guide.
- Tests: `staff/tests.py`.
- **Not in S1:** "Recorded by" on the person's page (6.4), and a staff figure for hours (S2).

**R built (7 December 2026):**
- `staff/migrations/0002_starter_roles.py` adds **Yard staff**, **Yard manager** and **Office** with the access of section 7, each with a description. A role is added only when no role of that name exists (any letter case): the yard's own roles do not change. The access maps are literal, so the migration stays frozen when features are added later.
- **Staff hours and pay** is not in the Office role yet: the feature `staff_hours` comes with S2.
- The reverse removes only a starter role that is unchanged and that nobody holds.
- **Help:** Users and roles, **The starter roles**.
- Tests: `staff/test_starter_roles.py` (each role opens on its page: Yard, the main dashboard, Office; a role that exists is not changed; a second run adds nothing).

**S2 built (7 December 2026):**
- **Models** (`staff/models.py`, migration `staff/0003_hours`): `WorkDay` (person, date, hours; one a day; 0 to 24 hours), `DayMark` (holiday, day off, absent; all or half a day; no reason), `EnteredWeek` (the Office saved this person's week) and `MonthLock` (a month sent to payroll). On the person: the usual week, irregular hours, the holiday allowance, the leave year start, and the 48-hour opt-out with its date and an optional signed form. Hours and day marks keep their record history.
- **Not built:** the site and the notes on a `WorkDay` (6.2). The yard can ask for them later.
- **The week sheet** (`/staff/hours/`, `staff/hours.py`): a box for each person and day. Hours (7.5, 7,5 or 7:30), H, O, A, H/2, A/2, or hours with a half day ("4 H/2"). A week that nobody saved starts from the usual week and shows **Not entered**; nothing is saved before **Save the week**. A box that differs from the usual week is marked. **Copy last week**. On a phone, one person at a time (`?person=`). A wrong box saves nothing.
- **The month** (`/staff/hours/month/`): each person's hours on each day, the totals, holiday and absent days, and the weeks not entered. **Download CSV**: one line for each person and day (Name, Date, Hours, Day), no pay. **Mark as sent to payroll** (Full) locks the month; a change to it then needs a reason, kept in the record history (`history_change_reason`). **Open again** removes the lock.
- **Pay:** `YardCost.staff` (**Paid to**, migration `billing/0029_yard_cost_staff`), only for a Staff/Wages cost, and only in the form for Full on Staff hours and pay. Without it, a save keeps the link. The cost stays when the person is deleted. **Add a payment** on the person's page opens a new Staff/Wages cost for them.
- **The person's page:** **Hours and pay** (the last 6 months: hours, holiday, absent days, paid), the usual week, holiday (days left; or for irregular hours, 12.07% of the hours worked with the GOV.UK link), the 48-hour opt-out, the warnings, the payments, and **Settings** (pop-up). With Staff hours and no Staff: `/staff/<pk>/hours/`.
- **Warnings** (`staff/rules.py`, show only): more than 48 hours a week on average over 17 weeks without an opt-out; fewer than 2 days with no work in 14. Each number has its source and the date it was checked.
- **Access:** feature `staff_hours` ("Staff hours and pay", group Manage, View or Full), in the Office section. The **Staff** link shows for Staff or Staff hours; a People | Hours | Month switch on the pages. Migration `staff/0004_starter_roles_staff_hours` gives the starter **Office** role Full, and the other starter roles Hidden, only where the role is unchanged.
- **Office:** a **Staff hours** figure with last month's hours while that month is not sent to payroll (one query).
- **Personal data:** the ZIP export holds the hours, the hours settings, the opt-out form and the payments. **Delete** removes the hours and their history. The retention job deletes hours, day marks and saved weeks `STAFF_RECORDS_YEARS` (6) after the day. `docs/DATA_RETENTION.md` has the rows.
- **Help:** the **Staff** guide: Record the hours, The month for payroll, Warnings and holiday.
- Tests: `staff/test_hours.py`.
- **Before the yard uses it:** tell staff what the app records and why (6.6). The payroll format waits for discovery (decision 11); the CSV is plain.

**S3 built (7 December 2026):**
- **`Shift`** (`staff/models.py`, migration `staff/0005_shift`): person, date, part of the day (all day, morning, afternoon) and site (a site of the yard's locations; empty when the yard has one). One shift a person a day. Holiday, days off and absences are S2's day marks, and show in the rota as they are.
- **The rota** (`Staff → Rota`, `staff/rota.py`): people down the side, days across the top, a choice in each box. **Copy last week** fills the people with no shift this week from last week; nothing is saved before **Save the rota**. On a phone: the days of the week, then one day at a time (`?day=`). Only the boxes on the page are saved.
- **Planned and worked:** with Staff hours and pay, the hours worked (S2) show under each box.
- **Fill from the rota:** the week sheet of S2 offers **Start from the rota** when the week has shifts. A day on the rota gets the usual hours of that weekday (else the person's longest usual day), half of them for a morning or an afternoon; a person with no usual week gets empty boxes.
- **Yard page:** an **On today** figure for the chosen site (a shift with no site counts at every site), only in a week with a shift, for View on Staff. One query.
- **Access:** feature `staff`: View sees the rota, Full makes it. The Staff pages switch is People | Rota | Hours | Month.
- **Personal data:** the export holds `rota.csv`; the retention job deletes shifts `STAFF_ROTA_YEARS` (2) after the day: a plan, not a record.
- **Help:** the **Staff** guide, **The rota**.
- Tests: `staff/test_rota.py`.
- **Decisions 5 and 6** were not asked again: built as designed, as the yard asked for the whole plan. The rota shows nothing until the yard puts a shift in.

**Recommended order:** C0, C1, C2, then S1, R, S2, and S3 last. Charge requests come first because they bring in money that is lost today. Staff S1 is next because it is small and safe. Hours (S2) come before the rota (S3), because the law asks for the hours, and a small yard may never need a rota. The payroll discovery (decision 11) can run at the same time as S2: the CSV does not wait for it.

---

## 9. Risks

- **Requests that wait for ever** are lost money in a new place. The Notifications item, the 7-day mark and the invoice-run warning are part of C2, not an extra.
- **The stylesheet limit** is 48,000 bytes (`core/tests/test_phone_speed.py`). The new pages reuse the existing classes: `.metric`, `.card`, `.section-header`, the list cards.
- **The week view on a phone** is hard at 390 px. The phone gets one day at a time.
- **Scope.** A rota grows into an HR product fast. Section 3.4 says what the Staff page never does.
- **Two lists of people** (Staff and Riders) can confuse. Section 6.5 links them first, and leaves a join for later.
- **Hours are evidence.** A wrong or lost record can count against the yard in a dispute. So: the month lock, a reason for each later change, and the audit trail. A deleted day goes to Recently Deleted, and the history keeps it.
- **Typing errors.** Hours typed from paper can be wrong. The week sheet marks each cell that differs from the usual week, and the month view shows totals next to the usual month.
- **Wages are visible on the Costs page.** A person with View on Costs sees Staff/Wages costs today. With the link, they also see the person's name. If a yard wants wages hidden from a Costs viewer, that is a later change.
- **The law changes.** The working time numbers and the 12.07% rate live in `staff/rules.py`, with the source and the date checked next to each one.

---

## 10. Tests

- **C0:** a new charge records who made it; the audit trail shows a charge change.
- **C1:** a role with Request charges makes a request from each record type; a role with Full on Charges makes a charge, not a request; a requester sees only their own requests and no margin; invoicing does not bill a waiting request.
- **C2:** approve (with and without a change of amount), refuse (with a reason); approve with a linked record calls `sync_record_charge` once; the To approve count; the 7-day mark; the invoice-run warning.
- **S1:** each access level on the Staff page; emergency contacts are encrypted and hidden at View; a certificate due in 30 days shows in Notifications; the Office page shows the Staff figure; the nav marks Staff under Office; the Office role keeps the Office page as home.
- **R:** the starter roles open on the right page; the migration does not change a role that exists.
- **S2:** the week sheet fills from the usual week and marks each change; H, O and A save as day marks; copy last week; a Staff/Wages cost links to a person and shows on their page; a person with `staff` and no `staff_hours` sees no hours and no pay; the 48-hour average with and without the opt-out, at the limit and one hour over; fewer than 2 days off in 14 days; a locked month needs a reason for a change; the 12.07% sum for an irregular-hours person; the CSV holds hours only.
- **S3:** the week view on a computer and one day at a time on a phone; copy last week; the Yard figure for the chosen site; the week sheet fills from the rota.
