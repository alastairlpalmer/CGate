# Section dashboards: a page for Yard, Office and Manage

Status: Phases 0 to 4 are merged. **Section 11 (15 December 2026) replaces the section pages with one dashboard.** Sections 0 to 8 are the history of the section pages.

**Revision 2 (7 December 2026):** Office holds Owners, Invoices and Charges (with Costs), and the Finances overview becomes the Office page (decision 2). Manage gets a light page that shows only what the yard uses: Training, Breeding, or both (decision 3).

**The request (7 December 2026):** "create distinct 'dashboard' pages for each of the grouping headers Yard, Manage, Office. These should sit on the main grouping header page, not a new line. The purpose of these would be to show the relevant summary info - calendar, timeline, map / lot data, and summary stats for THAT relevant section (rather than the whole app)."

---

## 0. Summary

- **The main dashboard stays at `/`** as the "All" view. We look at it again later.
- **3 new pages:** **Yard** (`/yard/`), **Office** (`/office/`) and **Manage** (`/manage/`). The Manage page is light.
- **The sidebar group header opens its page.** The header row is a link, with the chevron at the right. It stays on one line, as the Health row does today.
- **Each page is the dashboard, filtered to its section.** It is the same code and the same template, with a `section` value. It is not a copy.
- **Phase 0** first corrects 3 faults that the review found, because the section pages depend on them.

---

## 1. Decisions (7 December 2026)

| # | Question | Decision |
|---|---|---|
| 1 | Keep "All" at `/`? | **Yes.** The main dashboard stays for now. |
| 2 | Office page: replace the Finances "Overview" tab, or a separate page? | **The Finances overview becomes the Office page.** Under Office: **Owners**, **Invoices** and **Charges** (Costs is inside Charges). The single "Finances" link goes. (Confirmed 7 December 2026.) |
| 3 | Manage page | **A light page** (revision 2). It shows only the parts that the yard uses: Training, Breeding, or both. Few yards do both. We can add more later. |
| 4 | Narrow sidebar (rail): what does a click on a group icon do? | **It opens the section page and opens the group** at the same time. |
| 5 | A role that sees only one section: where does it open? | **On its section page.** |
| 6 | Feed under Health | **Move Feed to a direct Yard link.** |

---

## 2. Review of the recent changes (sidebar groups, Locations)

All 5,087 tests pass on `main` at `c91b440` (1 skipped).

**Good:** the groups match the lenses of `DASHBOARD_REDESIGN_PLAN.md` (Yard, Office). The group of the current page opens and is marked. Locations has one top bar, one site choice and a Fields | Barns | All filter. A barn's capacity follows its stables. The map stays still when the filter changes.

**Faults found:**

| # | Fault | Phase |
|---|---|---|
| R1 | **The rule "which page is active" is in 5 places:** `NAV_SECTIONS` and `HEALTH_AREAS` (Python), `data-nav-match` and `data-nav-skip` (templates), 8 checks such as `'/horses/' in request.path`, and `syncNav` (browser). They do not agree. Example: open `/help/horses/` directly, and the server marks **Horses** and **Support** as active. `syncNav` runs only after an in-app page change, so the wrong mark stays until the next click. The Feed link also has 2 different rules: `/billing/feed` in Python and `/billing/feed/` in the browser. | 0 |
| R2 | **2 memories of "the current site".** The dashboard keeps it on the user's preference (database). Locations keeps it in the session, and uses the dashboard's choice only as a first default. After the first choice on Locations, a change on one page does not change the other. | 0 |
| R3 | **Feed is under Health.** Feed is yard stock, not health. | 0 |
| R4 | Health has a third level (Yard › Health › Farrier, Vet, Conditions). R3 makes it smaller. | — |
| R5 | Manage holds only Breeding when Training is off. | 3 (the Manage page shows only what the yard uses) |
| R6 | A role that can see only Charges gets a Yard group with only Farrier in it. | Fixed: the Yard group needs a Yard area (Horses, Locations, Health or Feed). A role without one opens the farrier visits from the Charges page (**Farrier visits**). |
| R7 | "Vet" is the yard's vet visits and also the vet's app (C-vet). "Vet visits" is clearer. | Kept as "Vet" (decision, 7 December 2026). |

