# Marketing site: review and plan

Status: **Built (8 December 2026).** Every part of this plan that Claude can do is done and live on c-gate.app. What is left needs you or your legal adviser (table below). All decisions are made, except D6 (the adviser) and D9 (for now: keep the form).

**What is left**

| What | Who | Where |
|---|---|---|
| Check the privacy policy text: cookies, measurement, website enquiries (C1, C3, C4), the consent box (C6), staff session recording (C7), and how long to keep enquiries (D6). Send them [`PRIVACY_ADVISER_PACK.md`](PRIVACY_ADVISER_PACK.md). Staff session recording in the app stays on until they answer (your choice, 8 December 2026). | Legal adviser | Section 4.3 |
| **Google: done (8 December 2026).** c-gate.app is verified by the HTML tag (`GOOGLE_SITE_VERIFICATION` on the Railway Web service; keep it), added to Search Console with you as owner, and the sitemap is submitted. **Bing: done (8 December 2026)**, by the import from Search Console, and the 9 pages are sent with IndexNow. | Done | `GO_LIVE_CHECKLIST.md` 8.3, 8.4 |
| Add the outside monitoring: the uptime checks on `/_health/` and Home (Better Stack or UptimeRobot), and a Healthchecks.io ping for each scheduled task (`CRON_HEARTBEAT_URL` on the worker). **Not set up yet (checked 8 December 2026):** nothing outside the app warns you if the worker stops. You will do this later; Claude can make every check if you give it the two API keys. | You | `GO_LIVE_CHECKLIST.md` 1.4, 8.5 |
| Make the listings. Each needs a company account in your name. | You | [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md) |
| **AI search (new, 8 December 2026):** do part 2 of [`AI_SEARCH_PLAN.md`](AI_SEARCH_PLAN.md): Capterra, reviews, G2, YouTube (Bing and Brave are done), and answer decisions A1 to A4. | You | `AI_SEARCH_PLAN.md` sections 5 and 11 |
| Choose more search pages, from Search Console data | You, then Claude, after 4 to 6 weeks of data | Section 3.4 |
| Add social profiles to the footer and the `Organization` data (S7) | Claude, when you have profiles | Section 3.2 |
| Delete the Cloudflare, PostHog and Railway keys from the Claude environment, when Claude no longer needs them | You | The environment's settings |

The dated notes below say what was built, and when.

