# Door tag QR code: one scan, the right page

Date: 17 December 2026. Status: built (section 11).

## 1. What the owner asked for

Each door tag has a QR code. A scan opens one of 2 pages:

| Who scans | What opens |
|---|---|
| A person with an account in the horse's yard | The horse page in the app, with a quick way to log a charge. |
| A guest (no account, or not of this yard) | A page with the details of the horse that are safe to show. |

The tag and the guest page carry the EquiTab logo and colours. Each tag on
a door is a small advert for EquiTab.

## 2. What is there now

- Door tags are in the racing module (`docs/DOOR_TAGS_PLAN.md`). The QR
  code is a yard setting, off by default (`DoorTagSettings.show_qr`). It
  goes only on tags 100 mm high or more.
- The code holds the address of the staff horse page: `/horses/<id>/`.

Problems with that address:

1. A guest gets the sign-in page. There is no page for a guest.
2. The address shows the horse's id. Ids are in order, so a person can
   guess the address of each horse.
3. A person of 2 yards gets "not found" if the app is on their other yard.
   Nothing changes the yard for them.
4. A signed-in farrier or vet login is sent back to its own portal.
5. The address is long, so the code has more squares. Each square is
   smaller on the tag and harder to scan.

## 3. The new address: `/t/<key>/`

- Each horse gets a random key of 16 characters (12 random bytes), made
  the first time a tag with a QR code is printed. Model `HorseTagLink`
  (`core`): yard, horse (one to one), key (unique), created.
- The key is in `core`, not in `racing`, so roadmap item 1.4 (QR cards
  for all yards) can use the same address later.
- The address is short: `https://<host>/t/AbCd…/`. The code has fewer
  squares, so it scans from further away.
- **New code** on the door tag page makes a new key for one horse (a lost
  tag). **New codes for all horses** on the door tag settings page makes
  new keys for the whole yard. An old key then opens "This code no longer
  works".
- Tags printed before this change keep their `/horses/<id>/` address.
  They still work for staff. The January reminder already asks the yard
  to print again; the help text says that new prints have the guest page.

## 4. What a scan does

The view `scan(request, key)` decides, in this order:

1. Find the key in all yards (as the farrier QR code does:
   `all_organisations()`, `_base_manager`, `hmac.compare_digest`). No key,
   or a closed or paused yard: "This code no longer works" (404). Wrong
   keys are rate limited for each address (as `farrier-qr-token`).
2. **Signed in, and a member of the horse's yard, with view access to
   Horses:** if the app is on another yard, change to the horse's yard
   (`choose_yard`, the same check as `switch_yard`). Then go to the horse
   page with `?scan=1`.
3. **Signed in, but not of this yard, or a farrier or vet login:** the
   guest page. The farrier and vet portals let `/t/` through.
4. **Not signed in:** the guest page, with **Staff sign in** at the foot.
   After the sign-in, the app comes back to `/t/<key>/`, which then goes to
   the horse page (step 2).
5. A horse that left the yard: staff get the horse page. A guest gets
   "This horse is no longer at <yard>", with no details.

The iPhone app already opens every address of the site, so a person with
the app opens the scan in the app.

## 5. The horse page after a scan (staff)

`?scan=1` puts a **Quick log** card at the top of the page, on a phone and
on a computer:

- Up to 6 buttons, one for each of the yard's most used service items
  (the most charges in the last 90 days; the order of the price list if
  there are none). Only "Other" and "Transport" items: a vaccination, a
  farrier visit, worming, an egg count and a vet visit have their own
  record forms, which also keep the health history. A tap opens the charge pop-up with the horse, the
  owner, today and the item filled in: one more tap on **Save**.
- **Other charge**: the charge pop-up with only the horse filled in.
- A role that can only request charges gets the same buttons, and they
  open the charge request pop-up.
- **Add note**: goes to the Diary card's note box on the same page.
- The card shows only to roles that can add a charge, a charge request or
  a note.

The charge pop-up learns to fill in a service item from `?service=<id>`.
The charge pop-up and the charge request pop-up both learn this.

This also closes a gap: on a phone, a role with charges but not health
sees no charge button on the horse page now.

## 6. The guest page

### 6.1 What it shows

Only what is already on the door, and the yard's contact:

| Part | From |
|---|---|
| The horse's name, the box | The tag lines (the typed text if the yard typed it) |
| The racing colours: the drawing and the words | The tag |
| Breeding, year born, sex, colour | The tag, and the horse record |
| The notes for the door | `DoorTag.notes`: the yard already writes them for the public door |
| The horse's photo | Only if the yard turns it on (see 6.2) |
| The yard's name and **Call the yard** | `BusinessSettings` (name, phone) |

It never shows: the owners (see section 9), the horse's own notes,
health records, passport, microchip, UELN, costs, the address of the
yard, or the names of staff.

### 6.2 The yard's settings

On the **Door tags** settings page, under the QR code:

- **Guest page**: on or off. Off: a guest sees only the yard's name,
  **Call the yard** and **Staff sign in**.
- **Photo on the guest page**: off by default.

The photo goes through the key (`/t/<key>/photo/`), as the owner page
does, because `/media/horses/` is only for staff.

### 6.3 Privacy and safety