---

## 3. Phase 0: the faults the section pages depend on

### 0.1 One table for the nav (R1)

- **New file `core/nav.py`.** One table: each nav link has a **key**, a **section** (`yard`, `manage`, `office` or none) and its **address prefixes**.
- **One rule:** the longest prefix that the address starts with wins. The Dashboard (`/`) is active only on `/` itself.
- **Python** reads the table: the filters `nav_active` (new) and `nav_section` (kept, so its callers do not change).
- **Templates** read the table: every nav link gets `data-nav="<key>"`. The sidebar, the tab bar and the More sheet compare the key. No more `in request.path` checks.
- **The browser** reads the same table: `base.html` puts it in the page once (`json_script`). `syncNav` finds the active key with the same rule, and marks each link whose `data-nav` is that key. `data-nav-match` and `data-nav-skip` are no longer needed.
- **The server marks the links from the same table on the first load,** so a direct link to a help page marks Support only.
- **The behaviour does not change**, except the 2 faults in R1.

### 0.2 One site choice (R2)

- **The user's preference (`DashboardPreference.site`) holds the one choice.** The dashboard and Locations read it and write it.
- **Values:**
  - `''`: no choice made yet. Each page uses its own default, as today. The dashboard shows all sites. Locations shows the yard's default site.
  - `'_all'`: All sites.
  - `'_none'`: No site. Only Locations offers it. The dashboard shows all sites for it.
  - a site name: that site.
- **The dashboard's "All sites" saves `'_all'`.** Before, it saved `''`. Old saved values stay correct.
- **Locations stops keeping the site in the session.** It keeps the last single site, because that tells the map of All sites where to open.
- **Change for the user:** the choice now follows the person to every device, as the dashboard's choice did before.
- **The Near you map's "Full map" link adds `save=0`.** The card can show a site that the person did not choose (from GPS, or the busiest site), so this link opens that site without changing the choice.

### 0.3 Feed is a Yard link (R3)

- **Sidebar:** Feed leaves the Health branch and becomes a direct Yard link, after Health.
- **Health branch:** it holds Farrier, Vet and Conditions. (Changed on 31 December 2026: Health is one link, and these are tabs of its page. See [`HEALTH_ONE_PAGE_PLAN.md`](HEALTH_ONE_PAGE_PLAN.md).)
- **Phone:** no change. The More sheet already shows Feed as a Yard item.
- **Help:** the guides say where Feed is.

---

## 4. Design rules for every section page (UI/UX review, 7 December 2026)

The section pages and the main dashboard use **one set of parts**, so a person who knows one page knows them all. The review compared the dashboard, the Training Overview, the Health overview, the Finances overview and Locations.

**What the review found:**

| # | Finding | Action |
|---|---|---|
| U1 | **Figures:** the dashboard and the Training Overview use the figure tile `.metric`. The Finances overview uses another tile, `.kpi-card`, with an icon and a lift on hover. | The Office page uses `.metric` (Phase 2). |
| U2 | **Card header links** use different words: "View all →", "Movements →", "Finances overview →", "See all records" (no arrow). | Rule D3 on the section pages. The other pages later. |
| U3 | **2 site pickers:** the dashboard has a switch (2 sites) or a short menu (3 or more). Locations has its own menu, with counts and "No site". Since Phase 0 they change the same choice, but they do not look the same. | The section pages use the dashboard's picker. Make one picker later. |
| U4 | **Card padding:** the Training Overview's card headers add `px-4 pt-3` to `.section-header`. | The Manage page uses the plain `.section-header`. |
| U5 | **The sidebar group header** is a button, and the Health row is a link and a chevron. | Rule D9: the group header becomes the same link-and-chevron row. |

**The rules:**

