# Locations page: a compact layout, and the Fields | Barns | All filter on the map

Date: 6 December 2026. Status: built (6 December 2026).

This plan follows `docs/LOCATIONS_FILTERS_PLAN.md` (PR #403). It changes sizes and where one control is. It does not change the data or the views.

---

## 0. Summary

**The request:** "That UI all feels very large/inflated. Fix that and run a few rounds of bug fixes and improvements", "particularly around filtering the view for barns versus fields, on the maps if possible".

**What changes:**

1. **The kind filter goes on the map.** [Fields | Barns | All] is a small control in a corner of the map, on a computer and on a phone. The list beside the map, and the sheet on a phone, lose a row.
2. **The map follows the filter.** The other kind is pale, its names go away, and a click goes through it. When nothing of the chosen kind is in view, the map moves to it.
3. **A compact rail.** The head, the search row and each location in the list are smaller. The board fills the window.
4. **A compact phone.** In **Cards** and **Usage**, the top bar is one row and the tools are one row. In the map's sheet, the rows and buttons are smaller.

---

## 1. What was too large

Measured at 1440 × 900, at the computer's default text size (`UserProfile.display_size` medium: the root is 14 px), and on an iPhone 13 (390 px wide).

| Part | Before | After |
|---|---|---|
| Rail head (filter and the line under it) | 97 px | 45 px |
| One location in the rail | 69 px | 58–62 px |
| The board's height | the window less 12 rem, at most 46 rem | the window less 7 rem, at most 64 rem |
| Phone **Cards**: rows of controls over the first card | 4 | 2 |
| Phone sheet: one location | 62 px | 54 px |
| Phone sheet: the action buttons | 52 px | 40 px |

The text of the rail uses px, as the rail did before, so that the medium text size does not make it too small.

---

## 2. The kind filter on the map

`templates/locations/_kind_filter.html` has a third form, `on_map`. It is a group of 3 buttons, with `aria-pressed`, in a white pill.

- **On a computer** it is at the top right of the map (`_site_board.html`).
- **On a phone** it is at the top left (`_phone_map.html`). **Fit** and **Map** are at the top right there.
- **A site with no map** keeps the filter in the rail or the sheet, as before.
- **Cards** keeps its filter in the tools row.

One choice applies to the map, the list and **Cards**. The page keeps it in `localStorage`, as before (`static/js/locations_board.js`, `static/js/locations_mobile.js`).

On a touch screen each part is 34 px high, not 28 px.

**All sites:** the name of the site in view is at the middle of the top edge of the map. When the map is narrower than 44 rem, the name goes under the filter (a container query on `.loc-board-map` and `.loc-phone-map`).

**Fit:** when the map fits a site, it keeps the shapes clear of the filter (`fitPadding` in `static/js/location_map.js`).

---

## 3. What the map does with the other kind

When **Fields** or **Barns** is chosen:

- The shapes of the other kind are pale. A click and a hover go through them (`paintKind`).
- The other kind has no badge and no name on the map (`place`). A location that is open stays on the map.
- The map's key shows the colours of grass. With **Barns** the key is hidden.
- When no shape of the chosen kind is in view, the map moves to it (`showKind`). On **All sites** it goes to the site in view if that site has the kind, or else to the first site that has it. On one site it goes back to the whole site.

---

## 4. The board on a computer

- **Rail head:** the filter left the head. The line under it ("11 fields · 9 on the map · 2 ready") and the horses chip are on one row.
- **Search row and list:** less padding, smaller text, and less space between the locations.
- **Board height:** `min(calc(100dvh - 7rem), 64rem)`. It stopped 8 rem short of the bottom of the window before.
- **Detail:** the action buttons are 40 px, not 52 px.

---

## 5. The phone

**Cards and Usage:**

- **Top bar:** the title, the site button and the view switch are on one row. The view switch shows its icons only, with the names for a screen reader. The site button has no pin. On a screen narrower than 390 px, the switch goes to a second row.
- **The title stays.** The phone has no section bar (`docs/MOBILE_APP_PLAN.md`, C1), so the page keeps its title. Only the horse list hides its title.
- **Tools row:** the kind filter and the sort buttons are on one row. The kind filter shows no counts there, and the sort buttons show their icons only.

**The map's sheet:**

- The kind filter is on the map, so the sheet has one row of controls fewer.
- The rows, the filter, the sort buttons and the action buttons are smaller.
- **Full sheet:** it stops `max(6%, 3.75rem)` from the top, so that it does not cover the filter on the map.

---

## 6. Bugs found and fixed in the review rounds

| # | Bug | Fix |
|---|---|---|
| 1 | With the sheet full, the sheet covered half of the filter on the map. | The full sheet stops at least 3.75 rem from the top. |
| 2 | On a narrow map, the All sites name and the filter were on top of each other. | Under 44 rem, the name goes under the filter. |
| 3 | **Fit** put shapes under the filter. | The fit keeps a margin under the filter. |
| 4 | **Barns** on a map that showed no barn gave an empty map. | The map moves to the chosen kind (section 3). |
| 5 | A pale shape still took a click and showed a hover. | A pale shape lets the click go through. |
| 6 | With **Barns**, the key showed the colours of grass. | The key is hidden with **Barns**. |
| 7 | On a phone, the view switch went to a second row under the title. | The site button has no pin on a phone. The bar is one row from 390 px. |
| 8 | At the medium text size, the new rail text in rem was too small. | The rail text uses px. |
| 9 | 2 map tests in `core/tests/test_location_map.py` failed at random in a parallel run, on main too. The geometry cache key is the pk and `boundary_updated_at`. A test database gives a new location the pk of one from an earlier test, and a test boundary has no time, so one test read the other's polygon. | `core.boundary_import.clear_geometry_caches()`, called at the start of the map tests. The app does not need it: every boundary write sets the time, and a real pk is not used again. |

---

## 7. Not changed

- **"0/8 horses" and "0 of 7 stables" on the same barn.** The first is the barn's capacity. The second counts the stables in use, and one stable is out of use. To make them agree would change what capacity means in all the app. That is a separate decision.
- **The stylesheet budget.** `static/css/styles.css` is 44,876 bytes after gzip. The limit is 45,000 (`core/tests/test_phone_speed.py`). To fit, this work joined some rules that were the same. The next change to the stylesheet must make space, or move CSS that can load later.

---

## 8. Tests

- `core/tests/test_locations_filters.py`: the filter is on the map, and not in the rail or the sheet, when the site has a map. With no map it stays in the rail.
- `core/tests/test_locations_board.py`: the rail head counts the fields on one line ("5 fields · 4 on the map · 2 ready").
- `core/tests/test_locations_page_ui.py`: on a phone the top bar keeps its title, the view switch shows icons, and the site button has no pin.
- `e2e/tests/locations_filters.js`: in a browser, the filter on the map hides the badges of the other kind, on a computer and on a phone.
