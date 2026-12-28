# Data retention

What EquiTab keeps, for how long, and how it is removed. Give this to the
solicitor writing the privacy policy: the policy must say the same thing.

The code that applies these rules is `horse_management/core/gdpr.py`,
`core/tasks.py`, `core/softdelete.py` and `marketing/tasks.py`. The periods
are settings, so a deployment can change them without a code change.

## Retention schedule

| Data | Kept for | Why | How it is removed |
|---|---|---|---|
| Owner name and postal address | Until 6 years after their newest invoice (`OWNER_RETENTION_YEARS`) | HMRC requires invoices, which show them, to be kept for six years | The weekly retention job replaces the name with "Former owner #N" and blanks the address, in the live row and in the record history. Only archived owners. |
| Owner email, phone, notes, account code | While the owner is a client. On request, sooner. | Needed to send invoices and reminders | **Erase** on the owner's page (archived owners). Also removed by the retention job. |
| Owner documents (passports, insurance) | While the owner is a client. On request, sooner. | Needed for the livery agreement | Deleted with their files by **Erase** and by the retention job. |
| Owner picture or logo (docs/OWNER_PICTURES.md) | While the owner is a client. On request, sooner. | Shows beside the owner's name | **Remove** in the picture form. Deleted with its file by **Erase**, by the retention job and when the owner is deleted. Not kept in the record history. In the export as `picture.jpg`. |
| An owner with no invoices | Until erased, or 6 years after archiving | Nothing needs to be kept | **Erase** removes everything at once. |
| Invoices, payments, charges | 6 years | HMRC | Kept. After 6 years they no longer name the owner (see first row). |
| Deleted charges, yard costs, documents | 30 days in Recently Deleted (`SOFT_DELETE_RETENTION_DAYS`) | Recover mistakes | Nightly purge, files included. |
| Voided payments | As invoices | Accounting record | Kept. |
| Record history (invoices, payments, charges, owners, roles, business settings) | As the record | Audit trail | Owner history is cleared with the owner (rows above). A charge's history is deleted with the charge when Recently Deleted purges it. |
| Sign-in and account events | 2 years (`AUDIT_EVENT_RETENTION_DAYS`) | Security investigation | Weekly retention job. |
| Messages from the public Contact page (`marketing.ContactMessage`: topic, name, email, phone, yard name, number of horses, message, the quote from the Pricing page, when it arrived, when it was emailed, handled or not) | 2 years after it arrives (`MARKETING_ENQUIRY_RETENTION_DAYS`, 730 days) | To answer the question and follow it up | A weekly job (`marketing.tasks.delete_old_enquiries`, Sunday) deletes it, handled or not. The copy emailed to `MARKETING_CONTACT_EMAIL`: by hand (see below). The IP address is not saved with the message: the rate limit keeps a count under a hash of it for one hour, in the cache. |
| Staff accounts | While employed | Access | Deactivate on leaving; delete when no longer needed. The person can also delete their own sign-in: **Account Security → Delete Your Account** (section "A person deletes their own sign-in"). |
| Staff page: a person's name, job, phone, email, sites, dates, photo, notes, login link, and the history of these (`staff.StaffMember`) | Until 6 years after the day they left (`STAFF_RETENTION_YEARS`) | Common UK guidance for employment records; a claim can come up to 6 years later | The weekly retention job deletes the person, their certificates and files, and the record history. **Delete** on the person's page does the same at once. |
| A member of staff's emergency contact (name, phone, relationship) | While the person works at the yard | Needed on the day of an accident | Encrypted in the database. Deleted, with its copies in the record history, when the Office enters the day the person left. |
| Staff certificates and their copies (first aid, trailer licence, BHS stages) | As the person's record | Insurers ask for them | Deleted with the person. **Delete** next to a certificate deletes it and its copy at once. |
| Staff hours, holiday, days off and absences, and the saved weeks (`staff.WorkDay`, `staff.DayMark`, `staff.EnteredWeek`), with their record history | 6 years after the day (`STAFF_RECORDS_YEARS`), or less when the person is deleted first | Minimum wage records made on or after 1 April 2021: at least 6 years (HMRC). Working time records: 2 years. The longer rule wins | The weekly retention job deletes them, with their history. They go with the person when the person is deleted. No reason for an absence is recorded: it can be health data. |
| A member of staff's usual week, holiday allowance and 48-hour opt-out (with the signed form) | As the person's record | Working time records | Deleted with the person. |
| Rota shifts (`staff.Shift`: the days a person is on the rota, the part of the day and the site) | 2 years after the day (`STAFF_ROTA_YEARS`) | A plan, not a record of hours: the hours are kept as above | The weekly retention job deletes them. They go with the person when the person is deleted. |
| The link from a Staff/Wages yard cost to a person ("Paid to") | As the yard cost | The yard's own accounts | The cost stays when the person is deleted; the link is cleared. |
| Linked Google account (Google's account ID, Google email, Workspace domain, date last used) | While the link exists | Sign in with Google | The user disconnects it on Account Security, or an administrator does on Settings → Users. Deleted with the staff account. No Google token is kept. |
| Linked Apple ID (Apple's ID for the person, date last used, Apple's refresh token, encrypted) | While the link exists | Sign in with Apple | The user disconnects it on Account Security, or an administrator does on Settings → Users. Deleted with the staff account. Each time, Apple is told to end the link (the token is used for that only). No name or email from Apple. |
| Farrier login (Farrier role) | While the farrier works for the yard | The farrier page | Remove the login from the provider (Settings → Service providers), then deactivate the user. The farrier's visits, prices and records stay, as the yard's farrier records. |
| Farrier notes and the yard's list for the farrier | As the horse record | Advice on the horse; the list is the yard's request | Kept with the horse. Deleted with the horse. |
| Farrier visits, lines and the farrier's prices | As invoices (6 years) | The lines are the source of owners' charges and of the yard's payment to the farrier | Kept. A line on a live invoice cannot be changed from the farrier page. |
| C-vet sync receipts (`SyncReceipt`): when a note arrived, how many tries, file sizes, what the phone said about itself (browser, storage). No note text. | Until an administrator deletes them | The measures of the phone test (`docs/C_VET_PLAN.md`, section 8) | Django admin (C-vet → Sync receipts). |
| C-vet test notes, with their photos and voice recordings (made while `CVET_TEST_MODE` is on) | Until the phone test ends | Test data only. Not a clinical record. | Django admin (C-vet → Practices → Delete the test notes of the selected practices). Files and change history go with them. |
| C-vet clinical notes, visits, items and prices charged, photos and voice recordings (`ClinicalNote`, `Visit`, `NoteLine`, `ClinicalFile`), with the notes' change history. Each note holds a copy of who paid: owner names and shares. | Set by the practice, not by the yard. None is written until `CVET_TEST_MODE` is turned off. | They are the practice's clinical records (`docs/C_VET_PLAN.md`, section 3) | Not by a yard screen. The practice decides. A deleted horse leaves the note in place, with the horse's name and numbers on it. |
| The practice's bills (`Bill`, `BillLine`): bill number, date, the yard's or an owner's name, horse names, items and amounts | As invoices: 6 years | HMRC. They are the practice's invoices. | Not by a yard screen. The practice decides. Test bills go with the test notes. |
| Yard records that C-vet makes when a visit is finished: vaccination records, vet visit records (item names, cost, recheck date), charges and one cost for each bill | As the yard's own records of the same kind (rows above) | They are the yard's records. Each one says "From C-vet" in its notes. | As the yard's other records. |
| The practice's price list (`PriceItem`) | While the practice uses C-vet | The vet's own prices. No personal data. | The vet hides a price in C-vet. |
| Practice, its logins and its link to the yard | While the practice works with the yard | Access to C-vet | An administrator ends the link or removes a login in the Django admin (C-vet → Practices). The history of who had access is kept. |
| Off-site backups | 7 daily, 4 weekly, 12 monthly | Disaster recovery | Age out under the backup retention (`core/backup/retention.py`). Erased data is gone from all backups within 12 months. |

## A subject access request

1. Open the owner's page.
2. **Personal Data → Download**. The ZIP holds every record about them,
   their earlier contact details and their documents.
3. Send it to them by a secure route. The download is recorded in the
   audit log (without their name).

### A member of staff

1. Open **Office → Staff**, then the person.
2. Select **Download all data about …** at the bottom of the page (Full
   on Staff, and View on Staff hours and pay). The ZIP holds their details, the earlier versions, their
   certificates with the copies, the photo, their hours, holiday and
   absences, their hours settings and the signed 48-hour opt-out, the
   days they were on the rota, and the payments linked to them.

## A request to be forgotten

1. Make sure nothing is owed and no horse is on the yard under them.
2. Archive the owner.
3. **Personal Data → Erase**.
   - With invoices: email, phone, notes, account code, the picture and documents go now,
     including earlier copies. Name and address stay on the invoices until
     the retention period ends, then go automatically. Tell the person this:
     UK GDPR article 17(3)(b) allows it.
   - Without invoices: everything goes now.
4. **Outside EquiTab, by hand:** delete or archive their contact in Xero,
   and delete emails to and from them in the yard's mailbox.

## A person deletes their own sign-in

Each person with a sign-in can delete it: **Account Security → Delete
Your Account**, in the iPhone app or on the website
(`core/account_deletion.py`). Apple asks for this in each app with
accounts (App Review Guideline 5.1.1(v)). The password, or a two-step
code, confirms it.

| What goes at once | What stays |
|---|---|
| The email address, the name and the password (the account row stays, as "Deleted person #N", with no personal data, so that the history of each record still has a "who") | The yard's own records: horses, health records, invoices, staff hours |
| Each membership of a yard, and the role | An owner, staff member, rider or farrier on the yard's file: the yard's details stay, without the link to the sign-in |
| Two-step sign-in, the Google link, the Apple ID link (Apple is told to end it, as Apple asks), the profile (phone, photo), the notifications and the push devices, the Telegram links (saved photos and notes stay) | The history of each record: it names "Deleted person #N" |
| Every session, and the failed sign-ins of the email address | |
| The email address in the account events of each yard: they name "Deleted person #N" | |

It is refused for:

- the only Administrator of an open yard: they give the role to another
  person first;
- platform staff (a superuser): another platform administrator removes
  the account in the Django admin;
- a member of a vet practice on C-vet: the practice removes them first.

Each yard gets the event "Account deleted by its owner" in its audit log.

**Not reached:** backups (12 months at most), emails already sent, Xero.
PostHog has the person's usage events under `user:<id>`, with no name,
unless `POSTHOG_SEND_USERNAMES` is on: then delete the person
`user:<id>` in PostHog by hand. The yard's own records about the person
(an owner's invoices, a staff member's hours) are the yard's: the person
asks the yard (the sections above).

## Who outside the yard sees personal data

| Recipient | What they see | What they never see | Where |
|---|---|---|---|
| The yard's farrier (Farrier role, `farrier_portal`) | Horse names, profile photos, field names, farrier due dates, their own visits and prices | Owners (names, contact details, what they owe), invoices, vet and health records, other farriers' data | `/farrier/` only. `core.middleware.ProviderPortalMiddleware` sends every other page back to `/farrier/`. Their summary email after a visit lists horses and prices, never owners. |
| The veterinary practice (Vet role, `cvet`, and a member of the practice) | While its link to the yard is open: the yard's name, horse names, microchip and passport numbers, field names, owner names, each co-owner's share, and vaccination due dates. Its own clinical notes. | Owner contact details, invoices, what an owner owes, the yard's health records, another practice's notes | `/c-vet/` only. `cvet.middleware.VetPortalMiddleware` sends every other page back to `/c-vet/`. |

A farrier login stays signed in for up to 30 days of no use
(`PROVIDER_SESSION_IDLE_AGE`), so the farrier does not type a password at
the yard. Every session still ends 30 days after sign-in
(`SESSION_ABSOLUTE_AGE`). The QR code on the yard door holds only the page
address. Scanning it, a farrier picks their name and is signed in with no
password (docs/FARRIER_PAGE_PLAN.md, section 15): anyone with the code can do
the same, so they could see horse names, photos and fields. Each such sign-in
is in the audit log.

Give the farrier a short written note before the first visit: what they
can see, that they must not share it, and that the yard can end the access
at any time (docs/FARRIER_PAGE_PLAN.md, section 9).

## What this does not reach

- **The company that reads passports** (the passport scan,
  `docs/PASSPORT_SCAN.md`), in yards that switched it on. It is Groq when the
  server has `GROQ_API_KEY`, or else Anthropic. Groq normally keeps nothing,
  but can keep a photo and its answer for up to 30 days to look into a fault
  or misuse; **Zero Data Retention** in the Groq console stops that. Anthropic
  can keep them for up to 30 days. Neither trains on them. EquiTab keeps the photo as a document of the horse, and no copy of
  the answer.
- **Xero.** A separate system with its own retention. Handle it by hand.
- **Emails already sent**, in the yard's mailbox and in the email provider's logs.
  This includes the copy of each Contact page message in the mailbox of
  `MARKETING_CONTACT_EMAIL`.
- **Backups**, until they age out (12 months at most).
- **Sentry and PostHog.** Sentry is set not to send personal data
  (`core/monitoring.py`). PostHog holds staff usage events, not owner data,
  and counts of visits and clicks on the public pages
  (`marketing/measurement.py`), with no id that lasts from page to page.
  PostHog's own retention applies to both.