| # | Part | Rule |
|---|---|---|
| D1 | **Page header** | `.page-header`. Title (`.page-title`): the section name, for example "Yard". Under it (`.page-subtitle`): the date, then the site. At the right: the dashboard's site picker. The main dashboard keeps its greeting. |
| D2 | **Figures** | One `.metric-strip` of `.metric` tiles, full width, 4 to 6 tiles. Each tile opens its page. The tone `is-alert` is only for a figure that needs a look. A figure shows only with its access. |
| D3 | **Cards** | `.card` with a `.section-header`: a `.section-title` (h2) at the left, and at most one link at the right (`text-xs link tap-pad`), which names the page it opens and ends with "→". |
| D4 | **Layout** | The dashboard's grid: figures; then the calendar and the main block in the left two thirds, and the Timeline in the right third, as tall as the left. On a phone: one column in the same order. The light Manage page: figures, then one full-width card for each area. |
| D5 | **Lists** | The existing rows only: the calendar's day rows, the Timeline's rows, the In foal rows, and the Training Overview's "Today" rows (moved to a shared partial for Manage). |
| D6 | **Empty and set-up states** | An empty card says so in one line of `text-sage` text. An area that is not set up shows the Training Overview's set-up card (steps with a button each). |
| D7 | **Loading** | The parts that load later use the dashboard's skeletons and its "did not load" message. |
| D8 | **Motion** | `zone-enter`, in the dashboard's order. |
| D9 | **Sidebar** | The group header is one row: the icon and the name are a link to the section page, and the chevron is a separate button that opens or closes the list. The link has only `nav-link` or `nav-link-active` (syncNav sets it). On the section page the header is `nav-link-active`, as the Dashboard link is; on a page under it, the group is marked as today (white text, cream icon). On the rail, a click on the icon opens the page, widens the sidebar and opens the group. |
| D10 | **Phone** | In the More sheet, the group name becomes a link row to the section page, marked like the other items. The More tab then says the section name. |
| D11 | **Words** | The page title is the section name. The browser tab says "Yard - Cgate". The word "dashboard" is not used on a section page. |

---

## 5. Phase 1: the Yard page

- **Address:** `/yard/`. The sidebar header **Yard** is a link to it.
- **The header row:** a link (class `nav-link` or `nav-link-active` only, because `syncNav` sets the class) and a separate chevron button that opens and closes the list.
- **On the rail (decision 4):** a click on the Yard icon widens the sidebar, opens the group and opens the page.
- **The page** is the dashboard with `section='yard'`:

| Part | What it shows |
|---|---|
| **Figures** | Horses (by site), Capacity (fields and stables), Health due this week, Notifications (Yard items only), Feed low (with Feed access) |
| **Calendar** | Vaccination, farrier, worming, vet, egg count, documents, departures, feed, capacity, and calendar items for Yard or for every page |
| **Timeline** | Arrivals, moves, departures, health records, feed, documents |
| **Main block** | The Near you map |

- **Filters:** the calendar and the notifications filter the items **after** `attention.collect()`. They do not use its `kinds=` option, because that option shows the reminder types that the yard turned off in Settings.
- **The Timeline** skips the sources that the section does not use. This also saves queries.
- **The figures:** `metrics.build` gets a `section` option.
- **The parts that load later** (calendar day, Timeline, Money) get `?section=`, and the calendar's day buttons keep it.
- **Calendar items** get an optional `section` field (one migration). Blank means "every page". Old items do not change.
- **Access:** the page shows when the role can see at least one Yard area (horses, locations, health, feed). Otherwise the normal "access denied" applies.
- **Phone:** the group name **Yard** in the More sheet becomes a link to the page.

**Built (7 December 2026):** `core/sections.py` holds the section table. `attention.collect(section=…)`, `activity.recent(sources=…)` and `metrics.build(section=…)` filter by it. The view is `section_dashboard`, at `/yard/`. `CalendarEntry.section` has a database default (migration `0079`), and the calendar form has **Show on**. The Yard page costs fewer queries than the main dashboard (a test checks this). Tests: `core/tests/test_section_dashboards.py`.

