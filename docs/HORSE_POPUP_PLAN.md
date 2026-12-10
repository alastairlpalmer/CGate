# A horse's record in the pop-up, from Locations (Dec 2026)

## 1. The problem

On the Locations page you open a field and you see its horses. When you
select a horse, Cgate opens the full horse page. To go back to the field,
you go back one page and the Locations page loads again. To read three
horses, you load six pages.

## 2. What we built

A horse named on the Locations page opens its record in the pop-up sheet
over the page. The Locations page stays below the sheet, with the same
site, view, map and open field.

| Where the horse is named | What opens |
|---|---|
| The horse list of a field or a barn (rail on a computer, sheet on a phone) | The record in the pop-up |
| Horses turned out on a field for the day | The record in the pop-up |
| The sheet of a stable, in a barn | The record, in the same sheet (the stable sheet changes to the horse) |
| A location's own page: the horse list, and the horse names on the History tab | The record in the pop-up |

The record is the one the horse list shows in its side pane
(`core.views.horses.horse_preview`, `templates/horses/partials/preview.html`):
the photos, the owner, what is due, the actions and the timeline.

In the pop-up:

- The title of the sheet is the name of the horse.
- The foot of the sheet has **Close** and **Open full profile**.
- A horse with no photo shows its small round picture beside the name, not
  a large empty photo block.
- An action (Move, Add record and others) loads its form into the same
  sheet. **Close** goes back to the Locations page.
- **Depart** goes back to the page under the sheet (the field you came
  from), not to the horse page. The sheet closes and the message has
  **Undo**.
- The phone's Back button closes the sheet.

## 3. How it works

- Each horse link keeps its `href` on the horse page, so without
  JavaScript (or with a middle click) it is an ordinary link.
- Each link also has the pop-up attributes:
  `hx-get="{% url 'horse_preview' pk %}" hx-target="#popup-body"
  hx-select="unset" hx-swap="innerHTML" hx-push-url="false"
  data-popup-title="<name>"`. `static/js/popup.js` opens the sheet.
- `horse_preview` answers a request for the side pane
  (`HX-Target: horse-preview-body`) and a request for the pop-up
  (`HX-Target: popup-body`, `is_popup_request`). Any other request goes to
  the horse page.
- In the pop-up, the view sets `in_popup` and `depart_next`. `depart_next`
  is the page under the sheet (`request.htmx.current_url_abs_path`). It is
  empty when that page is on a different host; then Depart uses the
  record's own address, as before.
- The side pane on the horse list does not change.
- The horse rows on the Locations page use the app hover (`hover-tint`)
  and the pressed tint (`chosen-tint`), see `HOVER_AND_SELECTED_PLAN.md`.

## 4. Tests

- `core/tests/test_horse_popup.py`: the pop-up gets the record, the foot,
  no empty photo block, actions in the same sheet, Depart back to the page
  under the sheet (never to a different host), the side pane as before,
  and every horse link on the Locations screens.
- `core/tests/test_horse_preview.py`: the side pane, unchanged.
- `e2e/tests/horse_popup.js` (browser test, on a computer and on a
  phone): the title, the foot, the URL does not change, Close, Move in the
  same sheet, and Back on a phone. `e2e/lib.js` now gives every test a
  stand-in for the map tiles before sign-in, because the dashboard can
  show a map.
- Checked by hand in a browser: a horse from a stable sheet, and Depart
  back to the Locations page.

## 5. Next steps (not built)

- Previous and next arrows in the sheet, to step through the horses of
  the open field without closing the sheet.
