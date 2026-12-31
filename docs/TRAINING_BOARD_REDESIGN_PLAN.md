# Training board redesign — plan

**Status:** Built (section 9). Revision 2 of the plan. Training stays behind `TRAINING_ENABLED`. The owner accepted R1 to R8 as built (the recommended answers, section 6) on 2026-12-14.
**Date:** 2026-11-25.
**Parent plans:** [`TRAINING_MODULE_PLAN.md`](TRAINING_MODULE_PLAN.md) and [`TRAINING_DASHBOARD_PLAN.md`](TRAINING_DASHBOARD_PLAN.md). The principles in section 5 of the module plan do not change.
**Method:** the workflow of [open-claude-design](https://github.com/stefan1ne/open-claude-design): a brief, the brand tokens that exist, a first pass that is visible early, a five-point critique, then a revision (section 2).

---

## 1. The brief

The owner's priorities for the Training section, in the owner's order:

| # | Priority | In this plan |
|---|---|---|
| P1 | It is very easy to plan exercise for horses. | Section 5.1 |
| P2 | It is very easy to record exercise for horses. The records go on a profile page. | Sections 5.2 and 5.3 |
| P3 | It is easy to add notes about how a horse worked and how it is going. | Section 5.4 |
| P4 | It is easy to share information about the lots with the team. | Section 5.5 |

The result must be functional, easy to operate, and professional.

## 2. How the design repository was used

The repository is a design tool, with rules for an agent that designs. This plan uses its rules, not its code.

| Rule from the repository | How this plan uses it |
|---|---|
| Lock the brief before you draw (`discovery.ts`, rule 1). | Section 1. The questions the brief leaves open are in section 6, each with a recommended answer. |
| Use the brand that exists. Do not invent colours (`craft/color.md`). | Section 4. Every colour and font is a token from `tailwind.config.js`. No new colour. |
| A tool screen: "information density is the feature" (`discovery.ts`, A). | One line of facts for each horse. Numbers in tabular figures. No decoration. |
| Show a first pass early (`discovery.ts`, E). | `docs/training-redesign/wireframe-1.png`, made with the app's stylesheet. |
| Critique on five points, with evidence. Fix each weak point (`skills/critique`). | Section 7. |
| One accent, used with discipline (`craft/color.md`). | Saddle stays for the primary action and for attention only. The new **Done** button on a row is a secondary button. |
| Rules against generic design (`craft/anti-ai-slop.md`). | No gradients, no emoji icons, no card with a coloured left border, no invented figures. Sample text in the wireframe is yard language. |
| Typography rules (`craft/typography.md`). | No new type sizes. Capitals only where the app already uses its label style. |

## 3. Review: what is there now

The section has five tabs (Overview, Board, Lots, Log, Set up) and a Training card on the horse page. The rules are sound: one record table, only Done counts, a lot's change does not overwrite a horse's own change. The faults are in the steps a person must do.

Checked on 2026-11-25 with a sample yard (24 horses, 3 lots, 21 days of records), at 1280 and 375 wide.

| # | Fault | Priority |
|---|---|---|
| F1 | A plan shows one day at a time. To see or plan Thursday, you go to the next day and start its board. No page shows the week by lot. | P1 |
| F2 | To change one horse's work for a day, you open a form with 10 inputs. | P1 |
| F3 | A horse's row on the board cannot show an instruction ("sit in behind Quill"). The Notes input holds the result of the work, and the board does not show it. | P1, P4 |
| F4 | The board has no **Done** for one horse. A rider who comes back cannot tick one horse. Only **Mark lot done** (all horses) or the full form can do it. | P2 |
| F5 | The record form shows 10 inputs with equal weight. Notes is the last one. Status and Reason are drop-down lists. | P2, P3 |
| F6 | The horse page shows 14 days of work, with notes cut at 140 characters. The full history is the Log table, with notes cut at 80 characters. There is no training page for one horse. | P2 |
| F7 | There is no place for a note that is not about one piece of work ("Coming to hand. Aim for a run in 3 weeks."). | P3 |
| F8 | "How it went" is free text only. You cannot see quickly how a horse is going. | P3 |
| F9 | The Print and TV links are hidden on a phone, and small grey text on a computer. | P4 |
| F10 | You cannot send the lots to the team. Yards send the list as a message. | P4 |
| F11 | There is no note for the whole day ("Farrier here at 10:00"). | P4 |
| F12 | The printed sheet shows no instruction for a horse. | P4 |

What works well and stays: **Mark lot done** in one tap; the sticky lot header; **Reopen lot**; the workload facts; the 28-day strip; the Overview; the pop-up sheet for every form.

## 4. Design direction

- **Persona:** a systems designer. The board is a work list. Each horse is one row with two lines at most.
- **Tokens (from `tailwind.config.js`, no change):** background `parchment` #F5F2EA; cards white; text `charcoal` #2C2C2C; secondary text `sage` #56737A; structure `light-sage` #E4EAEB; brand `forest` #3D5A63; the one accent `saddle` #A0522D. Headings DM Sans, body Source Sans 3.
- **Accent rule:** saddle is for the main action of a screen (**Mark lot done**, **Save**) and for attention (Not confirmed, a "Poor" rating). Nothing else.
- **Words, not only colour** (principle 5.13): each status and each rating is a word.
- **Phone first** (principle 5.8): tap targets of 44 px or more; 6 or more horse rows on the first screen of a 375 × 667 phone.
- **One distinctive detail:** the second line of a board row reads like a line of a yard's work list. Before work: "Sam · Boots · Sit in behind Quill". After work: "Sam · Good · Strong to the line."

## 5. The changes

### 5.1 Plan (P1)

| # | Change | Fixes |
|---|---|---|
| A1 | **A Plan tab.** One page shows the week: the lots down the side, Monday to Sunday across. Each cell shows the lot's work, venue, number of horses and status for that day. A day with no board shows the usual work from the week plan, with a dashed border, and a **Start** button. A cell opens that lot on that day's board. With Full access, **Change** opens the lot's pop-up. Arrows go to the week before and after. On a phone the days are a list, one card for each day. No sideways scroll. | F1 |
| A2 | **A new input, Instruction,** on a record: what the horse must do. It shows on the board row, the printed sheet, the TV view and the shared text. "Copy the last board" does not copy it, because it is for one day. | F3 |
| A3 | **The record sheet has a plan layout.** For a planned record after today, the sheet shows Work, Rider and Instruction first. | F2 |
| A4 | **The board row shows the plan:** rider, the horse's own work, gear and the instruction, on the second line. | F3 |

### 5.2 Record (P2)

| # | Change | Fixes |
|---|---|---|
| B1 | **Done on each row.** A planned row dated today or earlier has a **Done** button: one tap. The **⋯** menu of a Done row has **Undo done**. | F4 |
| B2 | **Did not work** moves into the **⋯** menu (tap it to see the reasons) and into the record sheet. The row has space for **Done**, and the rule is one for every screen width. | F4 |
| B3 | **The lot header counts:** "2 of 7 done" when a horse is done or did not work and the lot is open. | F4 |
| B4 | **The record sheet shows the answer first.** Status is three buttons (Planned, Done, Did not work). The reasons are buttons. Then **How it went**, then **Notes**. Work, date, rider, venue, minutes, effort and gear are under **Work details**, with their values in the heading so nothing is hidden. A new record still starts with Horse, Work and Date. | F5 |

### 5.3 The training profile (P2)

A new page for each horse: `/training/horse/<id>/`. Everyone with View on Training can open it.

| Block | Content |
|---|---|
| Header | Name (a link to the horse page), status and since, lot, usual rider and gear. Buttons: **Record training** (main), **Add note**, **Change** (status). |
| Facts | One card, four figures: days worked in the last 7, fast work in the last 7, last work, last fast work. The workload facts ("No work for 4 days") show as now. |
| Last 8 weeks | A calendar: one row for each week, Monday to Sunday, the same letter squares as the 28-day strip. |
| Coming up | Planned work after today, with the instruction. |
| Work and notes | Every record and every note, newest first, 30 to a page. Notes show in full. Filters: All, Notes only, Did not work. |

Links to it: the horse page's Training card (**Training profile** replaces "See all records"), the board's **⋯** menu, and the horse names on the Overview, Lots and Log.

### 5.4 Notes (P3)

| # | Change | Fixes |
|---|---|---|
| C1 | **How it went:** Good, OK or Poor on a Done record. Optional. It shows as a word on the board row, the profile and the Log, and it is in the CSV. | F8 |
| C2 | **Notes show where people look.** The board row shows the start of the note. The profile shows all of it. | F6 |
| C3 | **A note about the horse**, not about one piece of work: a date and text, with who wrote it. **Add note** is on the profile and in the board's **⋯** menu. The newest note shows on the horse page's Training card. | F7 |

### 5.5 Share (P4)

| # | Change | Fixes |
|---|---|---|
| D1 | **Share** on the board, on every screen size. It makes the day's lots as plain text. On a phone it opens the share sheet (WhatsApp, Messages, Mail). On a computer it copies the text. The same menu has **Print** and **TV view**. | F9, F10 |
| D2 | **Share this lot** at the foot of each lot: the same, for one lot. | F10 |
| D3 | **A note for the day**, at the top of the board. It is on the printed sheet, the TV view, the shared text, the Plan tab and the Overview. | F11 |
| D4 | The printed sheet and the TV view show each horse's instruction. | F12 |

Example of the shared text:

```
Lots, Wed 25 Nov
Farrier here at 10:00. Gallop closed after 2nd lot.

2nd lot, 09:00. Canter, Woodchip gallop
2 canters, steady. Trot back.
1. Marlow - Jo
2. Pennant - Sam (Boots). Sit in behind Quill
3. Quill - Sam. Walk and trot. Easy day after Sunday
Not going out: Osprey (shoe off or farrier)
```

### 5.6 Data

One migration, `training/migrations/0011_board_redesign.py`. No older migration changes.

| Model | Change |
|---|---|
| `Activity` | `rating` (1 Poor, 2 OK, 3 Good; empty allowed; only on Done). `instructions` (text, 200 characters at most). Both have history. |
| `TrainingNote` (new) | `horse`, `date`, `text`, `created_by`, `created_at`, `updated_at`. A note is not training work, so principle 5.1 (one record table) holds. It follows `FarrierNote` and `FoalNote`. |
| `DayNote` (new) | `date` (one for each date), `text`, `updated_by`, `updated_at`. Empty text deletes it. |

## 6. Decisions for the owner

The owner accepted the recommended answers, as built, on 2026-12-14.

| # | Question | Recommended, and used | Why |
|---|---|---|---|
| R1 | The words for "How it went"? | **Good, OK, Poor.** Three, optional. | Short words fit a phone row. More levels make people stop and think. |
| R2 | Is Instruction separate from Notes? | **Yes.** | The trainer writes the instruction before work. The rider writes the note after. One box would make the rider delete the instruction. |
| R3 | Does **Did not work** stay on the row? | **No. It moves to the ⋯ menu and the sheet.** | A phone row has space for one button. **Done** is the more usual tap for one horse. The other way: keep both on a computer only. |
| R4 | Where does the week plan go? | **A Plan tab.** No week strip on the board. | See the critique (section 7): a strip cost 44 px above every board on a phone. |
| R5 | How does Share send? | **As text, with the phone's share sheet.** No message inside the app. | Yards use group messages now. Text works in every app. In-app messages to riders can come later. |
| R6 | Who can add a note? | **Full on Training.** View reads. | The same rule as records. |
| R7 | Is the profile a Training page or a tab on the horse page? | **A Training page**, linked from the horse page. | The horse page must stay short (the horse page review). Training people stay in Training. |
| R8 | Does a "Poor" rating make an attention item? | **No.** It shows in the attention colour, and that is all. | Principle 5.9: facts, not advice. This can change after the yard uses it. |

## 7. Critique of the first pass, and revision 2

The first pass is `docs/training-redesign/wireframe-1.png`. Scores are out of 10, with the evidence.

| Point | Score | Evidence | Fix in revision 2 |
|---|---|---|---|
| Direction held | 7 | Frame 1 has a row of four equal buttons (Share, Print, TV view, Week). The ratings use a new pill style, a fourth kind of badge. | One **Share** button with a menu. The rating is a word in the row's line, not a pill. |
| Hierarchy | 6 | Frame 1: five blocks sit above the first horse (date, week strip, buttons, day note, lot header). The first horse row starts at 430 of 667 px. This breaks principle 5.8. Frame 3: four fact cards of equal weight use 130 px. | Remove the week strip. The Plan tab does that job (R4). The facts go in one card. |
| Detail | 6 | The lot header wraps to four lines at 375 wide. "Not conf." is an abbreviation. Each history row uses three lines, and a Done badge on every row is noise. | The header's second line cuts with "…". No abbreviations. A history row uses two lines; a badge shows only for Planned and Did not work. |
| Function | 7 | One tap marks a horse done. The sheet asks status, how it went and notes first. But the first pass had no Undo for a single Done, and the plan layout of the sheet was not drawn. | **Undo done** in the ⋯ menu. Three sheet layouts: new, record, plan. |
| Restraint | 6 | Two week tools (a strip and a grid). Rating buttons on every Done row were considered and rejected: 120 horses would give 480 small buttons. | One week tool. The row stays quiet: **Done** marks it; a tap on the horse says how it went. |

A second critique runs on the real screens after the build (section 9).

## 8. Build list

One pull request. Behind `TRAINING_ENABLED`, as all of Training.

| Part | Where |
|---|---|
| Data | `training/models.py`, migration `0011` |
| Record sheet | `training/forms.py`, `templates/training/partials/_activity_fields.html` |
| Board | `training/views.py`, `templates/training/board.html`, `services.unmark_done` |
| Profile and notes | `training/profile.py`, `templates/training/horse_profile.html`, note views and forms |
| Plan tab | `training/plan.py`, `templates/training/plan.html`, `_tabs.html` |
| Share | `training/share.py`, `static/js/share_text.js`, `board_sheet.html` |
| Other screens | `_horse_card.html`, `log.html` (rating, CSV), Overview (day note, links) |
| Styles | `static/css/input.css`, built to `styles.css` |
| Help | `templates/help/articles/training.html` |
| Tests | `training/test_redesign.py`, `static/js/tests/share_text.test.js` |

Checks before the push: `ruff check .`, `makemigrations --check`, `manage.py check`, the test suite, the JavaScript tests, and each changed screen at 1280 and 375 wide.

## 9. What is built

Everything in section 5 is built, in one pull request, behind `TRAINING_ENABLED`.

| Part | Where |
|---|---|
| Data: `Activity.rating`, `Activity.instructions`, `TrainingNote`, `DayNote`. | `training/models.py`, migration `0011_board_redesign.py` |
| The record sheet: three layouts, Status and the reasons as buttons, How it went, Notes. | `templates/training/partials/_activity_fields.html`, `_activity_status.html`, `_activity_result.html`, `training/forms.py` |
| The board: Done on a row, Undo done, Did not work in the menu, the work-list line, the count in the lot header. | `templates/training/board.html`, `services.unmark_done`, `views.activity_mark` |
| The training profile and notes about a horse. | `training/profile.py`, `templates/training/horse_profile.html`, the note views in `training/views.py` |
| The Plan tab. | `training/plan.py`, `templates/training/plan.html` |
| Share, the note for the day, the sheets. | `training/share.py`, `static/js/share_text.js`, `services.set_day_note`, `board_sheet.html` |
| The horse page card, the Log and its CSV, the Overview links, bulk add. | `_horse_card.html`, `log.html`, `overview.py`, `bulk.py` |
| The help guide. | `templates/help/articles/training.html` |
| Tests: 43, and 6 for the script. | `training/test_redesign.py`, `static/js/tests/share_text.test.js` |

Screens of the build are in `docs/training-redesign/`: `board-phone.png`, `sheet-phone.png`, `plan-desktop.png`, `profile-desktop.png`.

### 9.1 Departures from the plan

| # | Change | Why |
|---|---|---|
| X1 | The profile address is `/training/horse/<id>/`, not `/training/horses/<id>/`. | The sidebar marks **Horses** for an address with `/horses/` in it. This page belongs to Training. |
| X2 | The note for the day shows under the date, as text. It is not a card. | A card used 78 px above the first lot on a phone. |
| X3 | On a board row, the instruction comes before the gear. After the work, the row shows how it went and the note, and not the gear. | On a phone the gear pushed the instruction off the row. After the work, nobody needs the gear. |
| X4 | "Your horses today" is now "Your horses". | It shares a phone row with the Rider filter and **Share**. |
| X5 | On a phone, the Plan tab shows a past day, and a day with no lots, as one line. | The plan is for today and the days after. |
| X6 | The lot header counts only when a horse is Done ("1 of 7 done"). | "0 of 7 done" for a lot with one horse that did not work said nothing. |

### 9.2 Two items completed in a second pull request

A check of the build against section 5, after the first pull request merged, found two items that were not built. The first pull request said that they were. Both are built now.

| # | Item | Now |
|---|---|---|
| Y1 | A1: with Full access, **Change** on a lot in the Plan tab. | A pencil on each open lot opens the lot's pop-up: work, venue, time, notes and Cancel lot. The cell still opens the board. A lot that is Done or Cancelled has no pencil: reopen it on the board first. |
| Y2 | 5.3: a horse's name on the Lots tab opens its training profile. | The three lists on the Lots tab (the lot, "In work but in no lot", "Left the yard") link to the profile. |

Not changed: a row in **Needs attention** opens the horse page, because the main dashboard uses the same list (`training/attention.py`).

### 9.3 The second critique, on the real screens

Checked in a browser at 375 and 1280 wide, with the sample yard. A script did the main flow on a phone screen: **Done** on one horse, the sheet with Good and a note, **Did not work** in the menu, **Undo done**, and **Copy the lots as text**. The flow gave no script error.

| Point | Score | Evidence |
|---|---|---|
| Direction held | 8 | One row style on every lot. A rating is a word. No new colour. |
| Hierarchy | 8 | On a 375 × 667 phone the first horse row starts at 302 px when the day has no note: 6 rows show (principle 5.8). A note for the day of two lines shows 5 rows. The trainer chooses to write the note, and riders need it first. |
| Detail | 7 | Six faults found and fixed in the build: a hidden text box that showed; a Done button 44 px high on a computer; "0 of 7 done"; tabs cut on a phone; the gear pushed the instruction off the row; the sheet sent the rating two times. Not fixed: on a short phone the list of reasons can go under the bottom bar, as the old list did. Scroll the page to see the last reasons. |
| Function | 8 | One horse done: 1 tap. Done with how it went and a note: 3 taps and the text. The lots to the team: 2 taps. A horse's whole history with notes: 1 tap from the board menu, the Overview, the Lots tab or the Log. |
| Restraint | 8 | No week strip. No rating buttons on the rows. One new tab. |

### 9.4 The board before it starts

The owner's point, on 26 Nov 2026: the page for a date with no board was "very basic". It showed four radio buttons and a button. It did not show what the board would be.

| # | Change | Where |
|---|---|---|
| Z1 | **The page shows the board that Start makes**: each lot with its time, work, venue and horses in order, each horse with its rider and gear. The cards have a dashed border and a **Not started** badge, as a day with no board has on the Plan tab. Nothing is saved (principle 5.3). | `board.preview_board`, `templates/training/partials/board_start.html` |
| Z2 | **Each way to start is a link** (week plan, lots, copy, empty). A tap shows what that way makes. The yard's usual way is marked and is the first view. **Start the board** sends the way that shows. | `views._board_start` |
| Z3 | **One set of rules.** The top half of `start_board` moved to `_start_plan`. The preview and Start use the same plan and the same row builders, on lot days that the preview does not save. | `training/board.py` |
| Z4 | The card says what stops a start: a yard with no lots gets **Make your lots**; a day that the week plan gives no lot has no Start. | `board_start.html` |
| Z5 | The card links to **Add a note for the day**, **See the week** and **Lots**. A line names the horses that are in a lot but not in work, so the trainer sees why a horse is not on the board. | `board_start.html` |
| Z6 | A role with View sees the preview for the yard's usual way, with no Start and no choices. | `views._board_start` |
| Z7 | **Choose horses** on each lot (31 Dec 2026): put horses in the lot or take them out before the start. The changes stay on the page. Start sends each one as `lot:horse`, and `start_board` applies them to what the source gives at that moment. They are for the date only. Each horse has a rider choice too, sent as `lot:horse:who`. It starts on the usual rider, and the usual rider does not change. | `board.start_board(add=, remove=, riders=)`, `board.start_choices`, `board_start.html` |

Tests (16, in `training/test_board_start.py`): for each way to start, the preview of a date equals the board that Start then makes for it. The copy case has a horse's own work, a lot made after the copied board, a horse now on rest, and an archived work type.

### 9.5 An injury on the timelines

The owner's question, on 26 Nov 2026: are there tags or items for an injury, and could they show on the timeline?

What exists: a **Condition** (name, date, Active / Monitoring / Resolved, notes), a **Vet visit** (reason, diagnosis, treatment, follow-up date), the training statuses **Box rest** and **Resting** with a **Review on** date, and the **Did not work** reasons "Lame or sore" and "Vet or treatment". Nothing joined them, and a condition and a status change showed on no timeline.

| # | Change | Where |
|---|---|---|
| I1 | **The horse page's Timeline shows conditions and training status changes.** A condition shows on its diagnosis date, or on the day it was recorded. A status change shows on the day the status started, with its review date and note. Two filters: **Conditions**, and status changes under **Training**. The list's preview pane does not change: it has a limit of 30 queries, and these two kinds need two more. | `build_horse_timeline`, `horse_detail.html` |
| I2 | **The training profile's list shows status changes, conditions and vet visits**, between the work and the notes. A vet visit shows its reason, diagnosis, treatment and follow-up date, and no cost (module plan, D11). | `profile._history`, `horse_profile.html` |
| I3 | **A new filter on the profile, Health and rest**: the status changes, the conditions, the vet visits and the days the horse did not work. It is the story of an injury in order. | `profile._history` |
| I4 | The status changes come from the history of the horse's training settings. A save that keeps the status (a new note, a review date, a corrected date) is not a change. | `training.horse.status_changes` |

Access: status changes need View on Training. On the profile, conditions and vet visits need View on Health, as on the Overview (dashboard plan, departure A2). On the horse page, conditions show to the roles that already see the Conditions card.

No data change. Tests: 15, in `training/test_injury_timeline.py`.

Not built, for the owner to decide:

| # | Option | Note |
|---|---|---|
| J1 | A kind on a condition: Injury, Illness, Other, and the part of the body. | A change to the Health data. It gives a true "injury" tag and a list of injuries. |
| J2 | One step for an injury: one form makes the condition, sets Box rest with a review date, and takes the horse off the boards. | Now it is four steps (the help guide lists them). |

### 9.6 The injury kind and the injury form

The owner chose all three options on 30 Nov 2026: J1 and J2 of section 9.5, and a PostgreSQL job in CI. The PostgreSQL job was already on `main` by then, from another change (the `test-postgres` job in `.github/workflows/ci.yml`, with `horse_management/test_settings_pg.py`). It was not built a second time.

**The kind (J1).** A condition has a **Kind** (Injury, Illness, Other) and a **Part of the body** (Near fore, Off fore, Near hind, Off hind, Back, Neck, Head, Body, Other). Near is the horse's left side and off is its right side. A condition from before this change is Other. The kind shows on the horse page (the conditions card and the Timeline), on the training profile and in the conditions list, which has a Kind filter. Data: two columns on `health.MedicalCondition`, migration `health/0017`.

**The form (J2).** One form, `health/injury.py`, at `/health/injuries/<horse>/add/`. It needs Full on Health.

| Part | What one save does |
|---|---|
| The injury | A condition with the kind Injury, Active, on the date of the injury. |
| Training | Planned work from the date of the injury to today becomes Did not work: Lame or sore. Work that is Done stays Done. The horse gets its new status (Box rest, Resting, Light work, or No change) with a review date. For Box rest and Resting it comes off the lot boards after today. |
| The vet | If a vet saw the horse: a vet visit with the vet, the treatment and a follow-up date, and no cost. |

- The training part shows only when Training is on and the person has Full on Training. If not, the form records the health part.
- A horse in work starts with **Box rest** chosen. A horse that is not in work starts with **No change**.
- Everything is one transaction: a fault in one part saves no part.
- The form is on the board (the **…** menu of each horse), on the training profile, and on the horse page in **Notes & conditions**.

Tests: 20, in `health/test_injury.py`.

### 9.7 Photos on an injury

The owner asked for photos that show how an injury heals, as part of the injury process (1 Dec 2026). The plan had three stages: photos, checks (Better, Same, Worse, with a next check date), and share. The owner chose stage 1 only.

**The decisions of the owner.**

| # | Question | Decision |
|---|---|---|
| D1 | Photos only, or photos and checks? | Photos only for now. |
| D2 | Who can add a photo to an injury? | A person with Full on Health. |
| D3 | Do the photos show in the horse preview? | No. They show in the injury pop-out on the horse's full page, and with the other photos of the horse. |
| D4 | Reminders for a new photo? | None for now. |
| D5 | Share with the vet and the owner? | Not in the first build. |

How the horse trots up goes in the notes, as text. Video is not in the plan.

**What was there.** The horse page had a photo form (camera first, many photos in one save), a smaller size made on the phone, no location data, a small copy for lists, a full-screen viewer with swipe, and delete with Undo. A photo had a category, and Injury was one. But a photo belonged to the horse only: no photo said which injury it shows, and an injury had no view of its own.

**What is built.**

| Part | What it does |
|---|---|
| The link | `health.ConditionPhoto` joins a condition and a `core.HorsePhoto`. The photo is a photo of the horse with the category Injury, so every photo rule of the horse applies to it. The link is in `health`, so that `core` does not depend on `health`. Migration `health/0018`. |
| The date of a photo | `HorsePhoto.taken_at` was not used. A photo of an injury has it. `taken_on` is the date: when the photo was taken, else when it arrived. |
| The injury form | A **Photos** part, optional: Take photo, From gallery. The photos are saved after the injury. A file that is not a photo is reported, and the injury stays recorded. |
| The injury pop-out | Opens from the name of the injury on the horse page (the row in Notes & conditions, and the Timeline). The facts, the notes, then the photos in groups by day. Day 0 is the date of the injury. With photos from two days or more, the first and the latest photo are side by side. A photo opens the viewer, which goes through all the photos of the injury. |
| Add photos | In the pop-out, for Full on Health. The form shows the last photo, to take the next one from the same side and distance. **Date of the photos** is today, and can be an earlier day, from the date of the injury. After a save the pop-out shows again with the new photos, and the page beneath reads its data again (`HX-Trigger: popup:changed`, `static/js/popup.js`). |
| The Photos card | The photos of an injury are in it, with the label Injury. For a role that can see Health, the viewer names the injury. |
| The horse preview | Shows no photo with the category Injury. |

- To see the pop-out needs View on Health. A role with no access to Health does not see the injury on the horse page (since 30 Dec 2026).
- Escape closes the photo viewer only, when the viewer is open over the pop-up sheet. Before, it closed both.
- The full-page injury form now sends a usual form. Before, it sent the pop-up request also on the full page.
- Screens: `docs/training-redesign/injury-photos-form-phone.png`, `injury-photos-popout-phone.png`, `injury-photos-add-phone.png`.

Tests: 34, in `health/test_injury_photos.py`.

**Not done.**

- The pop-out has no delete for a photo. Delete is on the Photos card (Full on Horses), with Undo.
- The photo form of the horse page (Add photos, with the Injury category) does not ask which injury the photo shows. Such a photo is on the Photos card only.
- The training profile and the conditions list do not open the pop-out.
- Stages 2 and 3: checks, reminders, share.

### 9.8 The ways to the injury form

The owner tested on a phone (2 Dec 2026): a vet visit was recorded first, and then there was no way to record the injury or to add photos.

**What the test found.** The injury form itself was correct at phone size and at computer size: the injury, the photos, the vet visit, the training part, and more photos on later days (browser checks: 76 on the main flow, 39 on faults and limits, 69 on roles, Training, a browser with no script, the Photos card and Edit). The fault was the way to the form:

| Where | Before |
|---|---|
| The horse page | **Record an injury** was only in the head of **Notes & conditions**. That card does not show for a horse with no note and no condition, so such a horse had no way to the form. |
| The Record tiles | They had Vet visit and Condition, and no Injury. On a phone the tiles are the first thing below the name of the horse. |
| The vet visit form | It has no injury and no photos, and it did not say where they are. |

**What is built.**

- **Injury** is one of the Record tiles, with Vet visit, Vaccination and Condition (the groups are in section 9.10): on the Record card (a computer) and in the sheet that **More** opens (a phone). It opens the injury form in the pop-up sheet. It needs Full on Health, as the form does.
- A new vet visit for one horse says, at the top: "For an injury, use Record an injury. That form takes photos, and it records the vet visit also." The link puts the injury form in the same sheet. The line does not show on Edit, or with no horse in the address.
- The Health guide has the steps (**Record an injury, with photos**). Before, they were only in the Training guide, which a yard with Training off does not see.

Screens: `docs/training-redesign/injury-entry-record-tiles-phone.png`, `injury-entry-vet-visit-phone.png`, `injury-entry-record-card-computer.png`.

Tests: 9, in `health/test_injury_entry.py`.

**Not done. Decisions for the owner.**

- A vet visit that was saved had no link to an injury. The owner asked for the link the same day: section 9.9.
- A vet visit takes no photos. The photos go with the injury, or with the horse (the Photo tile). With the link of 9.9, the vet visit names its injury, and the injury has the photos.
- Photos that go with the injury form have the date of today, also when the injury has an earlier date: they show as Day 5, not Day 0. **Add photos** has a date box for photos from an earlier day; the injury form has none.

### 9.9 A vet visit is for an injury

The owner asked for the link from a vet visit to an injury (2 Dec 2026).

**The data.** `VetVisit.condition`: the injury or condition that the visit was for, or empty. An injury can have many visits: the first one, and each recheck. The condition is of the same horse. When a condition is deleted, its visits stay, with no condition. Migration `health/0019`: one new column that can be empty, so the code before it works during the deploy. The migration also joins the visits that the injury form made before this change: the same horse, the date of the injury, and the name of the injury as the reason. It joins only that exact visit, and only when one injury fits.

**Where a visit gets its injury.**

| Where | What it does |
|---|---|
| The injury form | The visit that the form makes (**A vet saw the horse**) is joined to the injury. |
| The injury form, a visit that is recorded | The form lists the vet visits of the horse of the last 30 days that are joined to nothing (**Vet visits that are recorded**). A tick joins the visit. This is the path of the owner: the vet visit first, then the injury. No visit is ticked for the person. With such a list, the tick for a new visit says "A vet saw the horse, and that visit is not recorded". |
| The vet visit form | **For an injury or condition**: the conditions of the horse, open ones first, with "Not for an injury or condition" as the first choice. The box is there only when the horse has a condition. In the pop-up sheet it is with the first boxes, not in More details. |
| The injury pop-out | **Vet visits**, before the photos: each visit with its date, the vet, the treatment and the follow-up date, and **Edit**. **Add a vet visit** opens the vet visit form with the injury chosen and its name as the reason; after the save the sheet shows the injury again. **Join** is on each visit of the horse that is recorded from the date of the injury and joined to nothing. |

- To take a visit out of an injury: **Edit** the visit, and choose **Not for an injury or condition**.
- The Timeline of the horse page and the two vet visit lists of Health say "For" and the name of the injury on a visit that has one. On the Timeline the name opens the injury.
- To see the visits needs View on Health. To join, add or edit needs Full on Health.
- A visit is never joined to a condition of another horse: the form refuses it, Join refuses it, and a visit that goes to another horse loses the condition of the first horse. A condition that goes to another horse loses the visits of the first horse.
- The cost of a visit stays on the visit, and its charge to the owner is as before. The pop-out does not show the cost.

Screens: `docs/training-redesign/injury-visits-form-phone.png`, `injury-visits-popout-phone.png`.

Tests: 44, in `health/test_injury_visits.py`. Browser: 60 checks at phone size and at computer size (the vet visit first, then the injury with a tick; add a visit from the injury; Join; Edit to take a visit out; the lists).

**Not done.**

- The training profile does not name the injury on a vet visit.
- A vaccination and a vet visit had no link, and an egg count and a worming treatment have no link. The owner said on 2 Dec 2026 that these belong together. The first step is section 9.10. The vaccination is section 9.11. The egg count is section 9.12.

### 9.10 The Record tiles in groups

The owner looked at the Record tiles (2 Dec 2026) and said that they showed connected records as separate things: a vaccination is a task that the vet does, and an egg count is done in and around the time of worming. The owner chose the first of three steps: put the tiles in groups. The second step, a vaccination in a vet visit, is section 9.11. The third step, an egg count with a worming, is section 9.12.

| Group | Tiles |
|---|---|
| **Vet and health** | Vet visit, Vaccination, Injury, Condition |
| **Worms** | Worming, Egg count |
| **Other** | Farrier, Weight, Covering or Foaling, Training, Photo, Other charge |

- The groups are on the Record card (a computer) and in the sheet that **More** opens (a phone). Each group has a small heading across the two columns.
- A tile shows for the roles that it showed for before. A role with no Full on Health has only tiles of the last group, so it gets no heading.
- The row of three tiles below the name of the horse on a phone is now Vet visit, Vaccination, Farrier, then **More** (the name was **All** until December 2026: a person read "All" as a filter). Before, it was Vaccination, Farrier, Vet visit. The two records of the vet are next to each other, in the order of the sheet.
- No tile was added or removed, and no form changed.

Screens: `docs/training-redesign/record-tile-groups-phone.png`, `record-tile-groups-computer.png`.

Tests: 6, in `core/tests/test_record_tile_groups.py`. Browser: 25 checks at phone size and at computer size.

### 9.11 A vaccination at a vet visit

The owner asked for the second step (2 Dec 2026): a vaccination is a task that the vet does, so the vet visit records it.

**The data.** `Vaccination.vet_visit`: the vet visit at which the vaccination was given, or empty. A visit can have more than one vaccination. Migration `health/0020`: one new column that can be empty. When a visit is deleted, its vaccinations stay, with no visit.

**The vet visit form.** It has **The vet vaccinated the horse**. A tick opens the list of the yard's vaccinations that are in use, each with its interval. Each vaccination that is ticked becomes a vaccination record in the same save:

| Of the vaccination | Where it comes from |
|---|---|
| The horse, the date, the vet | The visit. |
| The next due date | The type of the vaccination, as for a vaccination that is recorded by itself. |
| The cost | None. The cost of the visit is on the visit, so the owner is charged one time. |
| The batch number, the course stage | Empty. **Edit** the vaccination to add them. |

- The vaccination is the same record as before: it is in the vaccination lists, the reminders read it, and the Timeline has its row.
- A vaccination of the same type that is recorded for that horse and that day is not made a second time. It is joined to the visit. So a person who recorded the vaccination first, with its batch number and cost, and then the visit, gets one record. If that vaccination is in another visit of the same day, it stays there, and the person is told.
- The tick with no vaccination is a fault, and nothing is saved. With the tick, the date of the visit cannot be after today: the same rule as the vaccination form. A visit that is planned, with no tick, is as before.
- The visit and its vaccinations are one transaction.
- **Edit** of a visit lists its vaccinations, each with **Edit**, and the tick says **The vet gave one more vaccination**.
- A saved visit that gets another date: its vaccinations keep their date, because the next due date and the reminders come from it, and the person is told. A saved visit that goes to another horse: its vaccinations are of the first horse, so they leave the visit, and the person is told. A vaccination that goes to another horse leaves the visit also.
- The Timeline row of a visit and the two vet visit lists of Health say "Vaccinated:" and the names.
- C-vet: when one note of the vet makes a vaccination record and a vet visit record at the yard, the two are joined (`cvet/billing.py`).

Screens: `docs/training-redesign/visit-vaccinations-form-phone.png`, `visit-vaccinations-edit-phone.png`.

Tests: 30, in `health/test_visit_vaccinations.py`, and one more check in `cvet/tests_billing.py`. Browser: 38 checks at phone size and at computer size.

**Not done.**

- The vaccination form has no box for a vet visit. To join a vaccination that is recorded to a visit that is recorded: **Edit** the visit, tick **The vet vaccinated the horse**, and tick the vaccination. If the two have the same horse and the same day, the record is joined, not made again.
- There is no button to take a vaccination out of a visit. The link is made only for the same horse and the same day.
- The records that C-vet made at the yard before this change are not joined.

### 9.12 A worming treatment is for an egg count

The owner asked for the third step (2 Dec 2026): an egg count is done in and around the time of worming, so the two are joined.

**What was there.** The dashboard joined them by date only: a dose on or after a high count (200 EPG or more, in the last 90 days) was the answer to that count, and the "high egg count" item went away. No record said which count a dose was for.

**The data.** `WormingTreatment.egg_count`: the egg count that the dose was for, or empty for a routine dose. Migration `health/0021`: one new column that can be empty. When a count is deleted, its dose stays, with no count.

**The worming form.**

| Part | What it does |
|---|---|
| The last egg count | A line at the top of a new dose for one horse: "Last egg count: 450 EPG, Mild, on Wed 2 Dec 2026". Of any age. |
| **For an egg count** | The egg counts of the horse of the last 90 days, newest first, with "Not for an egg count" as the first choice. The box is there only when the horse has such a count. In the pop-up sheet it is with the first boxes. |
| The count that is chosen | A high count with no dose on or after it is chosen when the form opens: this dose is the answer to it. It is the same count that the dashboard asks the yard to act on, so the path "High egg count, Record worming" needs no more taps. A low count is not chosen; the person can choose it. |

- A count after the date of the dose is refused: it cannot be the reason for the dose. A count of another horse is refused.
- **Record for several horses** joins each dose by itself, to the count that the form for one horse chooses.
- The rule of the dashboard is the same as before. A joined dose is never before its count, so the two agree.

**The egg count form.** A line at the top of a new count for one horse: "Last worming: Equest on Tue 1 Sep 2026". After a save of a high count, a message says that the horse needs worming, and that the worming form chooses this count.

**Where it shows.** The Timeline row of a dose says "For the egg count of 2 Dec: 450 EPG". The row of a count says "Wormed 2 Dec 2026: Equest". The worming lists and the egg count lists of Health say the same, and the **High Egg Counts** card of the Health overview says "wormed 2 Dec" on a count that has its dose.

**To change the link.** **Edit** the dose, and choose another count or **Not for an egg count**. A dose that goes to another horse, or to a date before its count, loses the count. A count that goes to another horse, or to a date after its dose, loses the dose.

Screens: `docs/training-redesign/worming-egg-count-form-phone.png`, `worming-egg-count-timeline-phone.png`.

Tests: 38, in `health/test_egg_worming.py`. Browser: 40 checks at phone size and at computer size.

**Not done.**

- The doses that are recorded before this change are not joined. The dashboard reads them by date, as before.
- An egg count after a dose, to see if the dose worked (a reduction test), has no link of its own. The egg count form shows the last dose, and the Timeline has the two rows.
- The egg count form does not record a dose in the same save: the count and the dose are most often on different days.

### 9.13 Photos on a vet visit

The owner asked for the photos on the vet visit (2 Dec 2026). The first test on a phone (9.8) had found that a vet visit took no photo: the photos went with the injury only.

**The data.** `VisitPhoto`: one row that joins a photo of the horse (`core.HorsePhoto`) to a vet visit. It has the same shape as `ConditionPhoto` (9.7). The photo has a new category, **Vet visit**. Migrations `health/0022` (one new table) and `core/0077` (the list of categories; the column does not change). The photo form of the horse does not offer the category: only the vet visit form makes such a photo, because it knows the visit.

**The vet visit form.** A **Photos** part below the boxes, in the pop-up sheet and on the full page, for a new visit and for a saved one: **Take photo**, **From gallery**, the photos that are ready, and how much of the upload has gone. It is the same photo component as the injury form (`static/js/photo_quick_add.js`). Here the component is a part of a larger form, so it finds the form by itself: it shows the progress of the upload, and it holds **Save** while a photo is made smaller.

- The photos are saved after the visit. A file that is not a photo is reported, and the visit stays recorded.
- A photo gets the date of the visit.
- On **Edit**, the form shows the photos that the visit has, and takes more.
- A form that comes back with a fault says "Add the photos again": a browser cannot keep the files.

**Where the photos show.**

| Place | What it shows |
|---|---|
| The Timeline row of the visit | Small photos below the reason. A tap opens the viewer, which goes through the photos of that visit. |
| The vet visit lists (Health, and the list page) | The same small photos, in the phone cards and in the table. |
| The Photos card of the horse | The photo with the mark **Vet visit**. The viewer gives the reason of the visit, for a role that can see Health. |
| The injury | When the visit is for an injury: the photo is in the photos of the injury, on its day, with the mark **Vet**. The row of the visit says "1 photo, in Photos below". The count on the row of the injury on the horse page has these photos also. |
| The preview of a horse | Not there, the same as the photos of an injury. |

**One link, not two.** The injury reads the photos of its vet visits; no second link is stored. So a visit that joins an injury later brings its photos, and a visit that leaves takes them. A photo of a visit from before the date of the injury is "2 days before", not "Day -2".

**The photos go with the visit.** A new date of the visit moves the date of its photos, because the injury counts its days from the date of each photo. A visit that goes to another horse takes its photos to that horse, and a message says so: a visit that was recorded for the wrong horse has photos of the correct horse. When a visit is deleted, its photos stay in the Photos card of the horse.

**The hint on the vet visit form** (9.8) said "That form takes photos" about the injury form. It now says only that the injury form records the vet visit also.

**Two faults that the test found.**

- In the phone list of vet visits, one link covers the card. The small photos were below that link, so a tap opened the horse. They are now above it.
- The full pages of the vet visit form and the injury form were 32 px too wide on a phone: a hidden legend ("Vaccinations", "Vet") was as wide as its part. The two parts now have a label for screen readers and no hidden legend.

Screens: `docs/training-redesign/visit-photos-form-phone.png`, `visit-photos-timeline-phone.png`, `visit-photos-injury-phone.png`, `visit-photos-edit-desktop.png`.

Tests: 48, in `health/test_visit_photos.py`. Browser: 67 checks at phone size and 67 at computer size.

**Not done.**

- No note for each photo of a visit: the visit has its own Notes box.
- No button on the vet visit form to delete one photo: use the menu on the photo in the Photos card (delete with Undo).
- **Record for several horses** takes no photos.
- The notes that a vet writes in C-vet take no photos.

## 10. Not in this plan

- Messages inside the app to each rider ("your horses tomorrow").
- Start many days in one step from the Plan tab.
- Drag a horse between lots (module plan, D10).
- An attention item from ratings (R8).
- Offline use at the yard (module plan, D9).
- Video of an injury or of a trot-up: large files, and a different store (9.7).
- Checks on an injury (Better, Same, Worse), a reminder for the next photo, and share with the vet or the owner (9.7, stages 2 and 3).