**Built:** M3 (search indexing, #424), M4 (phone and accessibility, #426), and M1 except F9 (the offer per D1, the hero's Pro words, the hero cards that agree with the demo, one "Onboarding included" less). **Built since:** F9 (#427), the demo video tools (#427), the features grouped by the app's areas, Yard, Manage and Office (D12, D13, #428), M6's pages: `/features/yard/`, `/features/manage/` and `/features/office/`, each with its videos, its steps and a `VideoObject` for Google, and S9 (a "not found" page in the site's style).

**M2 built (7 December 2026): C1, C3, C4 and C5.** The public pages count visits with PostHog in memory, with a "Do not measure me" control. The privacy policy has a cookie list and a "Website enquiries" section. Enquiries are deleted after 2 years. A legal adviser checks the wording before launch. The `/ingest/` relay sends PostHog no IP address for a visitor who is not signed in, and PostHog discards IP addresses too. C6 and C7 are not changed.

**Hero, changed on 7 December 2026 (your feedback):** the yard plan drawing is replaced by one invoice in three steps: Cgate makes it from the yard's records, it goes to Xero, and the owner gets it by email and pays (matched in Xero). The words are shorter. The site does not name QuickBooks: the app has no QuickBooks link.

**Checked on 7 December 2026:** backups are on (D3): every night at 02:00 an encrypted copy of the database and the media goes to the R2 bucket `yardway-backup`. PostHog discards IP addresses in the project that the site uses.

**PostHog dashboard, 8 December 2026:** "Website (c-gate.app)" in the PostHog project ([link](https://eu.posthog.com/project/265216/dashboard/1190552)). It has 6 charts:

1. Website visits a day.
2. New visitors a day: visits minus "Sign in" clicks.
3. Demo requests, by week: contact forms sent, and "Ask for a demo" clicks (earlier "Book a demo").
4. Visits by page.
5. Button clicks, by name.
6. Where visitors come from.

Each chart counts the public pages only (filter: `properties.$process_person_profile = false`). The app's own events are not in it. A signed-in user is never counted. A signed-out user who opens Home to sign in is counted as a visit, so chart 2 takes "Sign in" clicks away. Chart 2 is an estimate: one page view counts once, and one "Sign in" click takes away one.

**Videos, 7 December 2026:** all 7 made again with British dates, checked frame by frame (invented data only), and in the R2 bucket `cgate-videos`, folder `v1`. Their posters and captions are in `static/marketing/videos/`. `MARKETING_VIDEO_URL` on the Railway Web service is `https://pub-241ff4861fd04d038bf6fa96c30d5fbf.r2.dev/v1`.

**Videos on phones, fixed on 8 December 2026 (your report):** the short films on Home did not play on phones. Their WebM files were in full-colour 4:4:4 (VP9 profile 1). The cross-fade in `quick.py` made that format, and most phone chips cannot decode it. A browser that picks the WebM does not then try the MP4. The fix: `quick.py` now makes 4:2:0 (profile 0), and the 7 short films are made again. The WebM type now names its codec (`vp9`), so a browser that cannot play it takes the MP4. If a phone refuses to start a film by itself (Low Power Mode, data saver), Home shows the film's controls. All films are in a new folder, `v2`, because a phone can keep a bad file for a year. `MARKETING_VIDEO_URL` is now `https://pub-241ff4861fd04d038bf6fa96c30d5fbf.r2.dev/v2`. The `v1` files stay, so pages that are already open still work.

**Videos made larger, 8 December 2026 (finding 29 in `DESIGN_REVIEW.md`):** the app text in the films was too small to read. All 7 films, their short versions and posters are made again: the browser shows the app at 1152 × 720 at 2x, and the app fills the frame (no window or grid). They are in the folder `v3`, and `MARKETING_VIDEO_URL` is now `https://pub-241ff4861fd04d038bf6fa96c30d5fbf.r2.dev/v3`.

**Speed, measured on 8 December 2026 (S8):** Lighthouse, phone profile, on the live site:

| Page | Speed | Accessibility | Best practice | SEO | Largest paint |
|---|---|---|---|---|---|
| Home | 97 | 96, then 100 after a fix | 100 | 100 | 1.4 s |
| Pricing | 98 | 100 | 100 | 100 | 2.3 s |
| Yard features | 96 | 100 | 100 | 100 | 2.8 s |
| Contact | 99 | 100 | 100 | 100 | 2.0 s |

The fix: the hero's green "Paid" chip faded in, and a fade passes through weak contrast (3.4:1). It now pops in at full colour (5.1:1). The server answers in 9 to 150 ms, so a cache in front of the pages (F20) is not needed now. Home is 278 KB of HTML, 24 KB compressed (F19). The only other notes are about PostHog's script: 94 KB unused, and a 5-minute cache set by PostHog.

**Home, 8 December 2026 (your feedback):** "See it working" on Home was a hand-built HTML copy of the app, made before your recordings, and it looked strange next to the real app. It is replaced by the quick versions of the real videos: one tab for each part of the app, Locations first, each 11 to 16 seconds (`tools/demo_videos/quick.py`), with a link to the full video. The Locations video is called "Locations" now, and it is first on the Yard page. Home is lighter too: the old demo was most of its HTML.

**Home, 9 December 2026 (your feedback):** "See it working" has 4 tabs, in this order: Horses, Locations (with arrivals), Finances (charges and invoices) and Health (the vet and the condition tracker). Then Training and Breeding, greyed under "Coming soon": each opens a still, what it does and the design partner sign-up. Each tab plays one short film, 10 to 16 seconds, cut from one or two full films (`content.HOME_FILMS`, `tools/demo_videos/quick.py`, in `v3/home/`). The full films on the feature pages do not change.

**Home and Contact, 9 December 2026 (your feedback):** the film section's lead says what the joined-up records do for a yard. "Better records in the yard" is one screen: one "See all the features" button to `/features/yard/`, Yard and Office side by side with each part by name, and "One record, used everywhere" (`content.JOINED`): 4 jobs in the yard and what each does in the office. On first view they light up once, under 5 seconds, with the parts they use. The menu's Features, `/features/` (301) and About's link go to `/features/yard/`, not to Home. Beside "A horse CRM for your whole yard", an invented racehorse's pedigree (`content.PEDIGREE`) builds as the page scrolls, then opens as its horse page in the app (`_pedigree_build.html`). Later the same day (your feedback): the build is slower (it uses most of the time the picture is in the window), and at the end a camera moves back from the tree to show the whole horse page round it: the side bar, the horse, its owner and box, its timeline and record. Invented data only. Contact is one short screen: the heading and next steps on the left, the form on the right, Send in view on a laptop.

### Home: the two offers as one flow (your request of 16 December 2026)

The section "Two ways we help your yard" now shows how the two offers help each other.

1. **Heading:** "Better records make better books". Under it, as a smaller line, the changing "From a farrier visit to a paid invoice" (as before, with its pause button).
2. **A bridge.** The CRM's Invoices node ("Sent to owners") is joined across the gap to "Invoices paid" in Finances & payroll, at the same height. On a phone the panels are one above the other, and the bridge is a short line down between them.
3. **One flow.** On hover or focus anywhere in the section, it plays once, about 3 seconds, left to right: the CRM's lines, Invoices, across the bridge, the paid invoices, the books, then a tick for each job. On a phone it plays once when the bridge is in the middle of the screen. With less motion asked for, nothing moves.
4. **Three results** under the panels, each lit as the flow reaches it: Less admin, Paid sooner, Books kept. No figures, because we have no data for them yet.

### Home: two offers in place of the invoice section (your request of 15 December 2026)

The section under the hero was "From a <visit> visit to a paid invoice", with the invoice walk-through. It is now **"Two ways we help your yard"**: two large soft panels side by side (one above the other on a phone), each with a small diagram, a title and one line under it.

1. **CRM.** A horse's record in the middle, joined to Owners, Health, Locations, Invoices, Staff and Xero. Link: "See the features" (`/features/yard/`).
2. **Finances & payroll** (tag: "Service add-on"). Owner payments go into the yard's books, and from the books to Bookkeeping, Payroll, VAT and the tax return. Our team does this work. Link: "Ask about finances" (`/contact/?topic=finances`, a new Contact topic, "Bookkeeping, payroll and tax").
3. **Motion.** On hover or keyboard focus, a pulse runs along each line and the nodes light up, one after another. On a phone it plays once when the panel is in view. With less motion asked for, nothing moves.
4. **Taken out:** the changing word, the invoice walk-through (`_hero_flow.html`, its script, styles and example data). The billing story is still in the Invoices feature tile.

Files: `templates/marketing/_offers.html`, `content.OFFERS`, "Two ways we help" in `static/css/home.input.css` and `static/js/marketing.js`. No price for the service is on the site yet.

### Home like Notion: "Location to Horse View" (your request of 10 December 2026)

What you like on notion.com: the centred heading, and the demo of the app in a window on a painted background, so it looks like the app on someone's screen.

1. **Hero.** Centred heading and lead on a light background. Under them, a browser window with the app in it, on a painted background in our own colours (made for us; not Notion's picture). Internal name of the flow: **Location to Horse View**.
2. **The flow**, animated with a pointer, about 20 seconds, with a pause button:
   1. Locations: the map of the yard, and the list of fields.
   2. A click on The Big Field: the map zooms in, and the field's panel shows its horses.
   3. A click on a horse: its quick view slides in, with its photo.
   4. Open full profile: the horse's page, with its placement, pedigree, due list, timeline and record.
   5. Treatment: "Cold hosed" is chosen and recorded; it shows at the top of the timeline.
3. **Real pictures, invented words.** The map and the horse photos are real (from your yard). Every name on the screen is invented: horses, owners, the site ("Hill Farm"), the pedigree, the user ("Sam Carter"). The road and farm names on the map are taken out, so the picture does not show where the yard is. The map keeps "© OpenStreetMap contributors".
4. **On a phone**, the camera moves to the part in use, so the words can be read. With less motion asked for, one still of the horse's page shows.
5. **The section below the hero** (as Notion's second section): a centred heading, the invoice animation that was in the hero (a farrier visit to a paid invoice in Xero) in the middle, with a few small icons round it, and three short columns under it.
6. **The header** is white on every page: there is no dark hero for it to sit on now.

Status: built on 10 December 2026. Files: `templates/marketing/_location_to_horse.html`, `static/marketing/l2h/` (backdrop, map and horse pictures), `content.L2H_FIELDS`, `content.L2H_HORSES`, `content.INVOICE_POINTS`, and the "Location to Horse View" part of `js/marketing.js`. A test checks that no name from the yard's own screens is on Home. The racing yard took its place on 17 December 2026 (the 3D scene, and a picture on a phone), and the demo's code was removed on 28 December 2026. The app's frame (`.l2h-*`), the map of the yard and the small horse pictures stay: the feature tiles use them.

### About, in the style of notion.com (your request of 11 December 2026)

1. The heading ("A horse CRM, built by those doing it", your wording of 11 December 2026) and the short intro in the centre, then your three farm photos (the horses at the gate, the farm from the air, a mare with her foal) in one even row: the same size, no frames and no captions (your request: professional, not cheesy). Each has words for screen readers. The photos have a light colour grade and stay small on the screen.
2. Live numbers from our own yard on Cgate (your request: our real numbers, to show that Cgate is in use and growing). Up to 7 numbers in large type: sites with horses on them now, barns, fields, every horse ever on Cgate, owners, health records and invoices generated. The site counts them from its own database once an hour (`marketing/stats.py`). A number at 0 is not shown. The numbers count up once when they come into view, but not when the reader asks for reduced motion. A green dot and the words "Live from our own yard on Cgate" sit above them. A small line under them says where they come from: "Counted from our live database. Updated every hour."
3. Why we built it, in one narrow column, centred (your request of 11 December 2026); what Cgate does for a yard, in lighter cards; how we work with a yard, in the centre.

### Billing co-owners of a horse (13 December 2026: "continue improving the website")

A search page, [`/horse-co-ownership-billing/`](https://c-gate.app/horse-co-ownership-billing/), in the Office area: three steps; "A spreadsheet, or Cgate", task by task (each owner's share, the odd penny, an extra for one owner, each owner's invoice, sending); the Invoices film; the price; six questions. True of `invoicing/services.py` today: livery and extras split by share, each share rounded to the penny, the main contact's invoice takes the rest, an extra can name who pays. **Not claimed:** a change of owners part way through a month (`docs/OWNERSHIP_WITH_DATES_PLAN.md` is not built).

### Horse owner updates (13 December 2026: "continue improving the website")

A search page, [`/horse-owner-updates/`](https://c-gate.app/horse-owner-updates/), in the Office area: "What your owners see" first (the email and the owner's page), then three steps (Cgate drafts it, you add your word, every owner gets it), what the yard does and what the owner gets, the Invoices film, the price and seven questions ("Does Cgate send updates by itself? No."). Every claim is from `docs/OWNER_UPDATES.md`; Owner updates is on in production. The Office page lists it under Read next.

### Your data (your request of 13 December 2026)

A page, [`/your-data/`](https://c-gate.app/your-data/), on how Cgate keeps a yard's records safe, linked from the footer of every page and from the Pricing note. Six cards (safe sign-in; the right access for each person; backed up every night; photos and documents; yours to take with you; privacy), a link to the privacy policy, six questions (with FAQPage data) and its own share picture.

Only what the app does today, from the code (settings, two-step sign-in, roles, audit log, backups, exports, erase, signed file links, cookie-less visit counts). **Not claimed**, because nothing confirms it: a hosting region, encryption at rest, certifications, a tested restore (only a log in `docs/BACKUP_RESTORE.md`), separation between yards in the database (row-level security is off), and `security.txt` (not live until `SECURITY_CONTACT` is set). Security reports go to the Contact page.

### Demos that play on their own (your request of 15 December 2026; built)

**Your request:** a demo must not need the scroll to move. It plays when you click its tile. The scroll speeds it up, or takes it back in time, and a note on the screen says so.

**What changes for a visitor**
- **It plays.** "See it working" opens the demo, and it plays on its own, step by step, as a short film does. Each demo takes 10 to 28 seconds: 1.2 seconds a step at least, and enough time between two steps for the pointer to move and click.
- **Scroll to speed up or go back.** Scroll down (or swipe up on a phone) to go forward faster. Scroll up (or swipe down) to go back. When the scroll stops, the demo plays on from that point.
- **The note**, at the foot of the open demo: "Scroll to speed up or go back" (on a phone: "Swipe to speed up or go back").
- **A timeline** in place of the progress bar: drag it, or click on it, to go to any point. With the keyboard, ← and → go to the step before or after; Home and End go to the start and the end. A screen reader hears "Step 3 of 9".
- **Pause and play.** A button pauses the demo and plays it again (WCAG 2.2.2: a moving part that runs for more than 5 seconds has a pause). At the end, the button says "Play again".
- **Demos in parts** (Owners, Charge tracking): at the end of a part, the next part starts by itself after a short wait. At the end of the last part, the demo stops. "Next" goes to the next tile.
- **Less motion asked for:** the demo does not play by itself. It opens at its last step, as now, and the visitor can play it, scroll it or use the timeline.
- **Without the script:** no change. The tiles show their stills, with no button to open.

**How it is built (`js/marketing.js`, "Feature tiles"; `_tile_overlay.html`; `home.input.css`)**
- The open demo keeps its tall scroll track: the scroll position is the time in the demo. Playing moves the scroll position forward, a little at each frame. So scrolling and playing are the same thing, and "speed up" and "go back" need nothing more.
- A scroll that the script did not make is the visitor's. Playing waits while the visitor scrolls, drags the timeline or uses a key, then goes on from there.
- The time a demo takes comes from its own steps (`content.SCROLL_DEMOS`), so a new demo needs no setting.
- Playing stops when the demo closes, and while the browser tab is hidden.

**Checks (all passed):**
- A browser test of each behaviour: it plays on its own; a scroll down jumps ahead, waits, then plays on; a scroll up goes back; Pause holds it, and a scroll then moves it but it stays paused; ← and → go a step back or on ("Step 7 of 18"); End stops it ("Play the demo again"); a scroll back after the end plays on; Owners plays on into Owner updates; Feed and hay plays to its end in 13 seconds; with less motion it opens at the end and plays only after Play; on a phone a swipe moves it, and the note says "Swipe".
- axe on Home, the Features page and an open demo (a computer, a phone, less motion): no problems. Without the script: no change.
- The tests, ruff, the script tests and the full suite.

### Main features on Home, and a Features section made of tiles (your request of 15 December 2026; built)

**Your request:**
- "See each part working" on Home shows only the main features: Horses, Stables and fields, Owners (the line says it includes owner updates), Charge tracking (the line says farrier, vet, feed, hay and other extras), and Finance and invoices.
- Then a "See more" tile. It shows the features that are coming, and it takes you into the Features section.
- The whole Features section gets the same tile format, design principles and colours as the Home section.

**Your decision (15 December 2026): "Build with your picks".**
- D-S1: one Features page made of tiles. The 3 old pages send you to its parts.
- D-S2: the films leave the Features page. An open demo cut from a full film links to it: "Watch the full video".
- D-S3: Owners and Charge tracking open one demo in parts, with chips.

**Home, 5 tiles and "See more"** (each line has 8 words or fewer)

| Tile | Line under the title | What it opens |
|---|---|---|
| Horses | Each horse's records in one place. | The Horses demo |
| Stables and fields | See where every horse is. | The Locations demo |
| Owners | Owners, shares and weekly owner updates. | 2 parts: Owners, then Owner updates |
| Charge tracking | Farrier, vet, feed, hay and extras, all billed. | 3 parts: Farrier and vet, Feed and hay, Extras from the yard |
| Finance and invoices | Monthly invoices, sent to Xero. | The Invoices and Xero demo |
| **See more** | More in Cgate, and what comes next. | No demo. "Also in Cgate": Staff and the rota, Door tags (for racing yards), Never miss a thing. "Coming soon": Training, Breeding. Its button "See all features" opens `/features/`. |

- **A demo in parts:** a chip for each part, at the top of the open demo. A chip opens its part. "Next" goes to the next part, then to the next tile. Since "Demos that play on their own" (above), a part plays on into the next part by itself.

**The Features page, `/features/`** (`templates/marketing/features.html`)
- The same tiles (`_tile.html`), photos, colours, short lines and full-screen demos (`_tile_overlay.html`) as Home, in a grid.
- A row of links at the top to each part: **Yard** (Horses, Stables and fields, Health and farrier, Feed and hay, Door tags with "Racing yards"), **Office** (Owners, Owner updates, Extras from the yard, Invoices and Xero, Staff and the rota), **For everyone** (Never miss a thing) and **Coming soon** (Training and Breeding, their points, and the design partner card).
- Under Yard and Office, "Everything in …": each feature group as a card in its tile's colour, with its points and its help guide.
- "What your owners see" after Office, "Read next" (Pricing and every search page), and the call to action.
- **The old pages** `/features/yard/`, `/features/office/` and `/features/manage/` send you, for good (301), to `/features/#yard`, `#office` and `#coming`. The menu, footer, 404 page, About, the phone section and the search pages link to the new page. The sitemap and robots rules name `/features/`. The share picture is the Yard one (the Locations screen).
- **The films:** on the search pages, as before. On Home and the Features page, an open demo cut from a full film has "Watch the full video", when the films are on line.
- **Styles:** the page uses Home's tile styles (`css/home.css`, now 8.4 KB) and loads the demos' screens (`css/demos.css`) when it is quiet, as Home does.
- **Taken out:** the old area page and its parts (`feature.html`, `_groups.html`, `_coming.html`, `_soon_film.html`), and its words in `content.py` (`AREA_PAGES`, `area_page`).

**Checks:** the marketing, search, help centre, racing, speed and format tests (307), the full suite, ruff, axe on Home's tiles, the Features page and an open demo with chips (a computer, a phone, less motion: clean), and the pages without the script (the tiles show, with no open button).

### 4 more tiles: Feed, Staff and the rota, Door tags, Extras (your request of 15 December 2026; built)

**Your request:** add tiles for Feed, Staff and the rota, Door tags and Charges. Each tile works like the 9 tiles that were live: it opens a full-screen demo of the app, and you scroll through it.

**Your decision (15 December 2026): "Build with your picks".**
- D-M1: Door tags is a tile on Home, with the badge "Racing yards".
- D-M2: one row of 13 tiles, in the order of the money (below).
- D-M3: the photos on the site now, each with a new colour, until you send your own.

**How this was checked:** from the code, and from the real screens in the invented demo yard (`tools/demo_videos/seed_demo.py`). Every name is invented. Feed, Staff and Extras have no server switch, so they are on for every yard. Who can use each one comes from the roles. Door tags are on only for racing yards: a new yard has racing off until we turn it on. A test reads each message and label from the app's own code, so a change in the app shows in the tests.

**The row, with 13 tiles:** Horses, Stables and fields, Health and farrier, **Feed and hay**, **Extras from the yard**, Owners, Invoices and Xero, Owner updates, **Staff and the rota**, **Door tags** ("Racing yards"), Never miss a thing, then Training and Breeding ("Coming soon").

**What each new demo shows** (each starts on the full screen of the app):

| Tile | Line under the title | The demo (real labels) |
|---|---|---|
| **Feed and hay** | "Hay to the field, split between owners." | Top Field, 4 horses → **Feed Out** → "Feed out at Top Field": Hay, 2 Round Bales, £70.00 → "Recharge this cost to horse owners in this location": £17.50 per horse → **Record Feed Out** → "Feed out recorded for Top Field." and "Recharge sent to the Office to approve: 4 requests." → Feed History: "Recharged". |
| **Extras from the yard** | "Staff ask. The office approves." | Charges → To approve: "No charge requests wait". A groom's phone: Willow → **Request charge** → Transport to the vet, £45.00, from the price list, with the receipt → **Send to the Office**. The screen: To approve (1), "Price list" → **Approve: Willow** → "Bill the owner", Lucy Grant → "Approved: £45.00 for Willow is on the next invoice." |
| **Staff and the rota** | "Who is on, and hours for payroll." | Rota: Josh Reed is put on all day on Saturday → **Save the rota** → "Rota saved. 1 change." → Hours → **Start from the rota** (all day is 8 hours, a morning is 4) → H for Ella Hughes on Friday → **Save the week** → Month → ← to last month → **Mark as sent to payroll**. |
| **Door tags** | "Name tags in each owner's colours." | Copper Comet → ⋯ → **Door tag** → each line from the horse record, and the app's own preview in Olivia Reed's colours → the owners line typed shorter: "Typed for the tag" → **Save and open PDF**: the tag, C6. |

**Changed from the plan, to stay true to the app:**
- **Rota:** no "Copy last week" step. The demo changes one cell, so the app's message is "Rota saved. 1 change.". The Month step goes back to last month, because only a month that is over can go to payroll.
- **Feed:** the demo ends on the field's Feed History. The stock step is left out: stock goes down only when a delivery with a cost is in.
- **Door tags:** the demo ends on one tag's PDF. Printing a whole barn stays on the Racing page.

**How it is built:**
- The 4 demos: `see_it/_feed.html`, `_extras.html`, `_rota.html` and `_doortags.html`, with their steps in `content.SCROLL_DEMOS` and their data in `marketing/demo.py` (`feed`, `rota`, `door_tags`). The dates move with today.
- Door tags use the app's own tag preview (`templates/racing/_door_tag_preview.html`), drawn by the app's tag code. A copy in a demo has no id (`in_demo`), so the 3 copies do not share one.
- Each new tile has a still of its demo's first screen (`static/marketing/see_it/still-*.webp`, about 20 KB each).
- **Styles:** the screens of all 11 demos are in their own file, `css/demos.css` (12.2 KB compressed). The page loads it when it is quiet, or when the pointer comes to the tiles. A demo opens only when the file is in (or after 3 seconds). Home's own stylesheet fell from 16.8 KB to 7.7 KB. The rules of the old scroll section, which no page used, are gone.
- On a phone, the camera zooms in on the part of the screen that each step uses.

**Checks:** the tests (299, with the racing tests), ruff, the script tests (349), axe on the row and on each new demo when open (a computer, a phone, less motion: clean), a demo opened before its styles arrive (it waits, then opens styled), and the 7 older demos after the style split.

**Not claimed:**
- Feed by a phone message ("fed 1 large bale top field"). It works only when the messaging bot is set up in production, and that is not confirmed.
- Extras for a group of horses from staff. Staff ask for one horse at a time. Only the Office adds an extra to a group.
- Door tags for every yard.

**Still open:** your own photos for the tiles, when you have them: hay fed out in a field, a groom at work, a stable door with a name tag, and a horse box or a receipt.

### "See it working": feature tiles (your request of 15 December 2026; built, in place of the 3 acts)

**Your idea:** split each feature out into tiles that fold over each other, as on notion.com. A tile opens over the page, and you scroll through a quick demo that starts from the full screen of the app, as a user sees it. Short words, with a small line under each title on what the feature gives the yard. More tiles can come later.

**Your decisions (15 December 2026):** the tiles replace the 3 acts (D-T1). Not answered, so the prototype's choices stay, and you can change them: the scroll moves an open demo (D-T2); the 9 tiles below (D-T3); photos with a colour (D-T4).

**What is built:**
- **The row:** "See each part working", with arrows. 9 tiles (13 since "4 more tiles", above), each over the edge of the one before, each with a title, a short line, a photo with a colour, and a still of the app. A tile opens wider on hover.
  - Horses ("Each horse's records in one place.")
  - Stables and fields ("See where every horse is.")
  - Health and farrier ("Know what is due. Bill the owner.")
  - Owners ("Bill each owner by their share.")
  - Invoices and Xero ("Monthly invoices, sent to Xero.")
  - Owner updates ("Drafted each week. Add a voice note.")
  - Never miss a thing ("What needs doing, in one list.")
  - Training and Breeding ("Coming soon", with no demo).
- **Open:** "See it working" opens the demo over the page: the full screen of the app, with the pointer and the clicks. The scroll inside it moves the demo on, and back. There is a progress bar, "Next" to go to the next feature, and Esc or ✕ to close it (the focus goes back to the tile). The demos are the full-screen demos made from your screenshots (`see_it/*.html`, `content.SCROLL_DEMOS`).
- **New demo: Owner updates** (`see_it/_updates.html`), from your screenshots of Owners → Updates. Olivia Reed's update for Copper Comet needs the yard's word → Add your word: a word, plans, two photos and a voice note → Save: Ready → Send now.
- **Remade: Never miss a thing** (`see_it/_notifications.html`). The day's summary comes at 07:00 by email and on the phone → the notifications → Needs action → Record vaccination, for 3 horses. WhatsApp and "Reply YES" are gone: they are not built.
- **Phone:** the tiles scroll sideways, one at a time. The open demo fills the screen, and the camera zooms in on each step.
- **Without the script:** the row of tiles with their stills, and no button to open a demo. **With less motion asked for:** a demo opens at its last step.
- **Taken out:** the 3 acts (`_flow.html`, `flow/*`, `content.FLOW`, `demo.flow`, their styles, script and tests). Home's own stylesheet is 16.8 KB (the limit is 20 KB).
- **Checks:** the tests, axe (the row and an open demo, on a computer, a phone and with less motion: clean), and no open button without the script.

### "See it working" by role (15 December 2026; built, then replaced the same day by the feature tiles)

**Your point:** the section shows functions, not outcomes. A yard has three core users: the yard staff, the trainer or manager, and the office. Together they send out the invoices and the owner updates. The section must show that, quickly. "Never miss a thing" is part of the story: reminders and records sent from a phone.

**The story, in 3 acts.** The section stays frozen as it does now, and the scroll moves each act on and back. It takes about 4 screens of scroll, not about 9 as now.

| Act | Screen | What the visitor sees | Outcome line (draft) |
|---|---|---|---|
| 1. Record | 3 small windows, side by side, each with a role label. They move at the same time. | **Yard staff:** the map → Barns → Top Barn → Copper Comet → **Move** into box 1. Then a message from a phone: "fed 1 large bale top field", and Cgate records the feed out. **Trainer or manager:** Horses → Copper Comet → **Record** → **Vet visit**: reason, cost £85.00, a photo → Save → the visit on her timeline. **Office:** Owners → Olivia Reed (her racing colours) → her horses and where they are → **Updates**: "1 waiting: Copper Comet". | "Everyone records it once, where they are." |
| 2. Charge and update | The 3 windows join into 2 larger windows. | **Charges:** the vet visit from act 1 is a charge on Copper Comet already. Then **Add charge**: transport to the races, Copper Comet ticked, "Bill to: each horse's current owner", £60.00 → Add Charge → both on the Charges list. **Owner update:** the notification "2 owner updates to send" → Open → Copper Comet's weekly update: "Needs your word" → **Add your word**: a word from the yard, plans ("Aim for Ludlow on Thursday"), a photo and a **voice note** (0:24) → Save → "Ready". | "Each job becomes a charge or an update, with no double entry." |
| 3. Send | The 2 windows join into 1. | Invoices → **Generate Monthly** → the drafts → Olivia Reed's invoice, broken down: livery by the day, the vet visit, the transport, each at her 60% share; Net total, VAT, total → the PDF as she gets it → **Send**: to her by email and to Xero. The list goes from "Draft" to "Sent" one by one. The owner update shows "Sent" too. Later, the payment comes back from Xero and the invoice shows "Paid". | "Invoices and updates go out, right first time." |

**Between the acts:** a short join (about 0.3 screen of scroll). The windows move together and get larger. Thin lines show what feeds what: the yard staff and the trainer or manager into Charges; the trainer or manager and the office into the Owner update.

**"Never miss a thing" (your answer: woven in, not its own act):**
- **Act 1:** the yard staff's phone message becomes a record. The demo says "a message from your phone" and names no messaging app (your answer). WhatsApp is not named: it is not built.
- **Act 2:** the notifications panel (New, Needs action; Overdue, Health, Yard, Money, Movements) opens the owner update from its reminder, "2 owner updates to send: read, add your word, send".
- **Not shown:** the "lot board" reminder (Training is not live).

**Voice notes (your request):** the owner update in act 2 adds a voice note, and the outcome line under act 2 names it: "Add your word, photos and a voice note."

**What stays:**
- The teal section and the frozen heading.
- The clicks that are easy to see.
- The scroll prompt and "Skip the demos".
- The reduced-motion and no-script versions: each act's last step, still, one under the other.

**What changes (my recommended choices: you did not answer these, so tell me to change any):**
- **The tabs go.** In their place is a row of 3 steps with a progress bar: "1 Record", "2 Charge and update", "3 Send".
- **The 6 old demos and the Training and Breeding stops go from Home.** Training and Breeding stay "coming soon" on the Manage page, Pricing and the racing page.
- **The heading becomes about outcomes:** "One record for the yard, the trainer and the office", with "Invoices and owner updates go out with no double entry." under it.
- **On a phone (390 px wide):** act 1 shows the 3 roles one after the other, with a role chip above, each for about a third of a screen of scroll. Act 2 shows the 2 windows one above the other, each half as high. Act 3 is one window.
- **The phone message** is in the yard staff window, after the move (one window, two actions), not a 4th thing on the screen.

**Truth check (each step is in the app today):**
- Moving a horse to a stable (Barns: on in production).
- A vet visit with a cost bills the owner (the Add charge form says so: "use that record's own button: it keeps the health record and the next due date, and bills the owner too").
- Add charge: tick horses, bill each horse's current owner, an amount per horse.
- A message from a phone ("fed 1 large bale top field") makes a feed out record (`docs/MESSAGING_CAPTURE_PLAN.md`, 6a). **To check:** this works only when the messaging bot is set up in production. You chose "No app name", which means it is on.
- The weekly owner update: "Needs your word", a word from the yard, plans, photos and a voice note (`docs/OWNER_UPDATES.md`).
- Notifications: "2 owner updates to send".
- Draft invoices for the month, split by share, then sent by email and to Xero; payments come back from Xero.
- **Not shown:** Training (not live), WhatsApp (not built), and anything that sends by itself.

**Names:** the invented example yard from the racing page and the owner's view: Hill Farm Stables, Top Barn, Copper Comet, Olivia Reed (60%) and James Whitlock (40%). Your screenshots set the look only: every name, number, address and bank detail in the demo is invented, and the screenshots stay out of GitHub.

**Flows from your screenshots (15 December 2026):**
- **Horse record:** Horses list → select the horse → the quick view at the side (photo, Move, Record, Depart, Edit, the timeline) → **Record** (Vaccination, Farrier visit, Worming, Egg count, Vet visit, Condition, Other charge, Owner update) → **Vet visit** → the pop-out: date (Today), vet, reason, cost, photos → **Save**. Left out: the form's line about the training status, and Race entry in the menu stays (it is live).
- **Locations:** the map of all the land (fields with their counts, the key) → **Barns** → a barn (Move horses, Feed out, Stables, the horses here) → a horse's quick view ("Top Barn · Stable 1") → **Move** → **Open full profile**. The map is the real map with the place names and road names taken out, as in the current Locations demo (`see_it/_locations.html`). Left out: the Training button on the horse's page.
- **Owners:** Office → **Owners** (the Owners and Updates switch; Owes money, Overdue, Email not arriving, No email) → Olivia Reed → her panel: Outstanding, Unbilled, Horses; Create invoice, Statement; Contact; **Horses on the yard** with their places; **Updates** ("1 waiting", Send 1 now, Draft this week's, the last ones sent); Recent invoices. Her picture is her racing colours (royal blue, white chevron).
- **Charges:** Office → Charges (Charges, To approve, Costs) → **Add charge** (the pop-out: Service; Horses, ticked; Bill to: each horse's current owner; Type; Date; Provider; Amount per horse) → **Add Charge**.
- **Owner updates:** Owners → **Updates** (By owner, Quick update, Races; To do, Needs your word, Ready, No news) → an owner → their horses' weekly updates ("Needs your word") → **Add your word**: a word from the yard, Plans, Photos to send (Take photo, From gallery), **Voice note**, "Change what the app wrote" → **Save**.
- **Notifications:** the panel over the page: New, Needs action, All; Overdue, Health, Yard, Money, Movements; "2 owner updates to send" (Open), horse moves, low feed stock (Log delivery), "horses with no owner update for 14 days" (Quick update).
- **Invoices:** Office → **Invoices** (Invoiced and Outstanding; Draft, Sent, "Not sent · due date passed", the Xero mark) → **Generate Monthly** (year, month) → **Generate Invoices** → Olivia Reed's draft: Total, Paid, Amount due; the **line items** by horse; Net total, VAT, total → the **PDF** tab → **Send**. Left out: the Livery check banner. The PDF is drawn again with an invented yard, address and bank details.

**Screenshots:** all received. A phone screenshot of the barns is still useful, not needed.

**Built (15 December 2026):**
1. **The still frames** (you approved them): `templates/marketing/_flow.html` and `templates/marketing/flow/_act_record.html`, `_act_update.html`, `_act_send.html`. The words are in `content.FLOW`; the money is in `demo.flow` (this month, with its real number of days).
2. **The scroll** (`js/marketing.js`): the section stays at the top of the screen for about 4 screens of scroll (1.4, 1.4 and 1.3 for the 3 acts). The scroll moves each window step by step, and back. Each click plays once, going forward: a ring and a flash. The windows of an act that is over move together as the next act opens. A progress bar under each of the 3 steps fills as the act moves on.
3. **On a phone** (under 1024 px): one window at a time, with a smaller heading. Act 3's invoice opens over the list, then closes to show it sent.
4. **Fit:** the act is scaled to the screen's height. It fits on all 7 test screens (1024 × 768 to 1920 × 1080, 390 × 844 and 375 × 667). On the smallest phone the windows show at 76%.
5. **Without the script, or with less motion asked for:** each act's last step, still, one under the other.
6. **Taken out:** the 6 old demos (`_see_it.html`, `see_it/*.html`, `content.SCROLL_DEMOS` and `SD_*`, `videos.see_it`, their styles and script). The photos in `static/marketing/see_it/` stay: other parts use them. Home's own stylesheet is about 9.5 KB now, from 17 KB.
7. **Checks:** the tests (the old demo tests replaced), axe on Home (computer, phone, less motion), the fit on the 7 screens. Three greys were darkened for contrast, one of them in the hero demo.

**Decisions:**
- **D-R1. The role names.** Decided (15 December 2026): "Yard staff", "Trainer or manager" and "Office".
- **D-R2. Who does what in act 1.** Decided: option A. Yard staff: Locations (and the phone message). Trainer or manager: the horse's record (vet visit). Office: the owners.
- **D-R3. "Never miss a thing".** Decided: woven into acts 1 and 2.
- **D-R4. The phone message.** Decided: "a message from your phone", with no app name.
- **D-R5. The act 2 screens.** Decided: from your screenshots (received).
- **D-R6 to D-R9 (not answered: my recommendations are in the plan):** the old demos go from Home; the heading; one role at a time on a phone; the phone message in the yard staff window.

### Door tags on the racing page, and guide links (14 December 2026: "continue improving the website")

- **Door tags in your owners' colours** on the racing page (`_door_tag.html`, `content.DOOR_TAG`). Built in the app on 14 December 2026 (`docs/DOOR_TAGS_PLAN.md`, steps 1 to 3). The example tag is the app's own preview, drawn from the PDF's own layout (`marketing/demo.py`, `door_tag`), so the site and the paper agree. Copper Comet, box 1, in her owner's royal blue silks; every name is invented, as on Home and the racing example. Her age goes up on 1 January, as on a real tag.
- Also: a line in the racing page's barns and owners lists, its points and a new question; a line in the Yard page's Barns and stables group, marked "(racing yards)".
- **Not claimed:** door tags for every yard. Racing is on in a yard only when the yard's own switch is on, which we set up (section 15 of the door tags plan). The server switch `RACING_ENABLED` is on by default.
- **Each feature group links to its public help guide** ("Read the guide: Horses"), from `content.GROUP_GUIDES`. Owner updates has no guide in the app yet, so it has no link.

### Help centre (your request of 14 December 2026: "make some help articles public")

A public help centre, [`/help-centre/`](https://c-gate.app/help-centre/), linked from the footer of every page. It shows 15 of the app's 18 guides (`core/help.py`), each at `/help-centre/<slug>/`, in the app's groups. The words are the app's own guide templates (`templates/help/articles/`), so the site and the app always say the same thing (`marketing/help_centre.py`). Each guide has a list of the guides at the side, breadcrumbs (BreadcrumbList data), its questions as FAQPage data and one shared share picture.

- **Not public:** Training (off in production), Breeding (the site calls it "coming very soon") and Getting started (its sidebar and dashboard lines name both).
- A public guide renders with `public_help=True`. Five lines about Training and Breeding are in `{% if not public_help %}` (Health, Staff, Owners, Users and roles, Horses), so a signed-in user still sees them.
- A link from one guide to another goes to the public page of that guide. A link to a guide that is not public becomes plain words.
- The example horse names in the Horses guide are now invented (Bramble, Hilltop Bramble, Copper Ridge).
- **Fixed at the same time:** `robots.txt` did not allow `/your-data/`, so crawlers could not read it. The `Allow` lines are now made from the sitemap's list (`search.ROBOTS_ALLOW`), and a test checks every page in the sitemap.

### Polo yards (your request of 13 December 2026)

A search page, [`/polo-yard-software/`](https://c-gate.app/polo-yard-software/), built as the racing page: the same picture (now `_topic_visual.html`, from each page's "example"), with a barn of ponies and its moves, a quick update to a patron about three ponies, and the patron's November bill (3 ponies at 30 days of £45.00: £4,050.00). Your ponies and fields; your patrons and owners; three steps; Training, coming very soon (chukka planning is part of it); the Locations and Invoices films; the price; seven questions with honest answers ("Does Cgate plan chukkas and lots? Not yet."). Its own share picture, in the sitemap, the footer and "Read next". All true of the app today; names and amounts invented.

### Racing yards: barns and owners (your request of 13 December 2026)

A racing yard's focus is its barns and stables, and its owners. Barns and Owner updates are on in production (your answer); Training stays "Coming very soon" (your choice). Plan A, your choice: a page for racing yards, and small changes on Home.

1. **The page:** [`/racing-yard-software/`](https://c-gate.app/racing-yard-software/), a search page (`content.TOPIC_PAGES`), with its own share picture and in the sitemap, the footer and every search page's "Read next".
   - Under the heading, a picture rebuilt from the app's own screens: a barn's stables (centre aisle, 7 of 8 occupied, a job due), its stable moves, a race update ready to send (the app's own draft, word for word), and a November bill split 60% and 40% between two co-owners. "An example yard. The names and amounts are invented."
   - Your barns and your owners: two lists. How a racing yard uses Cgate: three steps. Training, coming very soon, with the design partner link. The Invoices and Charges films. What a racing yard gets, with the price. Seven questions, with honest answers: owners have no login today; Training is coming.
2. **Home:** under the hero, "Run a racing yard? See your barns and owners in Cgate". In "See it working", the Locations tab is now "Stables and fields": it opens the barns and shows who is in each stable (a separate Stables tab would show the same).
3. **Feature pages (your request of 13 December 2026):** two groups of their own. "Barns and stables" on Yard (a plan of each barn, who is in each stable, moves, swaps and undo, day turnout, each stable's history); the old "Fields and stables" is now "Fields and the map". "Owner updates" on Office (a weekly draft for each horse, your word, photos and a voice note, race news, every co-owner, a page for each owner, nothing sent by itself). The pricing tags add "Barns and stables" and "Owner updates" (in place of "Owner emails"), and the Yard and Office descriptions for search name them.
4. **What your owners see (your request of 13 December 2026):** on the racing page and the Office page, the update email and the owner's own page on a phone, rebuilt from the app's own (sent in the demo yard). Five points: from your yard, every owner, replies come back to you, quiet hours, a page for each owner with no password and no app. Still, so no pause button. The email's link needs `SITE_URL`, which production has.
5. **Fixes:** Training is not out, so no demo shows the lot board now. The dashboard's Today list and the notifications show "2 owner updates to send" instead, and the calendar shows "Shavings".

### "In the yard, on your phone" (your request of 11 December 2026)

Yard and Office, with "One record, used everywhere", were hard to follow. A phone that shows Cgate in use in the yard is in their place on Home (`_on_the_move.html`, `content.MOBILE`). The section keeps the id `features`, so "Skip the demos" still goes to it.

1. **Words:** "In the yard, on your phone", one line, and 3 short points: add charges on the move, record jobs as you do them, an app on your home screen. The "See all the features" button stays.
2. **The phone:** Cgate's own phone screens, rebuilt in HTML from screenshots of the app in the demo yard (invented names). A finger opens Fern in the list of horses, then Record, then Request charge. "Extra hay — £4.50" from the price list fills the form, and Send to the Office sends it. The app's own message shows. Then a small Office card shows the request approved, "On Olivia Reed's next invoice".
3. **True of the app today:** a groom with Request charges sends a charge to the Office; the Office approves it, and it goes on the owner's next invoice. Record has the health jobs. Cgate installs on an iPhone or Android phone and can send a notification of the work due today. We do not say that it works with no signal: it needs a signal to save.
4. **Motion:** about 15 seconds, round and round, only while it is in view, with a pause button (WCAG 2.2.2). Each tap shows a ring, as in "See it working". With less motion asked for, and without the script, the filled form shows, still. A screen reader hears a caption of the steps.

### "See it working", moved by the scroll (your request of 10 December 2026)

The section "Automate your office – use a platform that works for everyone" shows the features faster. The demos are rebuilt in HTML from your screenshots, as the hero was, and the scroll moves them.

1. **Look.** The full section is teal (forest). The tabs are on the left, one under the other: Horses, Locations, Owners, Finances, Health, Notifications. Then "Coming soon", with Training and Breeding greyed. The app in a browser window is on the right.
2. **Scroll.** When the section reaches the top of the screen, it stays in place, and only the demo moves. Each demo takes about 1.6 screens of scroll, each part that is coming 0.6 (your choice 4A was 1 screen; raised the same day: more resistance). Scroll faster and it moves faster; scroll up and it goes back. Training and Breeding are the last stops: a still picture, a "Coming soon" banner and the design partner link. After them, the page scrolls on. The section stays in place with CSS "sticky": the page does not take control of the mouse wheel.
3. **The open tab** shows one line and a thin progress bar, and one "Watch the full video" link (your choice 3A). The 4 points go.
4. **A click on a tab** goes to the start of that demo. A "Skip the demos" link is at the top.
5. **Phones (your choice 1A):** the same scroll. A short row of tabs is above the demo, and the view moves to the part in use, as in the hero.
6. **The flows:** new flows from your screenshots, so they do not repeat the hero or the invoice section. The invoice section stays.
7. **Less motion asked for:** the section does not stay in place; each tab shows the last step of its demo, still. **Without the script:** the stills, one under the other.
8. **The films** go out of this section. They stay on the feature pages.

Flows built from your screenshots (every name invented; real map and photos, with place names and a number plate taken out):
- **Horses: "Dashboard to Horses".** The dashboard (more on the calendar) → Yard → Horses → a horse's quick view → + Record → Vet visit → saved, at the top of its timeline.
- **Locations: "Locations Move Horse".** The map → the site menu → Barns (the map zooms in) → the stables, 5 of 8 in use → a horse's quick view → Move → The Big Field, More options → Move Horse. The stables then show 4 horses, not an empty page (your request).
- **Owners and Finances: "Office Often Invoices"** (your label, read as Office → Owner → Invoices), in two parts. Owners: the Office dashboard → Owners → an owner's quick view → Create invoice, with the preview → made. Finances: the invoices → the new one's quick view (Invoice, Owner, PDF) → Send invoice: an animation shows it go from Cgate to Xero; it is emailed to the owner too. The PDF is drawn again with invented details: no real address or bank details.
- **Health: "Health Actions"**, with more moving (your request): the Health page (what is due) → Farrier: six horses due → a visit is added, and the horse leaves the due list → Vet → a visit's photo opens and zooms in (your request: a photo in the scroll).
- **Notifications: "Never miss a thing"** (a new tab, your request): the notifications open over the Office page → Needs action → Remind owners: an email and a WhatsApp message go out (to develop) → Record for 3.
- **Photos (your request of 10 December 2026):** your two bay horse photos are every horse picture in the demos (the hero, Fern, Saffron mirrored, the small round photos), and your photo of the stitched leg is in Health. All have a light colour grade. Check that you may use the bay photos on the site if they come from another website.
- **WhatsApp (your correction):** the reminder comes from the Cgate app to the yard team: "Reminder: Holly, Indie and Gale need their flu and tetanus vaccination. Reply YES to mark it as done." The reply YES records it.
- **The pointer** in the demos is about twice as large (your request).
- **The heading stays in view** when the section freezes (your request): the heading and a one-line subheading are part of the frozen view, the side tabs line up with the top of the demo, and the demo fills the rest of the screen. Checked on 7 screen sizes, from a small phone to 1920 × 1080.
- **More space above the heading** (your request of 11 December 2026): about twice the space while the section is frozen, in proportion to the screen height. The demo window gets smaller to fit, so the line under it stays on the screen on all 7 test screens (1024×768 to 1920×1080, and 2 phones). Between 1024 and 1279 px wide, the heading is a little smaller, so it stays on one line.
- **A prompt to scroll** (your request): a sand pill, "Scroll to see each step", with a down arrow that moves 4 times. It is under the tabs on a wide screen, and at the foot of the section on a phone (there, the line under the demo shows when the prompt goes). It goes when the visitor scrolls into the demos, and does not come back.
- **Clicks that are easy to see** (your request): each click plays in full, once, when the scroll goes past it, however fast the visitor scrolls. A filled circle and a ring grow from the pointer tip, the pointer presses, and the part it clicks flashes. When the scroll goes back up, no click plays. The progress bar under the open tab is thicker.


**Look, 8 December 2026 (F17, your choice):** the site matches the new hero. Changes:
- No small capitals above headings.
- Feature points are plain lists, not small pills.
- Backgrounds are white or warm parchment only.
- Borders are crisp; there are no soft coloured shadows and no blurred circles.
- Every card has the same corners.

The words and layout are the same. axe-core finds 0 violations on Home, Pricing, the three feature pages, Contact and Privacy, on a computer and a phone.

**Share pictures, 8 December 2026 (S6):** each page has its own now: Home, Pricing, Contact, and each feature page with a still from its lead video (`tools/og_image/`). The uptime step in `GO_LIVE_CHECKLIST.md` (8.5) now also looks for the hero's words. The listing text for M6 is ready to paste: [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md).

**Search pages, 8 December 2026 (3.4, your choice):** two pages, each made for one search: [`/xero-for-livery-yards/`](https://c-gate.app/xero-for-livery-yards/) and [`/livery-yard-invoicing/`](https://c-gate.app/livery-yard-invoicing/). Each has:
- its own title, description and share picture
- three steps, its videos and what it includes
- the questions a yard asks

Every claim comes from the app's code. They are in the sitemap, and the Office page links to them. **How the site places Cgate next to Xero (your point):** Cgate is not accounting software. It does the yard's side: horses, owners and what each owes (the records a yard keeps on its owners), charges, invoices and reminders. Xero stays the accounts, and Cgate keeps it up to date. The Xero page says this first, with a "Who does what" section; the invoicing page and the listing text say it too. Social profiles (S7): none yet. Add more search pages when Search Console shows what people search.

**Next:** see "What is left" at the top.

**The site is live.** A check of `https://c-gate.app` on 7 December 2026 found the marketing pages on (Railway), with no `robots.txt` and no sitemap. So Google can index the current offer (F1) and the backups claim (F3) now. Do M1 and F3 first.

**The request (7 December 2026):** review the public marketing site. Add work for Google indexing, cookies and making the site easy to find. Make the demo videos for the site from screen recordings of the real app in use. Render them, remove all real data from them, and make them look professional. The real actions are the base.

---

## 0. Summary

| Area | State today | Plan |
|---|---|---|
| Code and design | Good. The 30 tests pass. No script errors. Works on a phone. | Small fixes (M4). |
| Offer and claims | The add-on offer makes a bill lower. Some claims need a check. The example data does not agree with itself. | Fix first (M1). |
| Google indexing | Not ready. No `robots.txt`, no sitemap, no share image. The canonical address follows the request host. Only Home can rank. | M3, M6. |
| Cookies and privacy | Visitors get no tracking. The contact form is not in the privacy policy. Enquiries are kept for ever. | M2. |
| Measurement | None on the public pages. | M2. |
| Demo videos | Not started. | M5: do your recorded actions again in an invented demo yard. |

`MARKETING_SITE_ENABLED` is already on in production (checked live on 7 December 2026).

---

## 1. How the site works

| What | Where |
|---|---|
| On/off switch | `MARKETING_SITE_ENABLED` (off by default). When it is off, `/` goes to sign-in and the other pages are "not found". |
| `/` | `marketing/views.py` `root()`: Home for a visitor, the dashboard for a signed-in user. The response varies by cookie. |
| Pages | Home (`/`), Pricing (`/pricing/`), Contact (`/contact/`). `/features/` and `/about/` redirect (301) to `/#features` and `/#about`. Privacy (`/privacy/`) uses the app layout. |
| Prices, plans, add-ons, FAQ, all demo data | `marketing/content.py`. The one place for numbers. |
| Headings and most other words | The templates: `templates/marketing/home.html`, `pricing.html`, `contact.html`, `_cta.html`, `_page_intro.html`. |
| Price sum | In two places that must agree: `content.py` `quote()` and `static/js/marketing.js`. |
| Contact form | Saves the message first, then emails `MARKETING_CONTACT_EMAIL`. Hidden bot field. 5 sends an hour from one IP address (`MARKETING_CONTACT_LIMIT_PER_HOUR`). The team reads messages in the admin. |
| Styles | `static/css/marketing.input.css`, built to `marketing.css` by `npm run build:css`. Uses the app's Tailwind colours. |
| Script | `static/js/marketing.js`: header, scroll reveal, calculator, hero horse cards, the "See it working" demo. No app scripts load on these pages. |
| Tests | `marketing/tests.py` (30 tests). |

---

## 2. Review findings

Checked on a local copy on 7 December 2026: every file read, the tests run, each page loaded on a computer and a phone size, an axe accessibility scan, and each claim checked against the app code.

| ID | Finding | Where | Priority | Phase |
|---|---|---|---|---|
| F1 | **The offer makes a bill lower when a yard adds more.** 22 horses on Pro: £115.50 a month (25% off). Add Breeding: £82.50 a month (50% off). A yard saves £198 in 6 months by ticking a module it does not need. | `marketing/content.py:113`, `static/js/marketing.js:102` | High | M1 |
| F2 | **The add-on status may be old.** The site sells Training as "Coming next" and Breeding as "Coming soon". The app has a Training module (`/training/`, behind `TRAINING_ENABLED`) and Breeding records (`Covering`, `PregnancyScan` in `health/models.py`). The Home demo shows Breeding records with "Foal due". | `content.py:58-68`, `templates/marketing/_showcase.html:178-198` | High | M1 |
| F3 | **"Daily backups" is a claim in every plan and in the FAQ.** `GO_LIVE_CHECKLIST.md` Phase 2 ("Turn backups on") is not ticked. Two-step sign-in and data export exist. | `content.py:53-56`, `content.py:176-178` | High | M0 |
| F4 | **No measurement on the public pages.** PostHog loads only for signed-in users. No count of visits, clicks or forms sent. | `templates/marketing/base.html` | High | M2 |
| F5 | **The privacy policy does not cover website enquiries.** The consent box links to it. No retention rule: messages are kept for ever. | `templates/core/privacy.html`, `docs/DATA_RETENTION.md`, `marketing/models.py` | High | M2 |
| F6 | On a phone the header shows "Sign in" only. "Book a demo" is hidden. | `templates/marketing/_header.html:25` | Medium | M4 |
| F7 | The hero sells Pro features (invoices, Xero). The button says "From £5 per horse", which is Core. Core has no invoicing and no Xero. | `templates/marketing/home.html:17-28` | Medium | M1 |
| F8 | The example data does not agree. Bramble: hero "Barn A, stall 1", invoice £590 Paid; demo "Top Field", invoice £180. Duke: hero £640 Paid; demo two £300 invoices, Sent. Otis: hero £640 Paid; demo £174 Draft. | `content.py:183-204` against `content.py:320-338` | Medium | M1 |
| F9 | Fixed dates in the demo ("Monday 23 November", November 2026). They will look old in a few months. | `content.py:286-300`, `content.py:320-338` | Medium | M1 |
| F10 | "Book a demo" opens a message form, not a booking. | `_header.html`, `home.html`, `_cta.html` | Medium | M1 |
| F11 | Contact form: field borders are about 1.3:1 (3:1 is the minimum). A field with an error gets no red border. No error summary. Focus does not move to the first error. The consent box is required. | `marketing/forms.py:5`, `templates/marketing/contact.html` | Medium | M4 |
| F12 | Text contrast below 4.5:1 in 7 places: faded white on teal (`text-white/55` to `/70`), the demo side bar labels, the Pricing offer box. | `_showcase.html:54`, `pricing.html:115-129` | Medium | M4 |
| F13 | Small tap targets on a phone: hero stall buttons 33 px, footer links 20 px, "Help develop Training" 20 px. The app uses 44 px. | `_hero_art.html:110`, `_footer.html`, `home.html:79` | Medium | M4 |
| F14 | No `robots.txt`, no sitemap, no share image. The canonical address uses the request host. Features and About are `#` sections of Home. | `templates/marketing/base.html:12-18` | Medium | M3, M6 |
| F15 | The hero drawing text is about 6 px on a phone. | `_hero_art.html` | Low | M4 |
| F16 | "Onboarding included" shows 5 times on Pricing. | `pricing.html` | Low | M1 |
| F17 | The look is common on template sites: small tracked capitals above headings, soft-shadow cards, blurred circles. Optional. | All templates | Low | M4 (optional) |
| F18 | `SiteOffTests` fails when `MARKETING_SITE_ENABLED=True` is in the environment. It does not set the switch off. | `marketing/tests.py:114` | Low | M4 |
| F19 | Home is 306 KB of HTML (28 KB compressed). The demo is 220 KB of it. Fine now. It grows with each demo screen. | `_showcase.html` | Low | Watch |
| F20 | Every visit to `/` runs Django. No cache for visitors. | `marketing/views.py` | Low | M3 |

---

## 3. Google indexing and visibility

### 3.1 What Google sees today

- **The site is on in production** (checked on 7 December 2026): `/` is Home for a visitor, so Google can index it now.
- `/robots.txt` and `/sitemap.xml` give "not found".
- The canonical address and `og:url` come from the request host (`base.html:12`, `base.html:17`). On `c-gate-ten.vercel.app`, a preview or a Railway address, they name that host. Google can index the same page on more than one host.
- There are 3 public pages and the privacy page. Features and About are `#` sections of Home. Google does not index the part of an address after `#`, so Home must rank for every search.
- No share image (`og:image`). A shared link shows no picture.
- The Home title, "Cgate: run your livery yard from one place", does not contain the words people type, for example "livery yard software".
- **Already good:** the server sends the full text (Google needs no script to read it), `lang="en-GB"`, one `<h1>` on each page, a meta description, HTTPS with HSTS, self-hosted fonts, and prices as plain text.

### 3.2 On the site (Claude)

| ID | Work |
|---|---|
| S1 | **One main address.** Build the canonical address and `og:url` from `SITE_URL` (the setting exists, `settings.py:1005`). On any other host, send public pages to the main address with a 301, or send `X-Robots-Tag: noindex`. This covers Vercel previews and Railway addresses. |
| S2 | **`robots.txt`.** Allow the public pages and the static files they need (CSS, script, fonts, icons). Block the app paths. Name the sitemap. |
| S3 | **`sitemap.xml`** with Django's sitemaps framework: `/`, `/pricing/`, `/contact/`, `/privacy/`, and the feature pages from M6. With `lastmod`. |
| S4 | **`noindex`** on the sign-in page, password reset and every app page (an `X-Robots-Tag` header). |
| S5 | **Titles and descriptions** with the words people type. Draft for Home: "Livery yard management software \| Cgate". Check the real words first in Google Keyword Planner, then in Search Console after 4 to 6 weeks. |
| S6 | **A share image** for each page, 1200 × 630 (`og:image`, `twitter:card` = `summary_large_image`). |
| S7 | **Structured data:** `Organization` (name, logo, address, links to your profiles). Not `FAQPage`: since August 2023 Google shows FAQ results for government and health sites only. `SoftwareApplication` with prices only when you have reviews: Google needs a rating or a review for that result. |
| S8 | **Speed:** measure with PageSpeed Insights on the live domain. Let a CDN cache the public pages for visitors with no session cookie, so `/` does not run Django each time (F20). |
| S9 | Optional: a "not found" page in the site style for the public pages. |

### 3.3 Accounts (you; Claude writes the steps)

1. Choose the main domain (decision D4).
2. **Google Search Console:** add a Domain property. Verify it with a DNS TXT record. Submit the sitemap. Use URL inspection, then "Request indexing", for Home and Pricing. Look at the Pages report each week for the first month.
3. **Bing Webmaster Tools:** import the site from Search Console. Some AI assistants use Bing's index.
4. **Uptime:** add a check on `/` next to the `/_health/` check in `GO_LIVE_CHECKLIST.md`.

### 3.4 Beyond the site

- **More pages, each for one search** (M6): Features, Livery invoicing, Xero for livery yards, Health and farrier records, Maps and fields, Training, Breeding. Each has its own title, text and one demo video (M5). This reverses the earlier move of Features into Home. The reason is search only (decision D10).
- **Listings:** the Xero App Store (Xero's partner rules apply), the free basic listings on software directories (Capterra and GetApp, G2), equestrian business directories and associations.
- **Links from your yards:** a "Sent with Cgate" link in owner emails (decision D11).
- **Social profiles:** link them in the footer and in the `Organization` data.
- **AI assistants:** allow the search crawlers (Googlebot, Bingbot, OAI-SearchBot, PerplexityBot) in `robots.txt`. Decide about the training crawlers (GPTBot, Google-Extended, CCBot) (decision D8).

### 3.5 Not worth doing now

- `FAQPage` markup (see S7).
- Lists of keywords in hidden text or meta tags.
- `llms.txt`. No main search engine says it uses it.
- Paid links.

---

## 4. Cookies, privacy and measurement

### 4.1 Cookies today

Checked on a local copy on 7 December 2026.

| Where | What is set | Kind |
|---|---|---|
| Home, Pricing, Privacy | Nothing | None |
| Contact, Sign in | `csrftoken`, 1 year | Strictly necessary |
| Signed-in users (the app) | `sessionid` (7 days idle); two-step "remember this device" (14 days); PostHog (`localStorage+cookie`, session recording when on); browser storage for display settings and drafts | Necessary, and analytics |
| After M2: Home, Pricing, Contact | No cookie from the measurement (PostHog in memory). `cgate_no_measure`, 1 year, only after "Do not measure me" | Strictly necessary (keeps a refusal) |

### 4.2 The UK rule

PECR asks for consent before you store or read anything on a visitor's device, unless it is strictly necessary. The Data (Use and Access) Act 2025 adds exceptions to PECR (Schedule A1). They started on 5 February 2026. One exception is for analytics: storage used only to make statistics about your own site, to improve it. The conditions are:

- clear information to the visitor,
- an easy way to object,
- the data is not used for other purposes, such as ads, and is not shared except to improve the site.

The ICO published its final guidance at the end of April 2026. **Read the ICO guidance and Schedule A1 before launch. A legal adviser checks the final wording.** The sources read for this section are secondary (see section 8).

### 4.3 Plan

| ID | Work | Who |
|---|---|---|
| C1 | **Built (7 December 2026).** **Measure the public pages** with PostHog (the EU host is already set). Statistics only: page views, button clicks, forms sent. No session recording, no text capture. Prefer a mode that stores nothing in the browser. If the analytics exception applies, no banner is needed. Add a "Do not measure me" link in the footer that stops it. Built as `marketing/measurement.py` and `static/js/site_measure.js`: `persistence: 'memory'`, no autocapture, no recording, no settings from PostHog's servers, through the `/ingest/` proxy, the main address only. Nothing loads with Global Privacy Control or after "Do not measure me" (cookie `cgate_no_measure`). It uses the app's `POSTHOG_API_KEY`. The `/ingest/` relay sends a visitor's IP address to PostHog for a signed-in user only (`core/views/analytics_proxy.py`), so PostHog sees the server's address for a visitor. PostHog's "Discard client IP data" is also on (checked 7 December 2026), in case the relay is ever off (`POSTHOG_PROXY=False`). | Claude; you make the PostHog project |
| C2 | **No third-party embeds.** Host the demo videos yourself (M5), not on YouTube or Vimeo, so they set no cookies. Fonts are already self-hosted. | Claude |
| C3 | **Built (7 December 2026).** **A cookie list** in the privacy policy: each cookie and storage item, its purpose and how long it stays. A "Cookies" link in the footer. Section 6 of `templates/core/privacy.html` (`/privacy/#cookies`). | Claude drafts; adviser checks |
| C4 | **Built (7 December 2026).** **A "Website enquiries" section** in the privacy policy: what the form collects, why (to answer you), who sees it, how long it is kept. Section 7 of the policy. | Claude drafts; adviser checks |
| C5 | **Built (7 December 2026).** **A retention rule for enquiries** (decision D6). A scheduled task deletes them after that time. Add the rule to `DATA_RETENTION.md`. 2 years for now (`MARKETING_ENQUIRY_RETENTION_DAYS`, 730), until the adviser answers D6. `marketing.tasks.delete_old_enquiries`, weekly. | Claude |
| C6 | **The consent box.** Consent is not usually the lawful basis for answering a question that the visitor sent. If the adviser agrees, replace the box with one line of text and a link. This also makes the form shorter. | Adviser decides; Claude changes |
| C7 | **The app's PostHog for staff** (outside the public site). Check if session recording fits the analytics exception. If it does not, ask staff for consent in the app. **Checked (7 December 2026), not changed:** recording is on by default (`POSTHOG_SESSION_RECORDING=True`) and runs when the PostHog project also allows it, for every signed-in user on the app pages (`templates/base.html`; not the farrier or C-vet pages). It masks all text and all inputs. The app also uses autocapture, heatmaps, `identify` with a user id and role, and `localStorage+cookie` (a 1-year cookie). A replay of one person's actions is more than statistics, so it may not fit the exception. Without consent, the simple choice is `POSTHOG_SESSION_RECORDING=False`. | Adviser decides; Claude changes |

---

## 5. Demo videos from your recordings

### 5.1 Method: do the actions again, do not blur

I will not edit the real recordings. I will use them as a script. A robot does the same actions again in an invented demo yard, and the finished videos come from that.

Why:

- **No real data in any frame.** Blur misses things: names in a drop-down, a toast message, the address bar, an email field. Blur can also be undone, and it looks poor.
- **Sharp and the same every time.** One window size, one pointer, one pace.
- **Easy to change.** When the app changes, one command makes all the videos again.
- **The data agrees with the site.** The demo yard uses the horses, owners and fields from `marketing/content.py` (Bramble, Duke, Pip, Maple, Otis). This also fixes F8.

### 5.1a What is built (7 December 2026)

`horse_management/tools/demo_videos/` holds the tools, and its `README.md` says how to use them. `make.py` makes all 7 videos with one command. Each video is 1920 × 1200, 20 to 50 seconds, under 3 MB as MP4 and as WebM, with a poster and captions. The real recordings were used for the shot lists (`SHOTS.md`) only.

What differs from the recordings:

- Where a recording opened a form and closed it, the video fills it in and saves it, so the result shows.
- On the invoice's own page, Send sends at once, with no confirmation. So the Office video has no "Email" step.

### 5.2 Steps

| Step | What happens | Who |
|---|---|---|
| V1 | **Watch.** I take frames from each recording and write a shot list: each page, click, typed value and wait. | Claude |
| V2 | **Approve the shot list.** You cut steps, add steps, or change the order. | You |
| V3 | **Demo yard.** A management command (`seed_demo_yard`) builds an invented yard from `content.py`: horses, owners and shares, fields, barns, livery rates, health records, invoices. Only on a local or demo database. | Claude |
| V4 | **Record.** Playwright does each shot list in a local copy of the app. A drawn pointer with a click ring. Typing at a person's speed. A short stop on each result. | Claude |
| V5 | **Finish.** ffmpeg cuts the waits, zooms on the active part of the screen, adds a short label for each step and the same text as a captions file, and encodes the files. | Claude |
| V6 | **Check.** I look at frames from every finished video for real data. Then you approve. | Claude, then you |
| V7 | **Place them** on the site (decision D7). | Claude |

### 5.3 What I need from you

- The recordings. Any format (MP4, MOV, WebM), from a phone or a computer. One task in each recording is best.
- One line for each recording: what it shows, and if it is a phone or a computer.
- **Send them as attachments in the session chat.** Do not put them in GitHub or behind a shared link: they show real people's data.
- **Received (7 December 2026):** 7 recordings from a computer, 1920 × 1200: Horses, Locations, Arrival, Health, Training and breeding, Office, Charges and staff. `tools/demo_videos/SHOTS.md` has the shot list of each.

### 5.4 Rules for real data

- The real recordings stay in the session's temporary folder only. They are deleted when the videos are done.
- No frame, name, email, amount or address from a real recording goes into the repository, the site or an outside service.
- The finished videos use invented data only.

### 5.5 What each video is

| Item | Value |
|---|---|
| Length | 20 to 45 seconds. One task. |
| Computer | A 1440 × 900 window, drawn at 2×, encoded at 1920 × 1200. |
| Phone | A 390 × 844 window, encoded at 2×. |
| Files | MP4 (H.264) for every browser; WebM (VP9 or AV1) as a smaller choice; a poster image; captions (WebVTT). |
| Size | Less than 3 MB for each video. |
| Sound | None. |
| Hosting | Your own storage with a CDN (for example the Cloudflare R2 account in `GO_LIVE_CHECKLIST.md`). Not in `static/`: every deploy would carry them, and on Vercel the function limit is 50 MB. |

### 5.6 On the page

- `<video muted playsinline preload="none" poster="…">`. It plays when on screen, but only if the visitor has not asked for less motion. A Pause button.
- A captions track.
- The steps as text next to the video. Screen readers read it, and Google reads it. Google cannot read the actions in a video.
- Google shows a video in its results only when the video is the main content of its page. A feature page (M6) with one video can get this. A video in a Home section cannot.

### 5.7 What cannot be done again in a local copy

| Part | Plan |
|---|---|
| Xero screens | Use the Xero Demo Company, or show the result in Cgate only. Check Xero's brand rules. |
| An email in an owner's inbox | A drawn inbox frame with the real email layout and invented data. |
| Phone camera, photos of horses | Your own photos with permission, or drawn stand-ins. |
| Anything else | A real clip with solid boxes over the data (not blur), only if you approve each frame. |

---

## 6. Phases

Sizes are a rough guide: S = small, M = medium, L = large.

| Phase | What | Who | Size |
|---|---|---|---|
| **M0** | Decisions in section 7. Confirm backups are on (F3). Choose the domain. Turn on `MARKETING_SITE_ENABLED` when M1 to M3 are done. | You | S |
| **M1** | Words and offer: F1, F2, F7, F8, F9, F10, F16. | Claude | S |
| **M2** | Cookies, privacy and measurement: C1 to C6. C7 as a check. | Claude drafts; adviser checks; you make the PostHog project | M |
| **M3** | Indexing on the site: S1 to S8. Then Search Console and Bing (3.3). | Claude, then you | M |
| **M4** | Phone and accessibility: F6, F11, F12, F13, F15, F18. F17 if you want it. | Claude | S |
| **M5** | Demo videos (section 5). | You send recordings; Claude builds | L |
| **M6** | Feature pages and listings (3.4). | Claude (pages), you (listings) | M to L |

Do M1 to M4 before the site goes on. M5 and M6 can come after.

---

## 7. Decisions for you

| ID | Question | Options | Recommendation |
|---|---|---|---|
| D1 | The build-partner offer (F1) | (a) Keep it. (b) 25% off for every yard; a build partner also gets the add-on free until it is out and for 6 months after. (c) 50% off the add-on price only. | **Decided: (b)** (7 December 2026). **Replaced on 8 December 2026:** one price for each size of yard, with every feature, and no offer (`PRICING_PROPOSAL.md`). |
| D2 | Are Training and Breeding ready to sell (F2)? | Sell as live add-ons, put them in a plan, or keep "coming". | **Decided: keep "coming" for now** (7 December 2026). |
| D3 | Are backups on in production (F3)? | Yes, or remove the claim until they are. | **Done: they are on.** Checked on 7 December 2026: an encrypted database and media backup each night at 02:00, in the R2 bucket `yardway-backup`, the newest from that day. So "Daily backups" on the site is true. |
| D4 | The main domain | Site and app on one domain (today), or the app on `app.<domain>`. | **Decided: one domain, `c-gate.app`** (7 December 2026). Set `SITE_URL=https://c-gate.app`. |
| D5 | "Book a demo" (F10) | Add a calendar booking, or rename it "Ask for a demo". | **Decided: rename it "Ask for a demo"** (8 December 2026). A calendar can come later. |
| D6 | How long to keep enquiries | For example 24 months after the last contact. | Ask the adviser. |
| D7 | Where the videos go | (A) Replace the HTML demo on Home. (B) Keep the HTML demo; one video on each feature page. (C) Help videos in the app. | **Decided: (B)** (7 December 2026). |
| D8 | AI training crawlers | Allow, or block in `robots.txt`. | **Decided: allow them** (8 December 2026), as today. The search crawlers are allowed in any case. |
| D9 | Trial sign-up | Contact form only (today), or sign-up without a person. | **For now: keep the form** (as today) until onboarding is quick enough to do without you. |
| D10 | Separate feature pages again | Yes or no. | **Decided: yes, one page for each of the app's areas** (7 December 2026; see D12). |
| D11 | "Sent with Cgate" link in owner emails | Yes or no. | **Decided: not now** (8 December 2026). Ask a few yards first. |
| D12 | How the site groups the features | By plan (as it was), or by the app's areas: Yard, Manage, Office. | **Decided: by area** (7 December 2026). Home and the feature pages group by area, with a Core or Pro tag on each group. Pricing stays by plan, with an area tag on each group. The demo's side bar has the app's groups. |
| D13 | Which plan has Staff and charge requests | Core, Pro, or not on the site. | **Decided: Staff in Core; charge approvals in Pro**, with invoicing (7 December 2026). |
| D14 | Where the video files are | (a) A storage bucket with a CDN, for example Cloudflare R2 (no charge to send files out). (b) The app's own static files (about 20 MB more in git each time the videos change). (c) A video host such as Vimeo or YouTube (its player, its cookies). | **Decided: (a) Cloudflare R2** (7 December 2026). The bucket is `cgate-videos` (Western Europe). The DNS of c-gate.app is not on Cloudflare, so the bucket has no custom domain: its public address is `https://pub-241ff4861fd04d038bf6fa96c30d5fbf.r2.dev`, and each set of videos is in its own folder (`v1`, `v2`, then `v3`). Cloudflare limits the speed of an `r2.dev` address. If the site gets much traffic, move the DNS to Cloudflare and give the bucket `videos.c-gate.app`. |

---

## 8. How this was checked

- Every file of the `marketing` app read. `manage.py test marketing`: 30 tests pass.
- Each page loaded in Chromium at 1440 × 900 and at iPhone 13 size. The calculator, the contact form, the phone menu, the hero cards and each demo tab used by hand.
- An axe accessibility scan of each page.
- The cookies of each public page read from the response headers.
- Each feature claim checked against the app code: two-step sign-in (`core/mfa.py`), horse and owner export (`core/views/exports.py`), Training (`training/`), Breeding records (`health/models.py`).
- The UK cookie rule (section 4.2), secondary sources only. Read the primary texts before launch:
  - [Cookiebot: UK Data Use and Access Act 2025](https://www.cookiebot.com/en/uk-data-use-and-access-act-duaa/)
  - [Bratby Law: DUAA 2025 commencement changes](https://bratby.law/data-use-and-access-act-2025-commencement/)
  - [Measured Collective: ICO updates cookie consent rules](https://measuredcollective.com/ico-updates-cookie-consent-rules-under-the-data-use-and-access-act-what-organisations-need-to-do-now/)
  - [Policy Pros: cookie consent changes under the DUAA 2025](https://www.policypros.co.uk/cookie-consent-changes-duaa-guide/)
