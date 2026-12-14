# Training planner: plan by lot or by rider — plan

**Status:** Built. Phases 1, 2 and 3 are done (section 10). The owner agreed PL1 to PL9 (the recommended answers, section 6) on 2026-12-13.
**Date:** 2026-12-13.
**Parent plans:** [`TRAINING_MODULE_PLAN.md`](TRAINING_MODULE_PLAN.md), [`TRAINING_DASHBOARD_PLAN.md`](TRAINING_DASHBOARD_PLAN.md) and [`TRAINING_BOARD_REDESIGN_PLAN.md`](TRAINING_BOARD_REDESIGN_PLAN.md). Their principles do not change. This plan changes one decision: D10 of the module plan ("no drag tool"), if the owner agrees (PL3).

---

## 1. The brief

The owner's words: "A yard organises the lots but also assigns the riders their horses. In our training page there needs to be an adaptable planning feature. So you can either give the riders horses (assign horses for each rider to ride), or create lots and assign that lot a certain bit of work (for example lot 1 doing light canters) and drag horses into that lot."

| # | Need | In this plan |
|---|---|---|
| N1 | Plan by **rider**: give each rider their horses for the day. | Section 4.2 |
| N2 | Plan by **lot**: make a lot, give it work, put horses in it. | Section 4.1 |
| N3 | **Drag** a horse to where it goes. | Section 4.4 |
| N4 | The yard chooses how it plans. One yard can use both. | Sections 4.3 and 6 |

## 2. Research

