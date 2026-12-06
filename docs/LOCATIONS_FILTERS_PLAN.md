# Locations page: one top bar, a site choice with "All sites", and a Fields | Barns | All filter

Date: 6 December 2026. Status: built (6 December 2026). Section 10 says what changed while it was built.

This plan follows `docs/LOCATIONS_PAGE_UI_PLAN.md` (PR #398). It changes how the page is organised. It does not change the data.

---

## 0. Summary

**What changes:**

1. **One switch for the view.** Today the top bar has 2 switches: [Locations | Usage] and [Map | Cards]. They become 1 switch with 3 parts: **[Map | Cards | Usage]**.
2. **The site choice moves up.** It leaves the rail and goes into the top bar, as a small button: "📍 Somerford ▾". Its menu gets **All sites** at the top.
3. **All sites on the map.** The map stays on a close view of one site. When you point at (or select) a field or barn of another site, the map moves smoothly to it.
4. **A filter in the rail: [Fields | Barns | All].** It goes where the site name is now (your yellow squares). Each part shows a count.
5. **"Fields", not "locations", for the land.** In the rail and in Cards, the land rows are called fields. Barns are called barns.

**Mock-ups:** 2 pictures went with this plan in the planning chat (the board with the new bar and filter, and the site menu with All sites). They are not in the repository; the browser test `e2e/tests/locations_filters.js` takes the same screenshots of the built page.

**Decisions (section 9):** agreed. Fields in lists only; the filter starts on All; fields before barns.

---

## 1. The page today, and what is wrong

| # | Today | The problem |
|---|---|---|
| 1 | 2 switches: [Locations \| Usage] and [Map \| Cards]. | Two controls answer one question: "what do I look at?". "Locations" is also the name of the page, so the tab name says nothing. |
| 2 | The site name is a large heading in the rail. | It is a choice for the whole page, but it looks like a part of the map pane. Cards ignores it, and Usage has its own copy of it. |
| 3 | One site at a time. | A yard with 3 sites cannot see all its horses' places in one list. |
| 4 | Fields and barns are mixed in one list. | A barn has stables, not grass. "Longest rested" and "9 of 11 on the map" do not apply to a barn. |
| 5 | A location with no site is not on the Map or in Usage. | It shows only in Cards. A person can lose it. |

Also found in the survey (I will fix them in the same work):

- A click on empty map ground closes the open location, then reloads the page 300 ms later (`static/js/location_map.js:256-277`). I will confirm this in a browser first.
- The `tab=map` branch in `LocationListView` (`core/views/locations.py:613-629`) can never run. I will remove it.
- The page has 2 `<h1>` elements on the board: the page title and the site name. After the change it has 1.

---

## 2. The new top bar

### 2.1 Layout on a computer (1024 px and wider)

One row, not two. The board gets back the height of one row.

```
┌────────────────────────────────────────────────────────────────────────────┐
│ Locations   [📍 Somerford ▾]                     [🗺 Map | ▦ Cards | ▮ Usage] │
└────────────────────────────────────────────────────────────────────────────┘
```

- **Left:** the page title, then the site button. Together they read "Locations · Somerford", like a path.
- **Right:** the view switch, above the right edge of the map.
- The same bar is on all 3 views. Only the part below it changes. A person always finds the 2 controls in the same place.

### 2.2 The view switch [Map | Cards | Usage]

- It uses the switch that the page has now (`.segmented`, with its sliding mark). Only a third part is added.
- The address is `?view=map`, `?view=cards` or `?view=usage`.
- The old address `?tab=usage` goes to `?view=usage`. Old links and bookmarks still work.
- The page remembers the last view (`locations.view` in the session). This now includes Usage. Today Usage is not remembered.
- With maps off (`LOCATION_MAPS_ENABLED` off), the switch has 2 parts: [Cards | Usage].

### 2.3 The site button

- Smaller than today: the height of the view switch (36 px), text 14 px, a map-pin icon, the site name, a chevron.
- The menu keeps what works now: each site with its horses and its counts, the arrow keys, Escape to close. Each item is a normal link, so it works without JavaScript.
- The menu gets **All sites** at the top, with the total of horses, and a line under it.
- The count line of each site changes from "11 locations · 9 on the map" to "9 fields · 2 barns · 9 on the map".
- If some locations have no site, the menu has a **No site** item at the end. This fixes problem 5.
- With only 1 site, there is no menu: the bar shows the site name as text, as today.
- "+ Add a location" stays at the end of the menu.

### 2.4 What the site choice does in each view

| View | One site | All sites |
|---|---|---|
| Map | As today. | See section 4. |
| Cards | **New:** only that site. Today Cards always shows all sites. | All sites, each in its own folding group, as Cards is today. |
| Usage | As today. | **New:** one part for each site, each with its own totals, one under the other. Barns are not in Usage (they have no grass), as today. |

One site choice now controls all 3 views. Usage loses its own site menu.

---

## 3. The rail: the Fields | Barns | All filter

### 3.1 The rail head

The site name leaves the rail head. The filter takes its place.

```
┌──────────────────────────────────────────┐
│ [ Fields 11 | Barns 2 | All 13 ]   25 🐴 │
│ 9 of 11 fields on the map · 2 ready      │
├──────────────────────────────────────────┤
│ [Filter fields…      ] [Most horses] [Longest rested] │
```

- The filter uses the button group of the phone sheet (`.loc-seg`), so the two shapes of the page look the same.
- Each part shows its count. A person sees "Barns 2" before the tap.
- The order is Fields, Barns, All, as you asked.
- The horses chip stays at the right. It counts the horses in the rows that show.
- If the site (or All sites) has no barn, there is no filter. The head then says "11 fields".

### 3.2 What each part shows

| | Fields | Barns | All |
|---|---|---|---|
| Rows | Fields only. | Barns only. | Fields, then barns, under a small heading each. |
| Line under the filter | "9 of 11 fields on the map · 2 ready to take horses" | "2 barns · 14 of 20 stables in use" | "11 fields · 2 barns · 11 on the map" |
| Search box text | "Filter fields…" | "Filter barns…" | "Filter by name…" |
| Sort buttons | Most horses, Longest rested | Most horses (Longest rested is not there: a barn does not rest) | Both. "Longest rested" sorts the fields part only. |
| Map | Barns dim, their labels hide. | Fields dim, their labels hide. | Nothing dims. |

- A dimmed shape stays on the map at low strength, so the person keeps the shape of the yard. It still responds to a click.
- The filter works in the browser. There is no page load, and the map does not move.
- The page remembers the last filter in the browser (`localStorage`, with the sort that the rail remembers now).
- The same filter is in Cards, next to Sort, with the same memory. It is not in Usage, because Usage has fields only.

### 3.3 A barn row is not a field row

"Treated differently" also means different facts in the row:

| Row of a field | Row of a barn |
|---|---|
| Rest state ("Grazing", "Rested"), days rested, hectares, a fill bar of horses to capacity. | "Barn", stables in use ("6 of 8 stables"), a fill bar of stables. No rest state, no hectares. |

### 3.4 The word "fields"

You asked to call the locations "fields". My recommendation (decision 1):

- **Call a field a field everywhere a list shows only fields, or counts fields.** Examples: "9 of 11 fields on the map", "Filter fields…", the Fields heading, "9 fields · 2 barns".
- **Keep "Locations" as the name of the page and the menu item.** The page holds fields and barns. If the page is called "Fields", a barn is in a page that has the wrong name.

The app has a rule (a test) that refuses "a field", "the fields", "each field" and similar words in a template, because a location can be a barn. The words above do not break the rule, because each one is about fields only. I will change the text of the rule to say this: "Field is correct where the list holds fields only."

---

## 4. All sites on the map

### 4.1 What the person sees

- **The first view:** a close view of one site, as today. The site is the last single site that the person looked at, else the default site of the yard.
- **The rail:** one part for each site, under a heading that stays at the top while the list scrolls: "SOMERFORD · 25 horses". The filter and the sort work in each part.
- **Point at a row:**
  - Its shape is in view: the shape lights up, as today. The map does not move.
  - Its shape is not in view: the pointer must stay on the row for 0.4 s. Then the map moves smoothly (0.6 s) to a close view of that site, and the shape lights up. A quick move down the list does not swing the map.
- **Select a row:** the details open, and the map always moves to the shape.
- **When the pointer leaves the list,** the map stays where it is. It does not go back. (A map that goes back and forth is tiring to watch.)
- **A small label on the map** says which site is in view: "Somerford". It changes when the map moves to another site.
- **Fit** fits the site that is in view, not all sites.
- **A site with no shape on the map** (California Farm and Colgate in the test data) has its rows under "Not on the map" in its part. Pointing at them does not move the map.
- **Reduced motion:** if the device asks for less motion, the map jumps. It does not slide.

### 4.2 Why not show all sites at once

Sites can be far apart. A view that holds all of them is so far out that each field is a dot. The close view of one site, with a smooth move, keeps every field large enough to read.

---

## 5. On a phone

- The map view keeps its shape: the map, with the sheet over it. The site button stays in the app bar, and its menu gets **All sites** and **No site**.
- The sheet gets the **[Fields | Barns | All]** filter on its top row, next to its title, in small text. It shows only when there are barns. The All/Occupied/Rested filter stays.
- The "Usage →" link in the sheet becomes a small switch with 3 icons, [Map | Cards | Usage]. Today a phone cannot get to Cards from the map.
- With All sites, a tap on a row moves the map to it (no pointer on a phone).
- Cards and Usage on a phone: the same top bar, stacked in 2 rows when the screen is narrow: the view switch, then the site button.

---

## 6. Every part that changes

### 6.1 Server

| File | Change |
|---|---|
| `core/views/locations.py` | `view` takes `usage`. `tab=usage` redirects. The site value `_all` means All sites. Cards and Usage read the site. Remove the dead `tab=map` branch. Counts of fields and barns for each site in the menu. |
| `core/dashboard/board.py` | A payload for all sites: the payloads of each site together, with the site on each row. Locations with no site become a "No site" group. No new database query: every site is built in one query now. |
| `core/views/_usage_board.py` | One block for each site with All sites. |
| Session | `locations.site` can be `_all`. `locations.view` can be `usage`. `locations.usage` does not change. New: `locations.last_site` (the last single site), for the first view of All sites. |

### 6.2 Templates

`location_list.html` (the top bar), `_site_board.html` (the rail head, the filter, the site parts), `_site_menu.html` (smaller, All sites, No site, no `<h1>`), `_phone_map.html` (filter, 3-way switch, All sites), `partials/location_map.html` (a `data-kind` on each shape and label), the Usage and Cards parts.

### 6.3 Browser code

| File | Change |
|---|---|
| `static/js/locations_board.js` | The kind filter, the site parts, the 0.4 s wait before a move, the counts in the head. |
| `static/js/location_map.js` | The smooth move (`flyToBounds`), dimming by kind, more than one site, the site label, reduced motion, the fix for the click on empty ground. |
| `static/js/locations_mobile.js` | The kind filter in the sheet. |
| `static/js/site_menu.js` | No change expected. |
| Bundle | Rebuild with `npm run build:js`, and commit `app.bundle.js`. |

### 6.4 Styles

Most parts use classes that exist: `.segmented`, `.loc-seg`, `.chip-count`, the site menu classes.

**Risk:** the stylesheet is at 44,910 of its 45,000-byte limit (gzip). There is room for about 90 bytes. I will remove the styles that the change makes unused (the large site name in the rail head, its eyebrow line) before I add new ones. If that is not enough, I will tell you before I raise the limit.

### 6.5 Words, help and docs

- Help article `help/articles/locations.html`: the new bar, All sites, the filter.
- The vocabulary rule text (`core/tests/test_vocabulary_and_nav.py`), as in 3.4.
- This plan goes into `docs/`, with a line in `docs/README.md`. `LOCATIONS_PAGE_UI_PLAN.md` gets a note that this plan follows it.

---

## 7. What does not change

- The data. No migration.
- The location detail in the rail, and its actions.
- The map colours, the labels, Fit and the map type button.
- The Usage charts and periods.
- Who can see and change what (Locations View and Full).
- The `?open=<id>` address that opens one location.

---

## 8. How I will build and check it

**Order of work** (one PR, one commit for each step, a browser check after each step):

1. **The top bar.** The 3-way switch, the small site button, `?view=usage`, Cards and Usage follow the site.
2. **The filter.** Fields | Barns | All in the rail, in Cards and on the phone. The new words. The barn rows. One order for fields and barns.
3. **All sites.** The payload, the site parts in the rail, the smooth move, the site label, All sites in Cards and Usage, No site.
4. **Finish.** Help, docs, the full test suite, ruff, the JS tests.

**Tests:**

- About 12 test files assert the switches, the site menu, the session memory and the words (`test_locations_board.py`, `test_locations_page_ui.py`, `test_locations_phone.py`, `test_location_map.py`, `test_barns.py` and others). I will change them to the new rules, and I will not remove a check without a new check in its place.
- New tests: `?view=usage` and the `tab=usage` redirect; All sites in each view; No site; the filter counts; the order of fields and barns; the 1-site case; maps off; no barns.
- New JS tests: the filter of a row by kind, the order of the parts, and the rule "move the map only when the shape is not in view".

**Browser check** at 1440 px, 1024 px and on an iPhone 13: each view, each filter, All sites (point, wait, select), the site menu with the keyboard, reduced motion, and no console errors.

---

## 9. Decisions (agreed 6 December 2026)

The owner chose the recommendation for each one:

1. "Fields" replaces "locations" in the lists and counts of fields only. The page and the menu item stay "Locations".
2. The filter starts on **All**. After that, the page remembers the last choice.
3. **Fields first, then barns**, in the rail and in Cards.
4. The build is a new PR, after PR #400 merges.

The table below is the question as it was asked.


| # | Question | My recommendation | The other choice |
|---|---|---|---|
| 1 | Where does "fields" replace "locations"? | In the lists and counts of fields (rail, Cards, site menu). The page and the menu item stay "Locations", because barns are there too. | Rename the page and the menu item to "Fields" also. |
| 2 | Which filter shows on the first visit? | **All**, so nothing is hidden. After that, the page remembers your last choice. | **Fields**, because most of the map is fields. |
| 3 | Which comes first in lists: fields or barns? | **Fields, then barns**, in the rail and in Cards, the same order as the filter. (Cards shows barns first today.) | Barns, then fields, as Cards does today. |

---

## 10. What changed while it was built

The build follows sections 2 to 8. These are the changes and additions, with the reason for each.

| # | Change | Why |
|---|---|---|
| 1 | The heading of the Usage list says **Fields**, with "N fields". | A barn has no land use, so the list holds fields only (decision 1). |
| 2 | In Cards, **Fields** or **Barns** opens a closed site fold that holds a match. **All** closes it again. | A site with no horses starts closed. Barns showed only a closed fold, so the filter seemed to do nothing. |
| 3 | On the map of All sites, the badges of the sites out of view are hidden, and no badge shows while the map moves. | Leaflet keeps a badge in the box of the map, so the badges of the other site stood on the edge of the map. |
| 4 | On a phone, the map moves when the sheet has stopped at "half". | The map keeps its fit clear of the sheet. It measured the sheet on its way up and fitted the site under it. |
| 5 | On a phone, the map fits to the band above a "half" sheet when the band is 80 px or more. | The old rule gave up when the sheet and the padding were more than 70 % of the map, so at "half" on a 664 px phone the fit went under the sheet. |
| 6 | The phone sheet at "peek" shows a quarter of the sheet and never less than 9rem. | The new filter row pushed the switches under the tab bar on a short phone (iPhone SE). |
| 7 | The phone map box clips the sheet (`overflow: clip`). | The sheet slides out of the box to peek, so the page could scroll by 316 px and push the top of the map, with the site label and Fit, under the app bar. This was there before the change. |
| 8 | The site menu is 20rem wide. | The counts of All sites ("14 fields · 2 barns · 12 on the map") were cut at 18rem. |
| 9 | A pick from the phone list wins over the site in view. **Fit** keeps the site in view. | On All sites the map kept the site in view and the picked field stayed off the map. |

**Tests:**

- `core/tests/test_locations_filters.py`: the old addresses, the site menu (All sites, No site, one site, maps off), All sites in each view, where the map of All sites opens, the filter counts, fields before barns, the barn row, `barn_stable_use` (1 query) and `all_sites_payload` (no query).
- `static/js/tests/locations_kind.test.js`: `restoreKind`, `kindPasses`, `orderRows`, `sortFor` and `markKind`.
- `e2e/tests/locations_filters.js` (browser, phone and computer): the bar, the map move on a pointer that stays and on a tap, the filter in the rail, Cards and the phone sheet, the memory of the filter, the site menu, Usage, the site label in view, the picked field above the sheet. `e2e/seed.py` adds 2 sites with a map (Brook Farm, Hilltop) and a barn, with no horse.
- The rule "move the map only when the shape is not in view" is in the Alpine component of the map, so the browser test checks it, not a unit test.
- 12 test files changed to the new rules. Each check that went has a new check in its place.

**Known, not changed:** `SESSION_SAVE_EVERY_REQUEST` is on. When two requests overlap (a page and its notification badge), the slower one can save an old copy of the session. A very fast click can then lose the last site. This is older than this change.