## 6. Phase 2: the Office page and the Office links

**The sidebar's Office group (decision 2):**

| Before | After |
|---|---|
| **Office** (a header that only opens the list) | **Office**: a link to the Office page (`/office/`), which holds the Finances overview |
| Owners | Owners |
| Finances (one link for 4 tabs: Overview, Invoices, Charges, Costs) | **Invoices** |
| | **Charges**, with Costs inside it |

- **The Finances overview moves to `/office/`.** `/finances/` sends old links and bookmarks there.
- **Invoices** (`/invoicing/`) is a link of its own. Aged debtors stays inside it.
- **Charges** (`/billing/charges/`) is a link of its own. Its page has a **Charges | Costs** switch. Each part shows only to a role that can open it, because Charges and Costs are 2 access areas. A role with Costs only opens on Costs. Service providers stay with Costs.
- **The Finances tab bar goes.** The Charges | Costs switch takes its place on those 2 pages.
- **The nav table** (core/nav.py) gets the keys `office`, `invoices` and `charges`. The key `finances` goes.
- **Phone:** the More sheet's Office part lists Owners, Invoices and Charges, and the group name **Office** is a link to the page.

**The Office page:**

| Part | What it shows |
|---|---|
| **Figures** | Owners with horses, Outstanding, Overdue, Unbilled, Drafts to review |
| **Calendar** | Invoice due dates, rates to check, and calendar items for Office or for every page |
| **Timeline** | Charges, payments, invoices sent, owner documents |
| **Main block** | The Money card, then the revenue and capacity charts of the Finances overview |

- **Access:** a role with Owners, Invoices, Charges, Costs or Finances. Each part shows only with its own access: for example, the charts need Finances.

**Built (7 December 2026), with 3 changes found while building:**

1. **No Money card on the Office page.** It showed the same numbers as the figures (rule D2: a number shows once). The Office figures are the Finances overview's 4 (Outstanding, Unbilled, Revenue this month, Costs this month), Owners and Notifications. **Outstanding** keeps the Money card's age bar. "Drafts to review" is counted in Notifications. A **Xero** figure shows only when Xero is disconnected or has sync errors.
2. **The charts load after first paint** (`core.views.finances.office_charts`), as the Timeline does. The Finances view is split: `revenue_by_month` and `costs_by_month` are the one place for the money rules; the charts and the "this month" figures both use them. A fault says "The charts did not load".
3. **The Charges page is named "Charges"** (it was "Extra Charges"), as its link (rule D11). The Charges | Costs switch shows only to a role that can open both. The invoice pages have no tab bar now. The Revenue chart's header links to **Reconciliation**, which was a button on the Finances page.


## 7. Phase 3: the Manage page (light)

- **Address:** `/manage/`. The sidebar header **Manage** is a link to it.
- **It shows only what the yard uses** (revision 2):
  - **Training** shows when Training is on, the role can see it, and the yard has horses in work.
  - **Breeding** shows when the role can see it, and the yard has a breeding record this season or a mare in foal.
  - Few yards do both. When both show, Training comes first.
  - When neither shows, the page has one card with a **Set up** link for each area that the role can open.
- **No calendar, no Timeline and no map.** The page is light.

| Part | Training | Breeding |
|---|---|---|
| **Figures** | Horses in work, Today's lots (done of planned), Needs attention | In foal, Next foal due, Scans and checks due in 14 days |
| **List** | Today's lots: name, time, progress (from the Training Overview, `training.overview.today_block`) | In foal: mare, due date, progress (the dashboard's In foal list) |
| **Link** | Open Training → | Open Breeding → |

- **Access:** a role with Training or Breeding.
- **Later, if yards ask:** a calendar of training reviews and foal dates, and breeding events on the Timeline (there are none today).