| Source | What it does | What this plan takes |
|---|---|---|
| [Ardex trackwork allocation](https://intercom.help/essentials-ardex/en/collections/9756004-trackwork-allocation) (racing) | A grid. Riders are added to it ([set up trackwork riders](https://intercom.help/essentials-ardex/en/articles/9500853-set-up-trackwork-riders)). Drag a horse into the grid to give it work. Change the rider after the work is given. Pair horses. Copy the work to another day. | The **Riders × lots** grid (4.3). "Leads" for a second horse (PL7). Copy already exists. |
| [Equicty Rider's Board](https://equicty.freshdesk.com/en/support/solutions/articles/42000070903-howto-how-to-plan-activities-in-the-rider-s-board-via-the-drag-and-drop-function-) | Drag a horse onto a rider and an activity, for many sessions quickly. | The **By rider** view (4.2): a column for each rider. |
| [Horsepower](https://sourceforge.net/software/product/Horsepower/) | Drag-and-drop turnout and yard jobs. | Drag on a computer is now usual in yard software. |
| Livery Live, The Equestrian App | Tasks given to staff, marked complete. No drag. | Tap to give is enough on a phone (PL4). |

Finding: no product found does both ways in one plan. Racing tools are lot-first with riders added after. Riding and livery tools are rider-first with no lots. This app can do both, because its data already holds both (section 3).

## 3. What exists now

The data already holds both ways. Each board row (`Activity`) has a **lot day** (optional) and a **rider** (optional, or "the owner"). Each horse has a usual rider. A new board row takes the usual rider.

| What exists | Where |
|---|---|
| Standing lots, and a lot for each day (`LotDay`) with its work, venue and time. | Lots tab, board, Plan tab |
| A rider on each row; a usual rider for each horse; riders linked to staff. | `Activity.rider`, `HorseTraining.default_rider`, `Rider.staff` |
| Move a horse to another lot for the day (a menu, no drag). | `board.move_horse` |
| The Rider filter and **Your horses** on the board. | `board.html` |
| Share, print and TV, by lot. | `training/share.py`, `board_sheet.html` |

The faults for this brief:

| # | Fault | Need |
|---|---|---|
| G1 | No page shows each rider's horses side by side. The Rider filter shows one rider at a time. | N1 |
| G2 | To give a horse to another rider, you open the record sheet and change Rider. It is 3 taps and a list for each horse. | N1 |
| G3 | A lot is a standing group. A lot for one day only ("light canters today") is not possible: you make a standing lot and archive it later. | N2 |
| G4 | A yard that does not use lots cannot start a board: every board row is in a lot. | N1, N4 |
| G5 | No drag. To move a horse you use the **⋯** menu, then **Move to**. | N3 |
| G6 | Horses in work that are not on today's board show as one line of text, not as horses you can place. | N1, N2 |

## 4. The design

**One day plan, three views of it.** The rows do not change between views. Only the grouping changes. A trainer can make the lots in **By lot**, then a head lad gives the riders in **Riders × lots**. Every view saves to the same rows.

The views are a switch at the top of the **Board** tab: **By lot · By rider · Riders × lots**. Each view has the **Not planned** tray on the left: horses in work that are not on the day's board.

### 4.1 By lot (the board now, with drag)

![By lot](training-redesign/planner-by-lot.png)

- One column for each lot: name, time, work and venue. **Change** sets the lot's work for the day, as now.
- Each horse shows its rider as a tag.
- Drag a horse to another lot, or into the lot from the tray. A horse that goes into a lot follows the lot's work, as **Move to** does now.
- **+ New lot**: a name, a time and work, for **today only** or **every day** (PL5). Today only makes a one-day lot. It does not show on the Lots tab.

### 4.2 By rider

![By rider](training-redesign/planner-by-rider.png)

- One column for each rider (PL8), then **No rider yet**.
- Each horse shows its lot as a tag, and its work and instruction under its name.
- Drag a horse onto a rider: that rider rides it. The lot does not change.
- A horse that comes from the tray goes into its standing lot for the day, or, with no standing lot, into no lot (PL6).
- Fault seen in the mock-up: with 5 columns, a long instruction wraps to 4 lines (Alex). In the build, the instruction is cut to one line, and a column is 220 px at least. A wide yard scrolls sideways inside the board only.

### 4.3 Riders × lots (for yards with lots)

![Riders × lots](training-redesign/planner-riders-by-lots.png)

- Riders down the side, lots across. Each cell is the horse that rider takes in that lot.
- Drag a horse into a cell: it goes into that lot, with that rider. This is the racing trackwork grid.
- A rider with two horses in one lot shows **leads** on the second (PL7). It is a word, not a block.
- An empty cell is a dashed box: a rider is free in that lot.
- On a phone this view is not offered. The phone shows **By lot** or **By rider** (PL4).

### 4.4 Drag, and the same without drag

| Way | Computer | Tablet | Phone |
|---|---|---|---|
| Drag a horse | Yes | Yes (touch and hold) | No (PL4) |
| Tap a horse, then tap where it goes | Yes | Yes | Yes |
| Keyboard: Tab to a horse, Enter, arrows to a column, Enter | Yes | — | — |
| **⋯** menu, **Move to** / **Give to** | Yes | Yes | Yes |

- **Tap, then tap**: tap a horse, it shows as chosen, and each column shows "Put here". Tap a column. Escape or a second tap on the horse stops it. This is the main way on a phone, and the way for a keyboard and a screen reader.
- Each move saves at once. The column counts change. A message says what changed, with **Undo** for 10 seconds.
- A move that is not allowed (for example into a lot that is Done) snaps back, and a message says why.
- Drag uses **SortableJS** (MIT licence, about 45 KB, touch support), stored in `static/js/vendor/`. There is no build step and no CDN (PL3).

### 4.5 Rules that stay

- A lot that is **Done** or **Cancelled** takes no horse: reopen it first (as now).
- A horse that is Done keeps its record. You can still change its rider, because the record says who rode (history keeps the change).
- A horse is in one lot on a date (as now).
- A horse that left the yard, or is on rest, does not show in the tray.
- Full on Training to move or give. View sees the three views with no drag and no buttons.
- Charges (phase 5 of the module plan) do not change: a move does not change the work's price.

### 4.6 Share and print by rider

- **Share** offers **By lot** (as now) or **By rider**:

```
Riders, Thu 17 Dec
Sam: 1st lot Ballybrook (sit in behind Quill) · 2nd lot Quill · 3rd lot Juniper
Jo: 1st lot Red Kite · 2nd lot Marlow (hood on) · 3rd lot Osprey
Alex: 1st lot Kestrel · 2nd lot Pennant, leads Umber
```

- The printed sheet and the TV view follow the view that is open.

## 5. Data

| Model | Change | Phase |
|---|---|---|
| `TrainingSettings` | `plan_view`: By lot, By rider or Riders × lots. The view a person sees first. | 1 |
| `Lot` | `one_day` (true for a lot made for one day). Hidden on the Lots tab and in the standing lists. **Keep as a lot** makes it standing. | 3 |
| `Activity` | `rider_position`: the order of a rider's horses when there are no lots. A board row may have no lot day (PL6): `source` is Board and the date holds it on the board. | 3 |

No other change. The rider and the lot are already on each row.

One endpoint for every move: `POST /training/board/<date>/place/` with the horse (or row), the lot day (or none), the rider (or the owner, or none) and the position. It uses the rules of `board.move_horse` and `board.add_horses`. It answers with the columns that changed (htmx), so the page does not reload.

## 6. Decisions for the owner

All agreed by the owner on 2026-12-13.

| # | Question | Decided | Why |
|---|---|---|---|
| PL1 | One Board with a switch of views, or a separate Riders tab? | **One Board, a switch.** | It is one plan. Two tabs would look like two plans, and a person would not know which one is true. |
| PL2 | Which view opens first? | **A yard setting in Set up**, and each person's last choice on their device. | A rider-first yard never sees lots first. A head lad who always uses the grid keeps it. |
| PL3 | Add drag (changes D10)? | **Yes, with SortableJS** stored in the app, and tap, then tap for every move. | The owner asked for drag. Tap, then tap keeps phones, keyboards and screen readers working. |
| PL4 | Drag on a phone? | **No. Tap, then tap on a phone.** Drag on a computer and a tablet. | On a 375 px screen a drag fights the page scroll, and a finger hides the target. |
| PL5 | A lot for one day only? | **Yes.** **+ New lot** asks: today only, or every day. | "Lot 1, light canters today" is a one-day plan. A standing lot for it fills the Lots tab. |
| PL6 | Board rows with no lot, for yards that plan by rider only? | **Yes, in phase 3.** | Without it such a yard must make a lot it does not use. |
| PL7 | One rider with two horses in one lot? | **Allowed, with the word "leads".** | Riders lead a second horse. A block would stop real work. |
| PL8 | Which riders get a column? | **Every active rider.** Set up already makes a rider active or not. | No new list to keep. Staff rota can come later (section 8). |
| PL9 | Who can move horses? | **Full on Training** (as now). | Same rule as the board. |

## 7. Phases

Each phase is one pull request, with tests, the usual checks, and a browser check at 375 and 1280 wide.

| Phase | Content | Done when |
|---|---|---|
| 1 | The view switch. **By rider** and **Riders × lots** (read and tap, then tap). The **Not planned** tray with **Add**. **Give to** in the **⋯** menu. Share and print by rider. `plan_view` setting. | Each view shows the same rows for a date (test). Every move by tap saves the right lot and rider (tests). A View role sees no buttons. |
| 2 | Drag with SortableJS in the three views. The `place` endpoint. Undo for 10 seconds. Keyboard moves. | A Playwright test drags a horse between lots, onto a rider and into a grid cell, and the database agrees. No drag on a 375 px screen. |
| 3 | **+ New lot** (today only or every day); one-day lots. Board rows with no lot; rider order. | A yard with no lots plans a day by rider and marks it done. A one-day lot does not show on the Lots tab, and **Keep as a lot** makes it standing. |

## 8. Not in this plan

- Riders' days off and a staff rota: which riders are in today (the Staff page, later).
- A limit of horses for each rider, and a warning above it.
- Messages to each rider inside the app ("your horses tomorrow").
- Plan a whole week by rider on the Plan tab. This plan is for one day. The Plan tab stays by lot.
- Offline use at the yard (module plan, D9).

## 9. Risks

| Risk | What we do |
|---|---|
| Two people move horses on one board at the same time. | Each move saves one row and answers with the columns now. A move of a row changed since the page loaded is refused with "Changed by someone else: the board is up to date now" (the stale-save rule that exists). |
| Drag on a tablet scrolls the page instead. | SortableJS touch delay (about 150 ms). The tap, then tap way is always there. |
| Wide yards (10 riders) on a computer. | Columns of 220 px at least; the board scrolls sideways inside its card; the page does not. |
| A third-party script. | MIT licence; the file is in the repository with its licence; no network at run time. |

## 10. What is built

### 10.1 Phase 1

| Part | Where |
|---|---|
| The view switch: By lot, By rider, Riders × lots. `?view=` and this device's last choice (a cookie), then the yard's setting. | `training/planner.py` (`chosen_view`), `board.html` |
| By rider: every active rider, the owner when a row has the owner, then No rider yet. Horses in lot order, each with its lot; "leads" on a second horse in one lot. | `planner.rider_columns`, `partials/planner_riders.html`, `planner_chip.html` |
| Riders × lots. Not offered on a phone. | `planner.grid`, `partials/planner_grid.html` |
| Not planned tray, with **Plan**. | `planner.not_planned`, `partials/planner_tray.html` |
| **Move or give**: one sheet with the lot and the rider, from a horse in the rider views, the tray, or the **…** menu in By lot. | `planner.place`, `views.board_place`, `partials/place_form.html` |
| Share, Print and TV by rider. | `share.rider_text`, `board_sheet.html` |
| The setting **Board opens** on Set up. | `TrainingSettings.plan_view`, migration `0015_plan_view.py` |
| Help guide: "Plan by lot or by rider". | `templates/help/articles/training.html` |
| Tests: 21. | `training/test_planner.py` |

Departures from the plan:

| # | Change | Why |
|---|---|---|
| Q1 | Tap, then tap is in phase 2. In phase 1 a tap opens the **Move or give** sheet: the lot and the rider, then **Save**. | Tap, then tap and drag need the same script and the same endpoint. The sheet works with no script, for a keyboard and a screen reader, and it is the fallback in phase 2. |
| Q2 | The `place` endpoint is in phase 1 (`/training/board/<date>/place/`). | The sheet posts to it. Phase 2 posts to the same address. |
| Q3 | "Your horses" shows only in By lot. | In the rider views the rider's horses are already one column. On a computer the card pushed the planner below the first screen. |
| Q4 | The tray is a column on a computer and a card above the views on a phone. | The page does not scroll sideways at 375 wide. |

### 10.2 Phase 2

| Part | Where |
|---|---|
| Drag the grip, in the three views, with SortableJS 1.15.6 (MIT, in `static/js/vendor/` with its licence). Not under 640 px (PL4). | `static/js/planner_drag.js` |
| Tap, then tap: tap the grip, then **Put here** on a lot, a rider or a grid box. Escape stops it. The keyboard: Tab to the grip, Enter, Tab to **Put here**, Enter. | `planner_drag.js` |
| One endpoint for every way: the `place` address answers the script in JSON, with the old lot, rider and place for **Undo** (10 seconds). Undo of a horse from the tray removes its planned row, but not a row with an instruction or a note. | `views.board_place`, `planner.state`, `planner.remove_planned` |
| The order in a lot: a drag in **By lot** sets the horse's place. | `planner._reorder` |
| The browser test: drag between lots, Undo, tap then tap onto a rider, drag into a grid box; on a phone no drag, tap then tap, and no sideways scroll. | `e2e/tests/planner_drag.js` (15 checks) |
| Tests: 7 more (28 in all). | `training/test_planner.py` |

Departures from the plan:

| # | Change | Why |
|---|---|---|
| Q5 | The script loads on the board page only, not in the shared bundle. | The shared bundle has a size limit (`core/tests/test_phone_speed.py`, 122,000 bytes). The planner script made it 1 KB over, and only the owner raises the limit. Other pages do not need it. |
| Q6 | The keyboard uses Tab between the **Put here** buttons, not the arrow keys. | Tab is the way through buttons on every other page of the app. |
| Q7 | In a rider column and a grid box the horse's preview is hidden while it moves, and the box under the pointer has a dashed outline. In a lot the preview shows where it goes. | A first browser test found that the preview made the grid rows grow, so the boxes moved under the pointer. The order counts only in a lot. |
| Q8 | The tray takes no drop. To take a horse off the day, use **Remove from this date** in its menu (as before). | A drop that deletes a record is too easy to do by mistake. |

### 10.3 Phase 3

| Part | Where |
|---|---|
| **+ New lot** on the board: a name, the work and a time, for this day only or every day. A one-day lot of the same name is used again on another day; a standing lot of the same name is refused. | `views.board_new_lot`, `forms.NewLotForm`, `partials/new_lot_form.html` |
| One-day lots: not on the Lots tab, a new board, the week plan or a copy of a board. **This day only** on its card, and **Keep as a lot**. | `Lot.one_day`, `LotQuerySet.active`, `views.lot_keep` |
| Board rows with no lot (PL6): a horse on the board with a rider and its own work. They count as on the board everywhere (`board.board_rows`): the tray, a status change, Share, Print. | `board.board_rows`, `board.free_rows`, `planner.NO_LOT` |
| A yard with no lots: no start card; the planner, with **Plan** on each horse in Not planned. No grid (there are no lots). | `views.training_board` |
| In and out of a lot: **No lot** in the sheet, the **Not in a lot** card in By lot, the **No lot** column in Riders × lots. Only planned work leaves a lot. | `planner._leave_lot`, `partials/planner_free.html` |
| A rider's order of horses in no lot (By rider, in a yard with no lots). | `Activity.rider_position`, `planner._reorder_rider` |
| **Done** on each horse in By rider and Riders × lots. | `partials/planner_done.html` |
| Migration. | `0017_one_day_lots_and_rider_order.py` |
| Tests: 11 more (39 in all); the browser test has 19 checks. | `training/test_planner.py`, `e2e/tests/planner_drag.js` |

Departures from the plan:

| # | Change | Why |
|---|---|---|
| Q9 | The Plan tab (the week by lot) does not show one-day lots. | The Plan tab is the standing lots by day of the week. A one-day lot shows on its board, the Overview and the sheets. |
| Q10 | Work in no lot that is not confirmed after its date is not a "Not confirmed" lot on the dashboard. The horse's own facts still say "N days not confirmed". | The dashboard item is for a lot. |
| Q11 | A fault found in the browser test, fixed: after a pop-up saved, the board had no drag until a reload. The pop-up swaps the page by hand; the planner now starts again from the shared hook (`Yardway.afterMainSwap`), and its script loads with `defer` so that the hook is there first. This was there since phase 2, for every pop-up on the board. | `static/js/planner_drag.js`, `board.html` |
| Q12 | An empty lot has a dashed drop box, 52 px high. | An empty list had no height, so a horse could not be dropped in it. |

## 11. Review: bugs and speed (14 Dec 2026)

A second review of the planner, after phase 3. Two reviews ran: one of the server code, one of the script and the templates (in a browser). Each bug below has a test.

### Server bugs fixed

| # | Bug | Fix | Where |
|---|---|---|---|
| R1 | A drop from a stale tray (the horse was on the board already) gave an Undo that deleted the horse's row. | Undo puts back the row that was there. | `views.board_place` |
| R2 | Two drops of the same horse at the same time could make two rows. | `place` locks the horse first. | `planner.place` |
| R3 | A new board (from lots or the week plan) added a horse a second time when it was planned in no lot. | The start skips horses on the board already. | `board._start_rows` |
| R4 | A copy of a board lost a horse that was in a one-day lot (the one-day lot is not copied). | The horse goes into its standing lot. | `board._rows_from_copy` |
| R5 | One-day lots were offered as standing lots: the horse's training form, Add horses, Move to lot, Add lot to board, the week plan, the Plan tab. | These lists show standing lots only. | `forms`, `plan`, `views` |
| R6 | Add horse to a lot made a second row for a horse planned in no lot. | It moves the no-lot row into the lot. | `board.add_horses` |
| R7 | A Done row in no lot could be moved into a lot. | Refused: only planned work moves. | `planner.place` |
| R8 | The Overview and the horse's Training card did not show a horse planned in no lot. | Both show it, as "No lot". | `overview.today_block`, `horse.training_card` |

### Script and template bugs fixed

| # | Bug | Fix |
|---|---|---|
| R9 | When the board did not refresh after a save, the board stayed dimmed and took no taps. The message said "not saved", but it was saved, and there was no Undo. | The board is never left dimmed. The message says the save and the refresh apart, with Undo. |
| R10 | Each move and each Undo added an entry to the browser history. | The refresh does not push the address (`hx-push-url="false"` on the planner). |
| R11 | On a computer, a second tap on the same grip did not stop the choice. | The drag has its own class (`is-drag-chosen`); the chosen horse is kept in the script. |
| R12 | After "Put here" or Undo, the keyboard focus went to the top of the page. | The focus goes to the moved horse's grip. |
| R13 | Drag stayed on when the window became narrow, and stayed off when it became wide (PL4). | Drag follows the width (`matchMedia`). |
| R14 | "Choose where X goes" stayed 10 seconds after the choice, and took the place of the last move's Undo. | It is a hint in the planner, not a message, and goes with the choice. |
| R15 | With no script, each grip was a button that did nothing. | The grips show when the script has started. |
| R16 | A comment in `board.html` over two lines showed as text on the page. | Two one-line comments. |

### Speed

119 horses on today's board, 7,000 records. The times are for the whole page on the server.

| Page | Before | After | What changed |
|---|---|---|---|
| Board, By lot | 245 ms, 35 queries | about 185 ms, 30 queries | The per-row "Move to" forms are gone (Move or give, drag and tap then tap do it). Each row's links are made from one pattern, not 18 `{% url %}` look-ups a row (2,137 on the page). The lot members are read in one query. |
| Board, By rider | not measured | 150 to 180 ms | The same row links. |
| Board, Riders × lots | not measured | 135 to 170 ms | The same row links. |

Tests: 7 more server tests (`ReviewFixTests`), and the browser test has 24 checks (5 more).
