# Locations page: UI fixes plan

**Goal:** Make the Locations page easier to read and to use on a computer, and make the Usage tab useful.
**Scope:** `templates/locations/location_list.html`, `_site_board.html`, `partials/preview.html`, `static/js/locations_board.js`, `static/js/location_map.js`, `core/views/locations.py` (`LocationListView` and the usage helpers).
**Status:** Built. `docs/LOCATIONS_FILTERS_PLAN.md` follows this plan: it moves the site choice and the view switch into one top bar, makes Usage a view, and adds All sites and a Fields, Barns, All filter.

---

## 1. The problems

| # | What the user sees | Cause |
|---|---|---|
| 1 | The spacing in the rail is mixed. The detail header has no space above the back link. The capacity ring aligns with the back link, not with the name. "Grazing" and "In use" say the same thing twice. | `.loc-sheet-head` has no top padding in the rail. The ring sits in the same row as the back link. The site title is 22 px and the detail title is 20 px. |
| 2 | To change the site, a "Sites" panel replaces the whole rail. It looks like a new page. | The rail clips its corners, so the old design put the list of sites in the rail in place of a dropdown. |
| 3 | When you point at a row, you cannot see which field on the map it is. | The hovered shape gets only 2 px more stroke. Fields share edges, so the change is almost invisible. A shape on the map does not light its row. |
| 4 | When you leave the page and come back, it opens on a different site, with no location open. | The page saves no choice. The site comes from the URL, then the dashboard's site, then a default. |
| 5 | The "Rest & rotation" strip is on the Locations tab. It is usage data. | It was put in the rail. |
| 6 | The Usage tab tells you little. It shows one bar per location and the words "226 days tracked". | It shows only totals. It does not show the state now, which locations are ready, or when each location was rested. It also counts days in the future: an open period counts to 31 December. |

## 2. What changes

### 2.1 Spacing (problem 1)

1. The detail header in the rail gets the same top padding as the list header (16 px).
2. Both headers use one structure, so the rail does not jump when you open a location:
   - a small top row (28 px): "Site" in the list, the back link in the detail;
   - the title, 20 px, in both;
   - the facts under the title.
3. The ring aligns with the title and the chips, not with the back link.
4. One gap scale: 4 px back link to title, 8 px title to chips, 12 px chips to bar.
5. The "In use" chip goes. "Grazing" already says it.

### 2.2 Site dropdown (problem 2)

1. The site name in the rail header opens a **dropdown menu** under it. The rail stays as it is.
2. The menu shows each site with its number of locations, how many are on the map, and its horses. The current site has a mark.
3. "+ Add a location" stays at the end of the menu.
4. Keyboard: Enter or Space opens the menu. The arrow keys move between sites. Escape closes the menu. A click outside closes it.
5. Each site is an ordinary link. Without JavaScript the link still works.
6. The Usage tab uses the same dropdown.

### 2.3 Clearer hover (problem 3)

When you point at a row, a rest bar or a badge, **or at a shape on the map**:

| Part | Change |
|---|---|
| The shape | Comes to the front. A dark outline (4.5 px) with a white edge. A fuller fill. |
| The other shapes | Fade (lighter fill and outline) while you point. |
| The badge | Comes to the front. A dark ring. |
| The name | Shows under the badge, white on dark, also when the map hides names because there is no room. |
| The row in the rail | The app's hover tint (docs/HOVER_AND_SELECTED_PLAN.md). The rail scrolls to the row when you point at its shape. Until December 2026 it also had a strong edge on its left side; no other part of the app had that edge, so it was removed. |

When you stop, the open location stays lit.

### 2.4 Remember where you were (problem 4)

| What | Where it is kept | How long |
|---|---|---|
| Site | The server (the session) | Until you sign out |
| Map or Cards | The server (the session) | Until you sign out |
| Usage period (3 months, 6 months, year) | The server (the session) | Until you sign out |
| Open location, sort, filter | The browser tab (`sessionStorage`), per site | Until you close the tab |

The URL always wins. `?site=` and `?view=` change the saved choice. The menu "Locations" link opens the page where you were.

A new URL value `?open=<location pk>` opens a location in the rail. The Usage tab uses it.

The tab (Locations or Usage) is not kept: the "Locations" link always opens the board.

### 2.5 Move "Rest & rotation" (problem 5)

The strip goes from the rail to the Usage tab. Each bar is a link: it opens the board with that location open.

### 2.6 A useful Usage tab (problem 6)

The Usage tab shows **one site at a time**, with the same site dropdown. From top to bottom:

1. **Period**: 3 months, 6 months or a year. The line under it says which dates, for example "1 January to 6 December 2026".
2. **Four facts about now**:
   - *Ready for horses*: empty ground rested 14 days or more, with names.
   - *Recovering*: rested ground under 14 days, and when the next one is ready.
   - *Grazing*: ground with horses now, horses and spaces, and how many are over capacity.
   - *Rested in this period*: the part of the grazing days that was rest.
3. **Rest & rotation**: the strip from the rail.
4. **One row per location** (barns are not on this tab):
   - the name (a link to the location's own Usage tab);
   - the state now, with days ("Grazing 60 days", "Rested 14 days", "Hay 60 days");
   - a **timeline** of the period: a coloured band for each land use, in date order, with month marks above. Days with no record stay empty. This shows when each location was rested;
   - days grazed, days rested and the rest share.

On a phone each row shows the name and state on one line, the timeline under them, and the totals under that.

### 2.7 Days in the future (bug)

The usage helpers stop counting at today. Before this change, an open period in the year view counted every day to 31 December. The location's own Usage tab had the same fault. Percentages use the days so far, not 365.

## 3. Rules kept

- The board and the phone map read one payload (`board.map_locations`).
- Site links are ordinary boosted links with no `hx-select` of their own.
- One site gets no site switch.
- A barn has no land use: no bar, no Usage row.
- The phone keeps its own site menu in the app bar.

## 4. Tests

- Spacing and chip: the preview has no "In use" chip; the rail detail header has its top padding class.
- Dropdown: the menu is in the rail header; the links keep `?view=map&site=`; no rail takeover panel; one site gets no menu.
- Remember: a `?site=` visit saves the site; a visit with no site opens the saved site; an unknown saved site falls back; `?view=cards` is saved; the usage period is saved; `?open=` passes a valid pk only.
- Usage: one site at a time; the four facts count right; the timeline segments have the right positions; no barn; days stop at today; the year test moves to a past year.
- JS unit tests: the pure helpers for the timeline and the board state keys.
- Browser check: hover from a row and from a shape, the dropdown, leaving and coming back.