**Built (7 December 2026):** `core/dashboard/manage.py` and `templates/manage.html`. The figures are one strip (D2): Horses in work and Today's lots for Training; In foal, Next foal due, and Scans and checks for Breeding; then Notifications. Training's "Needs attention" is not a figure of its own, because Notifications counts it (a number shows once). The Training Overview's Today rows are a shared partial (`training/partials/_today_lots.html`, D5). The "Show on" choice of a calendar item does not offer Manage, because the page has no calendar.

**Fixed with Phase 3:** the site picker and the GPS chip linked to the main dashboard (`/?site=…`), so a site chosen on the Yard or Office page left that page. They now stay on the page they are on.

## 8. Phase 4: the home page for a one-section role (decision 5)

- A role that can see one section only (for example a bookkeeper: Office only) opens on that section's page. `/` sends it there.
- Every other role opens on the main dashboard, as today.
- The "access denied" redirect goes to the same home page.

**Built (7 December 2026):** `core.sections.home_section(user)` is the one rule: the role can view the dashboard, and exactly one section is visible to it. `/` sends such a role to its section's page (a `?site=` choice goes with it), and so do signing in (`LOGIN_REDIRECT_URL` is `/`) and `deny()`. For such a role the sidebar has no Dashboard link (its home is under its group's header), the phone's first tab is the section's page with the section's name, and the More sheet shows that section's name as a label, so the same page is not linked twice. A role that can open two or more sections, or none, is not changed.

### 8.1 Bug review of Phases 0 to 4 (7 December 2026)

| # | Fault | Fix |
|---|---|---|
| B1 | **Dismiss** in the calendar's day list on the Yard or Office page sent the reader to the main dashboard. | The button sends the page's section. After a dismiss, the reader goes back to that section page. |
| B2 | The "Use Cgate as an app" card showed on the main dashboard only. A one-section role (Phase 4) never opens the main dashboard, so it never saw the card. | The card shows on the person's home page: the main dashboard, or the one section page (Manage too). |
| B3 | Since Phase 2 the Finances overview is the Office page, which needs **Dashboard**. A custom role with Finances and no Dashboard does not get the charts. No built-in role has this mix. | The role editor's text for Finances says that the Office page also needs Dashboard. |

R6 is fixed and R7 is kept as it is (decisions, 7 December 2026).

### 8.2 Phone check (7 December 2026)

A 390 × 844 touch screen, with the phone review seed (`tools/qa/phone_yard_seed.py`). Roles: the administrator, a groom (Yard only), a bookkeeper (Office only), a breeder (Manage only), and a role with Charges only.

- **Good:** no page scrolls sideways. Each one-section role opens on its own page. The first tab and the More sheet name the right section. The Charges-only role has no Yard group, and the **Farrier visits** button fits on the Charges page.
- **Fixed:**
  - The Manage page had its site picker on the left. The other pages have it on the right. It now uses the same site tools (`site_tools.html`, D1).
  - The Charges page showed **Add Charge**, **Edit** and **Delete** to a role that can only view Charges. Each one opened "access denied". They now show only with full access.
- **Fixed after the check (Timeline, shared with the main dashboard):** a horse's name was a 32 px target and a record link (for example "Veterinary charge") was a 20 px target. A phone target is 44 px. An empty box around each one now takes the tap across 44 px, so the rows look the same. The rows of names are 12 px apart (were 8 px), so no box covers a name above or below it. A browser check found every link reachable at ±21 px from its centre, and no link covered.
- **Not changed:** the site picker button is 36 px tall.

### 8.3 The Health overview (7 December 2026)

The request: egg counts were a headline part of `/health/`, but they are routine tracking. Vet work is the important part. Keep Active conditions. Farrier: our decision.

