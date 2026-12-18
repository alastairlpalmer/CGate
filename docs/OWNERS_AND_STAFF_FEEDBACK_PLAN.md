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

## 5. Next: send the month to Xero Payroll (PR 2)

- A new Xero permission for Payroll (UK): the yard reconnects Xero once.
- Match each person to their Xero employee (by name, with a choice to
  change it).
- Choose the pay item for ordinary hours in Settings.
- **Send *month* to Xero** makes a draft timesheet in Xero for each
  person, then marks the month as sent.
- Salaried staff: their hours go too (minimum wage evidence), but payroll
  pays the salary.
- It needs a test on a real Xero account before it goes live.
