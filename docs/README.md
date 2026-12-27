# Documentation

## Security and operations

| Document | What it covers |
|---|---|
| [`LAUNCH_READINESS_PLAN.md`](LAUNCH_READINESS_PLAN.md) | Every launch requirement checked against the code, with a phased plan for the gaps. |
| [`GO_LIVE_CHECKLIST.md`](GO_LIVE_CHECKLIST.md) | **Start here.** The dashboard work that is left, in the order to do it, with time estimates. |
| [`MULTI_YARD_GO_LIVE.md`](MULTI_YARD_GO_LIVE.md) | **After the go-live checklist.** How to add yards, help a new yard start (checklist, import, support login), and turn on the database guard (wave 3), staging first. |
| [`STAGING.md`](STAGING.md) | The staging copy (15 Dec 2026): what `STAGING=True` stops (email and phone notifications only to the testers, no backups, Xero and Telegram off), how to make it on Railway and a second database, the variables to change, the made-up data and the demo login (`setup_staging`), who gets which access, a rehearsal with live data, and why Apple's reviewer signs in on the live platform. |
| [`../SECURITY.md`](../SECURITY.md) | How to report a vulnerability, the controls in place, and the known gaps. |
| [`REVIEWER_PACK.md`](REVIEWER_PACK.md) | Orientation for an external code or security reviewer: architecture, data map, threat list. |
| [`DATA_RETENTION.md`](DATA_RETENTION.md) | What personal data is kept, for how long, and how to answer access and erasure requests. |
| [`BACKUP_RESTORE.md`](BACKUP_RESTORE.md) | What to back up, how, and how to prove a restore works. |
| [`CUTOVER.md`](CUTOVER.md) | The Vercel → Railway migration runbook. |

## Design and planning