- **Figures at the top** (the dashboard's figure strip, D2): **Overdue**, **Due in 30 days**, **Farrier due** and **Active conditions**. No egg count figure. On a phone, only the alert figures show; the others are one line of links under them.
- **Overdue** and **Due in the next 30 days:** the vaccination and vet lists, as before. The count badges are gone: the figures give the counts.
- **Vet timeline** (new): the vet visits and vaccinations, newest first. It is the dashboard's Timeline with `kinds={'vet', 'vaccination'}` (`core/dashboard/activity.recent`).
- **Active conditions:** kept. Under the list, one line shows the horses with worming due ("Worming due for 3 horses · 1 after a high egg count"). It opens the worming list. The **High Egg Counts** card is gone.
- **Farrier (decision):** one figure that opens the Farrier page. Farrier work has its own page with its own Due list, so a second list here would repeat it.
- **Layout:** on a wide screen (xl) the lists are on the left and the Vet timeline and conditions are on the right. On a laptop the timeline and conditions are side by side under the lists.
- **Queries:** one `collect` for all the kinds on the page, and one read of the conditions. The page stays at its limit of 15 queries.

---

## 9. Tests

- **Phase 0:** the nav table (every link, the longest prefix, `/` exact, the help pages); the sidebar, tab bar and More sheet for each role; the site choice on the dashboard and on Locations, both ways; Feed under Yard.
- **Phases 1 and 2:** each page for an administrator, a groom (Yard only) and a bookkeeper (Office only); turned-off reminder types stay hidden; the section stays on the calendar's day clicks; the header link is marked; each page stays within the dashboard's query limit (34); browser screenshots on a computer and on a phone.
- **Phase 2 also:** `/finances/` goes to `/office/`; the Invoices and Charges links; the Charges | Costs switch for each role (Charges only, Costs only, both).
- **Phase 3:** a yard with Training only, Breeding only, both, and neither; Training turned off in Settings.
- **Phase 4:** where each role lands, and where "access denied" sends it.

## 10. Risks

- **The pages repeat parts of the existing overview pages** (Health overview, Finances overview). To keep the work small, the pages share the dashboard's parts and link to the full pages.
- **The rail changes:** a click on a group icon now also opens a page.
- **Phase 2 moves pages.** Old links to `/finances/` must keep working, and the help guides that say "Finances" must change.
- **The stylesheet was nearly at its size limit:** 44,869 of 45,000 bytes, compressed (`core/tests/test_phone_speed.py`). The phases reused existing classes to stay under it. **Decision (7 December 2026):** the limit is now 48,000 bytes.
- **The Manage page can be almost empty** for a yard that has started neither Training nor Breeding. The Set up card is for that case.

---

## 11. One dashboard (15 December 2026)

**The request (15 December 2026):** "I now think the way you work suits going straight to the first page within each section. Please consolidate the dashboard into the TOP dashboard page. And then when you click each the sections: Yard Manage Office You default into the first page under each one on clicking the parent item (Horses, Training, Owners respectively). Consider all user level and make sure that there aren't any bugs."

### 11.1 Decisions

| # | Question | Decision |
|---|---|---|
| C1 | The Yard, Office and Manage pages | **They go.** `/yard/`, `/office/` and `/manage/` stay as redirects to the first page of their group, so bookmarks and the phone app keep working. `/finances/` goes to the Dashboard, because the charts are there now. |
| C2 | A click on a group name in the sidebar | **It opens the first page of the group that the role can open**, in the sidebar's order. Yard: Horses, Locations, Health, Farrier, Feed. Manage: Training, Breeding. Office: Owners, Invoices, Charges, Costs, Staff, Staff hours. The chevron still opens or closes the list. On the rail, the click also widens the sidebar (as D9). |
| C3 | Where a role opens | **Every role with Dashboard access opens on the Dashboard.** The one-section home (section 8) goes. A role without the Dashboard opens on its first page, with no error. Before, it got "access denied" and the Settings page. |
| C4 | What moves to the Dashboard | **The revenue and capacity charts** (Finances overview access): a new zone, **Revenue and capacity**, that each person can hide in Settings. **The figures that show only when something waits:** To approve, Staff certificates and Staff hours. **On today**, when the yard uses the rota. |
| C5 | What does not move | Health due and Feed low (they are in Notifications and the calendar). Revenue and Costs this month (the chart shows them). Unbilled and Xero (the Money card shows them). Training today and the Manage figures (Training is now the first page of Manage; In foal is already on the Dashboard). |
| C6 | The calendar's **Show on** field | **It goes.** The Dashboard shows every item. The database column stays for one release, because the old code reads it while a deploy runs. A later change can drop it. |
| C7 | Phone | The first tab is always **Dashboard**. In the More sheet the group names are headings again: the **Overview** links go. |
| C8 | The Money card's link | **Office →** becomes **Invoices →**. |
| C9 | The starter roles' text | "Opens on the Yard page" and "Opens on the Office page" go. A data migration changes the text only where a yard did not edit it. |

### 11.2 Every user level

| Role (access) | Opens on | Yard opens | Manage opens | Office opens |
|---|---|---|---|---|
| Administrator | Dashboard | Horses | Training (Breeding when Training is off) | Owners |
| Yard manager (starter role) | Dashboard | Horses | Training, or Breeding | Owners |
| Yard staff (starter role, a groom) | Dashboard (was the Yard page) | Horses | no group | no group |
| Office (starter role) | Dashboard (was the Office page) | no group | no group | Owners |
| Invoices only (a bookkeeper) | Dashboard | no group | no group | Invoices |
| Charges only | Dashboard | no group (R6) | no group | Charges |
| Costs only | Dashboard | no group | no group | Costs |
| Staff hours only | Dashboard | no group | no group | Staff hours |
| Breeding only | Dashboard | no group | Breeding | no group |
| Finances overview only | Dashboard, with the charts | no group | no group | no group (it has no page now) |
| No Dashboard, Horses only | Horses (was an error) | Horses | no group | no group |
| No Dashboard and no page | Settings (as before) | | | |
| A farrier (provider login) | The farrier page (as before) | | | |

The rule for "no group" does not change: a group shows when the role can open one of its areas (R6: Charges alone gives no Yard group).

### 11.3 Build steps

1. `core/sections.py`: the 3 groups, each with its areas and its pages in the sidebar's order. `first_url(user, key)` and `home_url(user)`. The section-page parts go (collectors, kinds, timeline, widgets, `holds`, `home_section`, `CALENDAR_CHOICES`).
2. `core/urls.py`: `/yard/`, `/office/` and `/manage/` redirect to `first_url`, or to `home_url` for a role without the group.
3. `core/views/dashboard.py`: no redirect for a one-section role; a role without the Dashboard goes to `home_url`. `section_dashboard`, the Manage page and `?section=` go. The calendar and Timeline parts ignore an old `?section=`. Dismiss goes back to the Dashboard. `core/permissions.deny` sends every role to `home_url`.
4. `core/dashboard/metrics.py`: one set of figures, with the waiting figures of C4. `core/dashboard/manage.py` and `templates/manage.html` go.
5. `core/dashboard/attention.py`: the `section` filter goes.
6. `core/dashboard_widgets.py`: the `charts` zone (feature `finances`).
7. Templates: the sidebar, the tab bar and More sheet (`base.html`), `dashboard.html`, the Money card, the calendar card, the Dismiss button, the calendar item form.
8. `core/nav.py`: the `yard`, `manage` and `office` rows go.
9. Help: Getting started, Costs and finances, Staff, Users and roles. The Finances text in the role editor.
10. Tests: a new `core/tests/test_one_dashboard.py` replaces `test_section_dashboards.py`; the other tests that open a section page change. The browser test `timeline_links.js` checks `/` only.

### 11.4 Risks

- **A redirect loop:** a group's first page must open for the role, or `deny()` sends it back. A test opens the first page of each group for each role and expects 200.
- **A page left open from before the deploy** asks for `?section=yard`. The parts ignore it.
- **Saved dashboard layouts:** the new **Revenue and capacity** zone shows by default for everyone with Finances overview access (`DashboardPreference.resolved_layout`).
- **The strip of figures can get long** for an administrator. The waiting figures show only when something waits.