- `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer` and
  `Cache-Control: private, no-store`, as the owner page.
- No form and no write on the guest page.
- Rate limits for each address: wrong keys (20 in 15 minutes, as the
  farrier QR code) and guest pages (120 in 15 minutes).

## 7. The EquiTab design

The brand rules are in `docs/EQUITAB_BRAND.md`.

### 7.1 On the tag

- The QR code squares are Racing Green (`#0D3B2E`), not black. White on
  Racing Green is 12.5:1, so a phone reads it as well as black.
- The EquiTab horse mark is in the middle of the code, on a small Cream
  square. The code uses the highest error correction (H, 30%), so the
  mark covers less than 10% and the code still scans.
- Under the code: the horse mark and "Scan me" in small text.
- The PDF draws the mark as a vector path from `equitab-mark.svg`, so it
  stays sharp in print. The screen preview uses the same SVG.

### 7.2 On the guest page

A phone-first page in EquiTab colours:

- **Header:** a Racing Green band with the horse's name in large Cream
  capitals, the box number in a Lime chip, and a strip of the owner's
  racing colours under it (as the tag).
- **Body:** Cream cards with the colours drawing, the facts, and the door
  notes.
- **Call the yard:** a large Deep Teal button with the yard's phone.
- **Foot:** the EquiTab horizontal logo with "This yard runs on EquiTab"
  and a link to the EquiTab site ("Run your yard with EquiTab"), with
  `utm_source=door-tag`. Then **Staff sign in**.
- Fonts and colours from the marketing style sheet, not the app's
  `styles.css`, which is at its size limit.

## 8. Steps

1. `HorseTagLink`, the key, **New code**, **New codes for all horses**,
   and a migration.
2. The tag: the new address, Racing Green squares, the mark in the
   middle, "Scan me". The PDF and the preview.
3. The `scan` view, the yard change, the portals, the rate limits.
4. The guest page, its photo, its settings and their migration.
5. The **Quick log** card and `?service=` in the 2 charge pop-ups.
6. Tests, the help article, `DOOR_TAGS_PLAN.md`.

About 4 to 5 days.

## 9. Decisions for the owner

The owner chose these on 17 December 2026:

1. **The guest page** shows the tag's facts and the yard's phone. No
   owner names. The photo only if the yard turns it on.
2. **The brand on the tag:** Racing Green squares, the EquiTab mark in the
   middle, and "Scan me" under the code. A yard cannot turn it off.
3. **The quick charge:** a pre-filled form, 2 taps (a service button,
   then **Save**). No charge is saved by one tap.

## 10. Later

- QR cards for barns and fields (roadmap 1.4) with the same address.
- A scan button in the iPhone app.
- A count of scans for each tag.

## 11. What was built

| Part | Where |
|---|---|
| `HorseTagLink`: one secret key (16 characters) for each horse, made at the first print with a QR code. Yard data. | `core/models.py`, `core/migrations/0100_horse_tag_link.py`, `organisations/registry.py` |
| The keys: make, read many in 2 queries, new key, new keys for the yard, find a key in any yard (a closed or paused yard's codes stop) | `core/tag_links.py` |
| The tag holds `/t/<key>/`. The preview makes no key (a stand-in of the same length). **New QR code** on the door tag editor, **New codes for all horses** on the settings page. | `racing/views.py`, `racing/urls.py`, `templates/racing/door_tag_form.html`, `templates/racing/door_tag_settings.html` |
| The EquiTab code: error correction H, Racing Green squares, the mark on a Cream square in the middle (7% of the code), "Scan me" with the mark under it. The PDF draws the mark as a vector path. | `racing/qr_brand.py`, `racing/door_tag_pdf.py`, `racing/templatetags/racing_tags.py`, `templates/racing/_door_tag_preview.html` |
| The scan: staff with horses view go to the horse's page (`?scan=1`), and the app changes yard if needed. Everyone else gets the page for visitors. Private headers. Rate limits: `TAG_SCAN_WRONG_LIMIT_PER_IP` (20) and `TAG_SCAN_GUEST_LIMIT_PER_IP` (120), each in 15 minutes. | `core/views/tag_scan.py`, `core/urls.py`, `horse_management/settings.py` |
| Farrier and vet logins may open `/t/`. | `core/middleware.py`, `cvet/middleware.py` |
| The page for visitors, in EquiTab's colours, on the marketing stylesheet. The photo through the key. | `templates/tag_scan/`, `static/css/marketing.input.css` (and `input.css` leaves the folder out) |
| The settings **Page for visitors** (on) and **Horse's photo for visitors** (off) | `racing/models.py`, `racing/forms.py`, `racing/migrations/0004_door_tag_guest_page.py`, `templates/racing/_settings_card.html` |
| The Quick log card, and `?service=` in the charge and charge request pop-ups | `billing/quick_log.py`, `billing/views.py`, `core/views/horses.py`, `templates/horses/partials/quick_log_card.html` |
| Help: "Put a QR code on the door tags" | `templates/help/articles/horses.html` |
| Tests, with a check that a phone app reads the printed code at 150 dpi (when `zxing-cpp` and `pymupdf` are installed) | `core/tests/test_door_tag_qr.py` |
