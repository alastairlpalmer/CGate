# Locations page: a compact layout, and a Fields | Barns | All filter that sets what the map shows

Date: 6 December 2026. Status: built (6 December 2026). Changed after review on 7 December 2026: sections 9 and 10. Changed on 24 December 2026: section 11.

This plan follows `docs/LOCATIONS_FILTERS_PLAN.md` (PR #403). It changes sizes and where one control is. It does not change the data or the views.

---

## 0. Summary

**The request:** "That UI all feels very large/inflated. Fix that and run a few rounds of bug fixes and improvements", "particularly around filtering the view for barns versus fields, on the maps if possible".

**What changes:**

1. **A small kind filter.** [Fields | Barns | All] is a small pill: at the top of the rail on a computer, and on the map on a phone (section 9 moved it off the computer's map).
2. **The map shows the chosen kind only.** Fields shows fields only and Barns shows barns only (section 9). The map frames the chosen kind when the filter changes (section 11).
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

## 2. The kind filter: a small pill

`templates/locations/_kind_filter.html` draws the pill for 2 contexts: `small` and `on_map`. It is a group of 3 buttons, with `aria-pressed`, in a white pill (`.loc-kind`, `.loc-kind-item`).

- **On a computer** it is at the top of the rail, above the line that counts the locations (`_site_board.html`, `small`). The same pill is there when the site has no map.
- **On a phone** it is at the top left of the map (`_phone_map.html`, `on_map`, `.loc-map-kind`). **Fit** and **Map** are at the top right there. A phone site with no map keeps the filter in the sheet.
- **Cards** keeps its filter in the tools row.

One choice applies to the map, the list and **Cards**. The page keeps it in `localStorage`, as before (`static/js/locations_board.js`, `static/js/locations_mobile.js`).

On a touch screen each part is 34 px high, not 28 px.

**All sites on a phone:** the name of the site in view is at the middle of the top edge of the map. When the map is narrower than 44 rem, the name goes under the filter (a container query on `.loc-phone-map`).

**Fit on a phone:** when the map fits a site, it keeps the shapes clear of the filter (`fitPadding` in `static/js/location_map.js`).

---

## 3. What the map does with the other kind

When **Fields** or **Barns** is chosen, the other kind is not on the map:

- Its shapes are clear, and a click and a hover go through them (`paintShapes`, `paintKind`). They stay in the map's group, so the open location always shows.
- It has no badge and no name (`place`).
- A change of the filter frames the chosen kind at once, as **Fit** does (`inFrame`, `siteBounds`, section 11). **All** frames the whole site. A frame of one kind stops at zoom 18, so one small barn does not fill the map.
- The map's key shows the colours of grass. With **Barns** the key is hidden. If no barn of the site is on the map, a line takes the key's place: "No barn is on the map. To put a barn on the map, open it and select Edit." (`data-map-none`, the view's `barns_mapped`). A phone does not show this line: its sheet lists the barn under "Not on the map".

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

- **"0/8 horses" and "0 of 7 stables" on the same barn.** This was not a separate decision, as first written here. A barn's capacity was always meant to be its number of stables in use. The two did not agree because one path did not keep them in step. Section 9 fixes it.
- **The stylesheet budget.** `static/css/styles.css` is 44,866 bytes after gzip (after section 9). The limit is 45,000 (`core/tests/test_phone_speed.py`). To fit, this work joined some rules that were the same. The next change to the stylesheet must make space, or move CSS that can load later.

---

## 8. Tests

- `core/tests/test_locations_filters.py`: the pill is at the top of the rail and on the phone's map, and not on the computer's map or in the sheet. With no map, it is in the rail and the sheet. The map's line for "no barn on the map".
- `core/tests/test_locations_board.py`: the rail head counts the fields on one line ("5 fields · 4 on the map · 2 ready").
- `core/tests/test_locations_page_ui.py`: on a phone the top bar keeps its title, the view switch shows icons, and the site button has no pin.
- `core/tests/test_barns.py`: the barn's capacity follows a stable saved or deleted from anywhere, a typed capacity gives way to the stables, and the migration puts right a barn saved before.
- `e2e/tests/locations_filters.js`: in a browser, the pill at the top of the rail, and Barns shows no shape and no badge of a field, on a computer and on a phone.

---

## 9. Changes after review (7 December 2026)

**The request:** "make the barn capacity match the stables count", "I like the new size of the Fields/Barn/All filter and still think it should be on the left hand side panel, at the top of the section", and "could it filter out the fields from the map, or the other way round?"

| # | Change | Where |
|---|---|---|
| 1 | **Barn capacity = stables in use, from every path.** A stable saved or deleted anywhere (the barn's page, the admin, a script) now sets the barn's capacity. A barn with stables ignores a typed capacity. A barn with no stables keeps the number it was given. Migration `0078_sync_barn_capacity` puts right the barns saved before. | `Stable.save`, `Stable.delete`, `Location.save` (`core/models.py`), `stables_in_use` (`core/stables.py`) |
| 2 | **The pill is at the top of the rail** on a computer, at the size it had on the map. The computer's map has no filter. The phone keeps the pill on its map, because a phone has no rail. | Section 2 |
| 3 | **The map shows the chosen kind only.** It was pale before. This change also moved the map to frame the kind; section 10 took that out. | Section 3 |

**Why the barn showed 0/8 beside "0 of 7 stables":** the barn's page sets the capacity when a stable changes (`core.stables.sync_barn_capacity`). The admin's stable list and a script did not call it. The dev data had a stable taken out of use in that way.

---

## 10. The map stays still (7 December 2026; replaced by section 11)

**The request:** "keep the map still when changing the filter".

- A change of Fields, Barns or All does not move the map, on a computer or on a phone. `frameKind` is gone.
- **Fit** still frames the chosen kind, so a person who wants the barns in view selects **Barns**, then **Fit**.
- If nothing of the chosen kind is in view, the map stays where it is. With **Barns** and no barn on the site's map, the line at the bottom of the map says so.
- `e2e/tests/locations_filters.js` checks that the map's pan and zoom are the same before and after a change, on a computer and on a phone.

---

## 11. The map frames the choice (24 December 2026)

**The request:** "The switch from BARNS to ALL does not pop out all locations onto the map... it instead leaves the view as barns only."

- **Why it happened:** the page opens on the last choice. With **Barns**, that is a close view of the barns. Section 10 then kept that view, so **All** drew the fields outside the frame. A reload or **Fit** brought them back.
- **Now:** a change of Fields, Barns or All frames the kind shown at once, on a computer and on a phone. This replaces section 10.
- The board sends the kind again after each load. If the kind is the same, the map keeps the person's view.
- **Horses win over the land use.** A location can say "Rested" or "Hay" with horses on it: a move dated on or before the day that land use began does not change it. The map then showed no horses for that location, and hid its badge on a busy site, but **Cards** showed them. The map, the list and the detail now show the horses and the capacity (`sites_overview`, `location_preview`).
