# Owners and Staff: changes from the December 2026 feedback

The feedback asked for the Owners and Staff sections to be as lean and
easy to use as possible. This plan lists what changed, the choices made,
and what is next.

## Decisions

| Question | Decision |
| --- | --- |
| Basic financial analytics for trainers? | **Not now.** Left out of this work. |
| Owner portal, or emails? | **Emails.** A portal needs every owner on boarded first. Updates and invoices already go by email, so the emails were made to look much better instead. The owner pages that each update links to stay as they are. |
| "Send month to Xero" | **A real push to Xero Payroll**, as a second pull request. This one names the button "Send *month* to payroll": it marks the month as sent and keeps the CSV. |

## 1. Owners (PR 1)

- The four filter chips are now two:
  - **Owed to you** (was "Owes money" and "Overdue"): every owner with a
    balance, the overdue ones first. Money roles only.
  - **Need fixing** (was "Email not arriving" and "No email"): each row
    says why.
- Old links (`?show=owes`, `overdue`, `bounced`, `no-email`) still work.
- Balance hover text: "Owed to you, some overdue".

## 2. Emails (PR 1)

- A new shared frame for every email (`notifications/email/_base.html`):
  a cream page, a white card, a dark green header band with the yard's
  name, and the contact details under the card. Tables and inline styles,
  so it holds in Outlook and Gmail, and it fits a phone.
- A preheader line (the text a mail app shows under the subject) on
  invoices, overdue reminders, statements and owner updates.
- Invoice: the amount due and the pay button first, then the details.
- Owner update: each horse in its own card.
- Not done: the yard's logo in the header. The logo file is private, so
  it needs to be attached in the email, and that changes how an invoice
  PDF is attached. A follow-up if wanted.

## 3. Staff (PR 1)

Three tabs, in this order: **This week | Payroll | People**. The Staff
link in the sidebar opens This week.

1. **This week** (was Rota and Hours). The hours sheet: Name (with hourly
   or salary under it), Monday to Sunday. A switch on the page,
   **Hours worked | Rota plan**, opens the rota for the same week. A role
   with the rota and no hours gets the rota.
2. **Payroll** (was Month). One line for each person: Name, Pay (hourly or
   salary), Hours, Holiday, Sick (days marked A), Extras this month,
   Changes. The Office types the extras ("4 h overtime, £50 bonus") and
   selects **Save extras**. Changes are found by the app: a start, a leave,
   a change of hourly or salary, and days changed after the month was
   sent. The day-by-day grid was taken off: it is on This week and in the
   CSV.
3. **People**. Name, Job title, Joined, Phone, Pay, Certificates, Log in.
   Select a name for the details, as before.

### Data

- `StaffMember.pay_type`: Hourly, Salary or not given. Set in the person's
  hours settings (Staff hours and pay, Full).
- `MonthNote`: the extras of one person in one month. In the person's data
  export, deleted with the person, and deleted after the hours retention
  period.

## 4. Payroll data stays in Xero

The app holds no NI number, tax code, pay rate or bank details for staff,
and a test checks that the model has none. The forms and the Payroll page
say so.

## 5. Send the month to Xero Payroll

Built in the same pull request (a second commit). Off until
`XERO_PAYROLL_ENABLED=True`, because it needs one test on a real Xero
account first.

- **Connect.** With the setting on, Connect asks Xero for
  `payroll.employees.read payroll.timesheets payroll.settings.read` too
  (`XERO_PAYROLL_SCOPES`). A yard that connected before sees "Connect Xero
  again" on Payroll.
- **Setup** (Payroll, "Xero Payroll setup"): choose the pay item for the
  hours (usually "Ordinary hours"), and the Xero employee of each person
  paid hourly. A person with the same name in Xero is chosen already.
  Cgate keeps only the employee's id, name and pay calendar.
- **Send *month* to Xero**, when the month is over: for each person paid
  hourly, a line for each day with hours, in a **draft** timesheet for
  each of their Xero pay periods in the month. A period that started in
  the month before already has its timesheet: the days are added to it.
  Then the month is marked as sent. With a worker it runs in the
  background (about 5 seconds a person, for Xero's limit of 60 calls a
  minute).
- **Not sent:** salaried staff (Xero pays the salary; hours on a pay item
  for hours would add to it), people with no hourly or salary set, and
  holiday, days off and absences (leave is in Xero).
- **Again:** a month opened again and sent again takes away the lines that
  Cgate sent before, then sends the new ones. An approved timesheet is
  never changed: that person fails with "change it to draft in Xero".
- **Each line on Payroll** shows "In Xero: 132 h", or why it was not sent.
  "Mark as sent, without Xero" stays for a month done by hand.

### Before turning it on

1. In the Xero developer portal, check that the app may ask for the
   Payroll (UK) permissions.
2. On a yard with Xero Payroll, set `XERO_PAYROLL_ENABLED=True`, connect
   Xero again, do the setup, and send one month for one person. Check the
   draft timesheet in Xero, then delete it there.
