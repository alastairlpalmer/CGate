# Section dashboards: a dashboard page for Yard and for Office

Status: Phase 0 is built (pull request on `claude/bold-cerf-dwgpkl`). Phases 1 to 3 are planned.

**The request (7 December 2026):** "create distinct 'dashboard' pages for each of the grouping headers Yard, Manage, Office. These should sit on the main grouping header page, not a new line. The purpose of these would be to show the relevant summary info - calendar, timeline, map / lot data, and summary stats for THAT relevant section (rather than the whole app)."

---

## 0. Summary

- **The main dashboard stays at `/`** as the "All" view. We look at it again later.
- **2 new pages:** **Yard** (`/yard/`) and **Office** (`/office/`). **Manage is not in this plan.**
- **The sidebar group header opens its page.** The header row is a link, with the chevron at the right. It stays on one line, as the Health row does today.
- **Each page is the dashboard, filtered to its section.** It is the same code and the same template, with a `section` value. It is not a copy.
- **Phase 0** first corrects 3 faults that the review found, because the section pages depend on them.

---

## 1. Decisions (7 December 2026)

| # | Question | Decision |
|---|---|---|
| 1 | Keep "All" at `/`? | **Yes.** The main dashboard stays for now. |
| 2 | Office page: replace the Finances "Overview" tab, or a separate page? | **Replace the Overview tab.** (The answer was "yes" to an either/or question. This plan reads it as "replace". To confirm before Phase 2.) |
| 3 | Manage page | **Not in this plan.** |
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
| R5 | Manage holds only Breeding when Training is off. | Not in this plan |
| R6 | A role that can see only Charges gets a Yard group with only Farrier in it. | Later |
| R7 | "Vet" is the yard's vet visits and also the vet's app (C-vet). "Vet visits" is clearer. | Later |

---

## 3. Phase 0: the faults the section pages depend on

### 0.1 One table for the nav (R1)

- **New file `core/nav.py`.** One table: each nav link has a **key**, a **section** (`yard`, `manage`, `office` or none) and its **address prefixes**.
- **One rule:** the longest prefix that the address starts with wins. The Dashboard (`/`) is active only on `/` itself.
- **Python** reads the table: the filters `nav_active` (new), `nav_section` and `health_area` (kept, so their callers do not change).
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
- **Health branch:** it holds Farrier, Vet and Conditions.
- **Phone:** no change. The More sheet already shows Feed as a Yard item.
- **Help:** the guides say where Feed is.

---

## 4. Phase 1: the Yard page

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

## 5. Phase 2: the Office page (replaces the Finances Overview tab)

- **Address:** `/office/`. The sidebar header **Office** is a link to it.
- **The Finances tabs** keep Invoices, Charges and Costs. The Overview tab goes. Its revenue and capacity charts move to the Office page. The **Finances** link opens Invoices.
- **The page:**

| Part | What it shows |
|---|---|
| **Figures** | Owners with horses, Outstanding, Overdue, Unbilled, Drafts to review |
| **Calendar** | Invoice due dates, rates to check, and calendar items for Office or for every page |
| **Timeline** | Charges, payments, invoices sent, owner documents |
| **Main block** | The Money card, then the revenue and capacity charts |

- **Access:** a role with Owners, Invoices, Charges, Costs or Finances.

## 6. Phase 3: the home page for a one-section role (decision 5)

- A role that can see one section only (for example a bookkeeper: Office only) opens on that section's page. `/` sends it there.
- Every other role opens on the main dashboard, as today.
- The "access denied" redirect goes to the same home page.

---

## 7. Tests

- **Phase 0:** the nav table (every link, the longest prefix, `/` exact, the help pages); the sidebar, tab bar and More sheet for each role; the site choice on the dashboard and on Locations, both ways; Feed under Yard.
- **Phases 1 and 2:** each page for an administrator, a groom (Yard only) and a bookkeeper (Office only); turned-off reminder types stay hidden; the section stays on the calendar's day clicks; the header link is marked; each page stays within the dashboard's query limit (34); browser screenshots on a computer and on a phone.
- **Phase 3:** where each role lands, and where "access denied" sends it.

## 8. Risks

- **The pages repeat parts of the existing overview pages** (Health overview, Finances overview). To keep the work small, the pages share the dashboard's parts and link to the full pages.
- **The rail changes:** a click on a group icon now also opens a page.
- **Decision 2 needs a confirmation** before Phase 2.
