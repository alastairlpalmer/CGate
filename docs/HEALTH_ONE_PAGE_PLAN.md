# Health on one page

**Request (31 December 2026):** put all Health items on one page, without the
drop-down in the sidebar. Manage them from a bar or buttons at the top.
**Status:** built.

## Before

- Health was a third level in the sidebar: Yard, then Health, then Farrier, Vet
  and Conditions. Three clicks to a list, and the branch opened and closed.
- The records were on four pages. Two of them had two tabs, Farrier had three.
- Each list also had a second, older page with no tabs (for example
  `/health/vaccinations/`). Links from a horse and **Cancel** opened those.

## Options

| | Option | For | Against |
|---|---|---|---|
| A | One long page with every list | Nothing to select | Thousands of rows, slow on a phone, and the last list is far down |
| **B** | **One page with a tab for each kind** | One menu link. Each list is one tap from each other list. Only one list loads | Six tabs need two lines on a phone |
| C | Tiles on the overview that open each list | Large targets | To go from one list to another you go back first |

**Decision: B.** A person uses one list at a time, which is what tabs suit
([Nielsen Norman Group, Tabs Used Right](https://www.nngroup.com/articles/tabs-used-right/)).
The same source advises one line of tabs. On a phone we keep two lines of
three buttons, because a phone test in December 2026 found that six in one line
went off the screen.

## What it does

| Tab | Address | Inside |
|---|---|---|
| Overview | `/health/` | Figures, Overdue, Due in 30 days, Vet timeline, Active conditions |
| Vet visits | `/health/?type=vet_visits` | |
| Vaccinations | `/health/?type=vaccinations` | |
| Farrier | `/health/farrier/` | A switch: Records, Visits from the farrier's phone, Farrier's list |
| Worming | `/health/?type=worming` | A switch: Worming, Egg counts |
| Conditions | `/health/?type=conditions` | The Kind filter, and the kind and body part of each condition, came from the older page |

- **One Add button** for the open tab, beside the title. It shows only to a role
  with full access to Health.
- **Farrier keeps its addresses**, because its parts have different access rules
  (Health for the records and the list, Charges for the visits).
- **A role with Charges and no Health** cannot open Health. It keeps the
  **Farrier** link in the menu, with no Health tabs.
- **Breeding stays in Manage.** It has its own access area.
- **Old addresses open the tab**, with their filters: `/health/vet/`,
  `/health/conditions-and-worming/` and the five older lists.

## The due lists (feedback, 31 December 2026)

The due lists were hard to read. The Farrier tab had 45 red buttons in no
groups. The Overview had a row for each horse, with the same type, detail and
date on each row.

Now each job has **one line for each due date**: how late, the date and the
number of horses. A line with up to 3 horses has a button for each. A longer
line is closed and names the first 3. Open, each horse is a button that records it, and **Record these**
records all the horses of the line. The Overview and the Farrier tab use the
same card (`health/partials/_due_card.html`, `attention.due_section`).

## Where it is in the code

- `templates/health/_header.html`: the title, the Add button and the tabs.
- `health/views.py`: `HEALTH_TABS`, `health_tab_url`, `health_dashboard`, `health_tab_redirect`.
- `core/nav.py`: all of `/health/` is the Health link, but Breeding.
- Tests: `health/test_health_hubs.py`, `e2e/tests/phone_screens.js`.