| Document | What it covers |
|---|---|
| [`ROADMAP.md`](ROADMAP.md) | Product roadmap in five phases: yard office, owner portal, payments, SaaS growth loop, later. Many items come from the Prism review. |
| [`payments/PAYMENT_PORTAL_PLAN.md`](payments/PAYMENT_PORTAL_PLAN.md) | Payment portal (Dec 2026): a link for each invoice shows the items, the owner's share of each shared cost and what they owe, and takes the payment with Stripe Connect (direct charges on each yard's own account). Phase 1 built. |
| [`MODULES_PLAN.md`](MODULES_PLAN.md) | How to separate the code and the interfaces: base, modules and interfaces; module registry and per-yard switches; editions by yard type; the order of work. |
| [`MULTI_TENANCY_PLAN.md`](MULTI_TENANCY_PLAN.md) | How to rebuild EquiTab for many yards (shared database, organisation key, row-level security), the build in waves with parallel agents, and how to run the platform after it. Section 7 (10 Dec 2026): start now, with the import tool and the other onboarding parts in scope from the start. |
| [`MULTI_TENANCY_MODELS.md`](MULTI_TENANCY_MODELS.md) | Wave 0 of multi-tenancy (10 Dec 2026): each of the 111 models in a group (yard data, yard settings, C-vet, the person, platform), the 87 that get the yard key, two decisions, and the links to check in wave 1. For review. |
| [`market/prism-competitor-review.md`](market/prism-competitor-review.md) | How Prism won Australia: features, clients, integrations, pricing, and what EquiTab can copy. |
| [`CODEBASE_REVIEW.md`](CODEBASE_REVIEW.md) | Full review of the codebase, numbered by part. Several tests cite it. |
| [`LOCATION_MAPPING_PLAN.md`](LOCATION_MAPPING_PLAN.md) | Design for coordinates, field boundaries and the map tab. |
| [`BARNS_AND_STABLES_PLAN.md`](BARNS_AND_STABLES_PLAN.md) | Phased plan for barns, numbered stables and day turnout. |
| [`APPLE_SIGN_IN.md`](APPLE_SIGN_IN.md) | Sign in with Apple (App Review Guideline 4.8): what it does and keeps, the app's sheet and the website's page, and the set-up steps (the App ID, the key, the Services ID, the Railway variables). Built. |
| [`GOOGLE_SIGN_IN_PLAN.md`](GOOGLE_SIGN_IN_PLAN.md) | Review of the sign-in and invitation code, and a phased plan for sign-in with Google. |
| [`DASHBOARD_REDESIGN_PLAN.md`](DASHBOARD_REDESIGN_PLAN.md) | Dashboard redesign. |
| [`POPUP_EDIT_PLAN.md`](POPUP_EDIT_PLAN.md) | Popup editing. |
| [`ADD_HORSES_HERE_PLAN.md`](ADD_HORSES_HERE_PLAN.md) | "Add horses" on a location (Dec 2026): put any horse of the yard into a location or a stable from the pop-up sheet. Horses with no location arrive; horses in another location move in. Built. |
| [`LOCATIONS_PAGE_UI_PLAN.md`](LOCATIONS_PAGE_UI_PLAN.md) | Locations page UI fixes (Dec 2026): one spacing scale in the rail, a site dropdown, a clear two-way hover between the rail and the map, the page remembers the site and the open location, "Rest & rotation" moves to the Usage tab, and the Usage tab shows the state now and a timeline per field. Built. |
| [`LOCATIONS_FILTERS_PLAN.md`](LOCATIONS_FILTERS_PLAN.md) | Locations page filters (Dec 2026): one top bar with the site choice and one view switch (Map, Cards, Usage), All sites and No site in every view, a close map of one site that moves to the site you point at, and a Fields, Barns, All filter. Built. |
| [`LOCATIONS_COMPACT_PLAN.md`](LOCATIONS_COMPACT_PLAN.md) | Locations page, compact (Dec 2026): a small Fields, Barns, All filter at the top of the rail (on the map on a phone), a map that shows the chosen kind only and stays still when the filter changes, a smaller rail and phone sheet, one-row bars on a phone, and a barn capacity that always equals its stables in use. Built. |
| [`STAFF_AND_CHARGE_REQUESTS_PLAN.md`](STAFF_AND_CHARGE_REQUESTS_PLAN.md) | Staff page and charge requests (Dec 2026): a critique of a Staff page, Charges in Manage, Office approval of charges and 3 tiers of user. Recommends Staff in Office (the Office types the hours and records pay), Charges kept in Office, charge requests that the Office approves, and 3 starter roles in place of tiers. Agreed. Charge requests (C0, C1, C2), the Staff page (S1), the starter roles (R), hours and pay (S2) and the rota (S3) built. Their horses (S4) is on hold for discovery. |
| [`OWNERSHIP_WITH_DATES_PLAN.md`](OWNERSHIP_WITH_DATES_PLAN.md) | Ownership with dates (Dec 2026): give ownership shares start and end dates so billing reads who owned the horse on each day, and remove the frozen payer copies, the stay-owner copy and the legacy table. Decide before syndicates (R.6). Proposed. The safe first step (legacy table read only, a data check, export and erase) is built. |
| [`OWNER_UPDATES.md`](OWNER_UPDATES.md) | Owner updates (Dec 2026): a weekly draft for each horse, race news, quick updates from a phone, the yard's own word, plans and photos, one email for each owner with all co-owners, quiet hours, a page for each owner from a link with no password, notes to one owner, yard news, and an Updates section in each owner's panel (inside Office > Owners, no menu link of its own). Built, off until `OWNER_UPDATES_ENABLED` is on. |
| [`MESSAGING_CAPTURE_PLAN.md`](MESSAGING_CAPTURE_PLAN.md) | Photos and notes from a messaging app (Dec 2026). Stage 1: a Telegram bot. A person links their Telegram account, sends a photo or a note, selects the horse from buttons, and EquiTab saves it with their name and an Undo button. No AI. Built, off until `TELEGRAM_BOT_TOKEN` and `TELEGRAM_WEBHOOK_SECRET` are set. Has the set-up steps. Also feed: "fed 1 large bale top field" makes a feed out record (fixed format, no AI). Also notifications in the chat, and short commands: where, due, field, weight, move, and a PDF for a horse. |
| [`HORSE_TIMELINE_RECORD.md`](HORSE_TIMELINE_RECORD.md) | The Timeline of the horse page is the full record of a horse (Dec 2026): Diary notes, photos by day, training notes and work, breeding, weights, documents and departures are rows of it. Says who sees each row and the limits. Built. |
| [`TIMELINE_ADDED_BY_PLAN.md`](TIMELINE_ADDED_BY_PLAN.md) | Each row of the horse Timeline shows who added it (Dec 2026): a small label, "Yard · Jo" or "Vet · Ames Equine". Where the "who" comes from for each kind, and the old rows. Built. |
| [`HOVER_AND_SELECTED_PLAN.md`](HOVER_AND_SELECTED_PLAN.md) | One hover and one selected look for the whole app (Dec 2026): hover is a light forest tint, selected is a stronger tint with a 2px forest edge. Built. |
| [`HORSE_POPUP_PLAN.md`](HORSE_POPUP_PLAN.md) | A horse's record in the pop-up sheet over the Locations page (Dec 2026): select a horse in a field, a stable or on a location's page, read its record, then close the sheet and stay on the page. Depart goes back to the same page. Arrows (and the ← → keys) step to the horse before and after in the list. Built. |
| [`INJURY_CARE_PLAN.md`](INJURY_CARE_PLAN.md) | Injury care (Dec 2026): every update of an injury on the horse's Timeline, a Treatment record for care the yard gives itself, and a new injury from the vet visit form. Built. |
| [`FARRIER_PAGE_PLAN.md`](FARRIER_PAGE_PLAN.md) | Farrier page test (Option A): our farrier records visits on a phone; charges go on owners' monthly invoices; the yard pays the farrier monthly. |
| [`C_VET_PLAN.md`](C_VET_PLAN.md) | C-vet, the vet's app built on EquiTab: the two products, who owns which data, the offline rules, the phases, and what is built: the offline app (phase 1), the ownership seam that keeps clinical notes with the practice (phase 2), the API and sync (phase 3), the screens for a visit (phase 4), spoken notes with the yard as the practice's client (phase 5), the bill to the yard with charges and dates back into EquiTab (phase 6), and the review of the screens. |
| [`VET_TRIAL_PLAN.md`](VET_TRIAL_PLAN.md) | Vet trial with Tim, after the farrier test: horse list and treatment screen, voice notes typed by the app, no-signal mode, invoices in the practice's name, records back to EquiTab. |
| [`OWNER_PICTURES.md`](OWNER_PICTURES.md) | Owner pictures (Dec 2026): a round picture beside each owner's name on the owner list, the preview and the owner page. A logo or photo that the yard adds, else the racing colours, else the first letter on the colour of that letter. Built. |
| [`HORSE_PHOTOS.md`](HORSE_PHOTOS.md) | Photos of horses (Dec 2026): which copy of a photo shows where, and **Adjust small picture**, which moves and zooms the photo in the round picture. Built. |
| [`DOOR_TAGS_PLAN.md`](DOOR_TAGS_PLAN.md) | Door tags for racing yards (Dec 2026): a stable door tag made from the horse record, with the owner's racing colours drawn as the core of the tag, name, breeding, owners, year born and notes, 5 sizes (C6 by default), one tag for each page or many on A4, and lines that can be changed on the tag only. Steps 1 (racing colours on the owner page), 2 (one door tag: editor, live preview, PDF) and 3 (many tags: barn print, bulk bar, yard defaults, QR code, January reminder) built. A racing switch for each yard, which only platform staff change, and the server switch `RACING_ENABLED` (on by default). |
| [`DOOR_TAG_QR_PLAN.md`](DOOR_TAG_QR_PLAN.md) | The QR code on a door tag (Dec 2026): a secret address for each horse (`/t/<key>/`). Staff go to the horse's page with a Quick log card (one service, then Save). A visitor gets a page in EquiTab's colours with the tag's facts and **Call the yard**, never the owners. The code is Racing Green with the EquiTab mark in the middle. **Built.** |
| [`HORSE_IDENTITY_AND_PEDIGREE_PLAN.md`](HORSE_IDENTITY_AND_PEDIGREE_PLAN.md) | Identity and pedigree on the horse page, for racing yards first: microchip, UELN and passport checks, a shared pedigree table, the pedigree diagram (a sideways tree with SVG lines), a records editor, a spreadsheet import with a review step, and later reading passports and Weatherbys PDFs. Includes a stress test of every way to get the data in. |
| [`PASSPORT_SCAN.md`](PASSPORT_SCAN.md) | Passport scan on Add horse (Dec 2026): a photo of the passport fills the form, the boxes to look at are marked **Check**, and the photo is kept in the horse's Documents. The set-up steps, what goes where, the cost and the data rules. Built, off until `GROQ_API_KEY` or `ANTHROPIC_API_KEY` is set and the yard switches it on. |
| [`TRAINING_MODULE_PLAN.md`](TRAINING_MODULE_PLAN.md) | Training module: research, the owner's list checked against it, the owner's decisions, lots and the lot board, recording training for one horse or many, six pull requests (phases 1, 2a, 2b, 3, 4, 5), and two reviews. Phases 1 (record training), 2a (lots and training status), 2b (the lot board), 3 (week plan, riders, venues), 4 (workload facts, dashboard, print) and 5 (charges for sessions) are built, behind `TRAINING_ENABLED`. |
| [`TRAINING_DASHBOARD_PLAN.md`](TRAINING_DASHBOARD_PLAN.md) | Training Overview: a summary tab that is the Training landing page, the questions it answers, the layout, the first-run checklist, one header for every tab, and three phases (A, B, C). All three are built, behind `TRAINING_ENABLED`. |
| [`TRAINING_BOARD_REDESIGN_PLAN.md`](TRAINING_BOARD_REDESIGN_PLAN.md) | Training board redesign (25 Nov 2026): a review of the Training section against four priorities (plan, record, notes, share), the design method, a first-pass wireframe and its critique, and what is built: Done on a board row, a record sheet that asks the answer first, How it went, instructions, notes about a horse, a training profile for each horse, a Plan tab for the week, a note for the day, and Share. Behind `TRAINING_ENABLED`. |
| [`TRAINING_PLANNER_PLAN.md`](TRAINING_PLANNER_PLAN.md) | Training planner (Dec 2026): plan a day by lot, by rider, or in a riders × lots grid, as three views of one plan; drag, and tap then tap; one-day lots; boards with no lots. All three phases are built: the views, drag and tap then tap, one-day lots and boards with no lots. |
| [`UX_REVIEW_PLAN.md`](UX_REVIEW_PLAN.md) | UX and visual review (Nov 2026): findings and a phased plan for hierarchy, consistency and phone lists. |
| [`MARKETING_SITE_PLAN.md`](MARKETING_SITE_PLAN.md) | Marketing site (Dec 2026): how the public pages work, a review (20 findings), Google indexing and visibility, cookies and measurement under the 2026 UK rules, demo videos made by doing recorded actions again in an invented demo yard, phases M0 to M6 and the open decisions. Draft. |
| [`AI_SEARCH_PLAN.md`](AI_SEARCH_PLAN.md) | AI search (Dec 2026): how ChatGPT, Copilot, Google's AI answers, Perplexity and Claude find pages, what EquiTab has and lacks, and a plan in 6 parts to be named in their answers and turn those visits into enquiries. Part 1 built. |
| [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md) | Listings for the marketing site (Dec 2026): text and pictures ready to paste into Capterra, GetApp, G2, the Xero App Store and equestrian directories, with the claims that must stay true. |
| [`PRIVACY_ADVISER_PACK.md`](PRIVACY_ADVISER_PACK.md) | Questions for the legal adviser (Dec 2026): the facts about website measurement, the contact form and staff session recording, and the eight questions that plan items C1 to C7 and D6 wait for. |
| [`HORSE_PAGE_UX_REVIEW.md`](HORSE_PAGE_UX_REVIEW.md) | UI and UX review of the horse page (20 Nov 2026): what the page shows first (a Due strip, card order, the Timeline), actions, accessibility, forms, navigation and history, checked against the saas-ui-patterns library, with a five-phase plan. |
| [`UI_AUDIT.md`](UI_AUDIT.md) | Interface audit. |
| [`MOBILE_APP_PLAN.md`](MOBILE_APP_PLAN.md) | The main app on a phone (22 Nov 2026): how it is used, what was measured, findings for reliability, speed and the layout of key information, the route to an installed app and to the app stores, and a six-phase plan. |
| [`TESTFLIGHT_PLAN.md`](TESTFLIGHT_PLAN.md) | The iPhone app on TestFlight (10 Dec 2026): the Apple account (enrol as an organisation now), staging first, multi-tenancy now (changed on 10 Dec), one app and one address for every yard, Sign in with Google in a system sheet, what a native shell breaks in the code (Google sign-in, web push, the service worker, files, links), the App Store rules, the order of work, tests on a real iPhone, costs and decisions. Proposal. |
| [`TESTFLIGHT_READINESS_REVIEW.md`](TESTFLIGHT_READINESS_REVIEW.md) | The iPhone app, reviewed before the first TestFlight build (20 Dec 2026): speed, what was not ready (downloads, permission texts, the required device), the look and feel (the start picture, long press, Help in the app), what was built, and what was looked at and not changed. Built. |
| [`market/platform-module-model.xlsx`](market/platform-module-model.xlsx) | Modular five-year model: customers buy a core and add modules (Yard only, Yard + Field, Stud, Race yard, Vet practice software, Farrier), with payments, costs, investor return and a build-your-own price sheet. |
| [`market/board-review/`](market/board-review/README.md) | AI C-suite and board review of the business model: the recommended commercial model, price list, build plan, funding path and first 90 days. |

## Tests

- Unit tests: `python manage.py test`, on SQLite and on PostgreSQL in CI.
- JavaScript tests: `node --test 'static/js/tests/*.test.js'`.
- Browser tests: [`../horse_management/e2e/README.md`](../horse_management/e2e/README.md). Chromium uses the real app at phone size and at computer size. CI runs them on each pull request.

## QA history

Point-in-time records. They cite the scripts in `horse_management/tools/qa/`.

- [`QA_REPORT.md`](QA_REPORT.md)
- [`FULL_QA_REPORT.md`](FULL_QA_REPORT.md)
- [`MOBILE_QA_REPORT.md`](MOBILE_QA_REPORT.md)
- [`REMINDERS_QA_REPORT.md`](REMINDERS_QA_REPORT.md)
- [`BUGFIXES.md`](BUGFIXES.md)
