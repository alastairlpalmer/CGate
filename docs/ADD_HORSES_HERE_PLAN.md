# Add horses here: plan

**Goal:** From a location, put any horse of the yard into it, in the pop-up sheet.
**Scope:** The "Log arrival" form of a location (`core.views.locations.log_arrival`, URL `locations/<pk>/arrive/`) and the links that open it.
**Status:** Built.

---

## 1. The problem

| What the user does | What happens before this change | Why it hurts |
|---|---|---|
| Opens a barn on the Locations board and clicks "Log an arrival here". | A full page opens. It lists only horses with **no** location. | A horse in a field cannot go into the barn from here. The user must find the horse, open it, and use Move. |
| Fills in the form. | The page replaces the board. Save goes to the location page. | The user loses the board, the map and the selected location. |

## 2. What changes

1. **Every active horse is in the list**, except the horses that are already in this location. The list has two groups:
   - **Not in a location.** These horses *arrive*. They need an owner and a rate, as before.
   - **In another location.** These horses *move* here. Each horse keeps its owner, its rate and its expected departure date, as "Move horses" does.
2. **A search box** above the list finds a horse by its name, its owner or its location ("bottom" finds every horse in Bottom field).
3. **The form opens in the shared pop-up sheet.** The board, the location page and the horse list stay below it. Save closes the sheet, refreshes the page below and shows the message. A direct visit to the URL still gets a full page.
4. **New name: "Add horses".** The form now does arrivals and moves, so "Log arrival" was no longer true. The sheet title is "Add horses to <location>". The button says how many horses it adds.
5. **Barns: choose the stable.** When the location is a barn with stables, the form shows the stable picker. A stable is for one horse at a time: with two or more horses ticked, the picker is off and says why.
6. **From a stable:** the stable panel ("Put a horse here") gets a link "Bring a horse from another location". It opens the same sheet with that stable already chosen.

## 3. Field rules

| Field | Shown when | Required when | Used for |
|---|---|---|---|
| Horses | Always | Always (one or more) | Both groups |
| Owner | A horse with no location is ticked | A horse with no location is ticked | Arrivals only |
| Rate | A horse with no location is ticked | A horse with no location is ticked | Arrivals only |
| Date (Today / Pick a date) | Always | Always | Arrival date and move date. Not in the future. |
| Stable | Barn with stables | Never | One horse only |
| New rate for horses that move | "More options", a horse in another location is ticked | Never | Moves only. Empty: each horse keeps its rate. |
| Expected departure | "More options", a horse with no location is ticked | Never | Arrivals only. Moves keep their own date. |
| Notes | "More options" | Never | Both |

The owner fills in by itself when every ticked horse with no location has the same owner on record. The user can change it.

The server decides arrive or move from the database at save time, not from the page. A horse that someone placed a moment ago moves; a horse that someone departed a moment ago arrives (and then needs an owner and a rate).

## 4. Rules kept from today

- **A move must start after the stay it ends.** A horse that came to its location today cannot move today. The list shows it, not ticked and not tickable, with the reason (same as "Move horses").
- **Permissions.** The view needs `locations` full, as before. Moving a horse is the `horses` feature, so the "In another location" group shows only for a user with `horses` full too. The server limits the choices the same way.
- **Archived location.** No new horses. The sheet closes and the message says why.
- **Partial success.** Each horse saves in its own savepoint. If some fail, the others save and each failure is named. If none save, the form stays open with the reasons.
- **One stable, one transaction.** With a stable chosen, the placement and the stable save together: a stable that is taken undoes the move.
- **Undo** on the message of the moved horses puts them back (`group_move_undo`). Arrivals have no undo, as before.
- **Warnings** as the other flows: a rate that is wrong for the type of location, and a location over its limit.

## 5. Entry points

| Where | Before | After |
|---|---|---|
| Locations board, empty location: first button | "Log arrival", full page | "Add horses", pop-up |
| Locations board, location with horses: link under the horses | "Log an arrival here", full page | "Add horses here", pop-up |
| Location page: "Log Arrival" menu, "Existing Horse" | Full page | "Add horses" menu, "Horse on the yard", pop-up |
| Horse list, empty location group | "Log an arrival", full page | "Add horses", pop-up |
| Stable panel (barn plan) | None | "Bring a horse from another location", pop-up with the stable chosen |

## 6. Tests

`core/tests/test_location_add_horses.py`:

- The pop-up gets the partial only. A direct visit gets the full page.
- The list has both groups and leaves out horses already here and inactive horses.
- A mixed save: the new horse arrives with the chosen owner and rate; the placed horse moves with its own owner and rate; its old stay ends the day before.
- Moves alone need no owner or rate.
- Arrivals with no owner or rate stay in the form with the error.
- "New rate" changes the moved horses only.
- A horse that came to its location today is not tickable, and a forced post moves nothing.
- A user without `horses` full does not see or move placed horses.
- Barn: one horse and a stable saves the stable; two horses and a stable is refused; `?stable=` chooses the stable.
- Archived location in the pop-up: 204 and the message.
- Every entry point opens the pop-up.

`core/tests/test_htmx_lint.py` checks the `hx-select` and `hx-push-url` rules on every new trigger.
