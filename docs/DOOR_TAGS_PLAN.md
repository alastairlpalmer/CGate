# Door tags plan

**Goal:** The office prints a name tag for each stable door in less than 1 minute. The app fills the tag from the horse record. The owner's racing colours are the main part of the tag.
**For:** Racing yards first. Other yards can use it without the colours.
**Status:** 14 December 2026. Steps 1 (racing colours), 2 (one door tag) and 3 (many tags) are built. Racing has a switch for each yard, which only platform staff change (section 15), and the server switch `RACING_ENABLED` (on by default).
**Build estimate:** 6 to 8 working days, in 3 steps (section 9).

---

## 1. What the user asked for

| Need | How this plan does it |
|---|---|
| A set of colours for the owner or the ownership group. The colours are the core of the label. | Racing colours (silks) on the owner record. The tag shows a drawing of the silks, a header in the main colour and a strip in the other colours (section 3). |
| Name, breeding, owners, age (year born) | The app fills each line from the horse record (section 4). |
| A notes section | A notes box on each tag. It has its own text, not the horse's private notes (section 4). |
| Choose the size. Usually small envelope size. | C7, A6, C6, DL and A5. C6 is the default. Print one tag on each page, or many tags on A4 with cut lines (section 5). |
| Edit ability | Each line can be changed on the tag only. The horse record does not change. One click puts the record's text back (section 6). |

## 2. What the tag looks like

A prototype made these pictures before step 2. The horses and owners are invented.

**One C6 tag (162 x 114 mm):**

![A C6 door tag](door-tags/tag-c6.png)

**Four C7 tags on one A4 sheet, with cut lines:**

![Four C7 door tags on A4](door-tags/sheet-c7-on-a4.png)

The parts of the tag, from the top:

1. **Header.** The horse's name in large capitals, on the main colour of the silks. The box number is on the right. The text is black or white, by the darkness of the colour.
2. **Colour strip.** Each other colour of the silks, side by side.
3. **Silks.** A drawing of the jacket, sleeves and cap. Under it, the colours in words, for example "Royal blue, white chevron, red sleeves, white cap".
4. **Facts.** Breeding, born, owners.
5. **Notes.** The notes for the door. With no notes, the box has ruled lines, so staff can write on it.
6. **QR code** (optional). Staff get the horse's page in the app; a visitor gets a page with the tag's facts (docs/DOOR_TAG_QR_PLAN.md). Only on tags 100 mm high or more.

The text gets smaller to fit a long name or a long list of owners. Text that is still too long ends with "…".

## 3. Racing colours

### 3.1 How the colours are kept

A racing colours record has 3 parts. Each part has a colour, a design and a second colour for the design:

| Part | Designs in the prototype |
|---|---|
| Body | Plain, hoop, hoops, stripe, striped, braces, chevron, chevrons, inverted triangle, sash, cross-belts, quartered, halved, diamond, triple diamond, diamonds, spots, large spots, disc, star, stars, check, epaulets, diabolo |
| Sleeves | Plain, hooped, striped, armlet, armlets, chevrons, diamonds, spots, stars, check, halved |
| Cap | Plain, hooped, striped, quartered, star, spots, diamond, check, peak |

The colours come from a fixed list of 18 names: beige, black, brown, dark blue, dark green, emerald green, grey, light blue, light green, maroon, mauve, orange, pink, purple, red, royal blue, white, yellow. Each name has one print colour.

![Every design in the prototype](door-tags/silks-designs.png)

The app writes the colours in words from these fields. The yard can type the registered words instead. Then the tag prints the typed words, and the drawing stays as it is.

**Check before the build:** compare the design list and the colour list with the BHA rules for racing colours. Add or remove designs to agree with them.

### 3.2 Who has the colours

- **An owner has one set of colours.** In racing, an owner registers colours. A partnership, syndicate or company is an owner record in the app today, so it can have colours too.
- **A horse runs in one set of colours.** For a horse with more than one owner, the tag uses the colours of the primary owner (the owner of the primary share). The door tag editor can select the colours of a different owner of the horse.
- **Ownership groups (roadmap R.6) come later.** When they exist, a group gets colours in the same way. The colours record has a link to an owner now and gets a link to a group then. Nothing else changes.

### 3.3 One drawing, two outputs

The drawing is a list of shapes in a 100 x 100 box. Two renderers read the same list:

- **SVG** for the screen: the owner page, the colours editor and the door tag editor.
- **ReportLab** for the PDF. The invoice PDF uses ReportLab and DejaVu Sans already (`invoicing/pdf.py`), so there is no new library.

So the screen and the paper always agree.

## 4. Where each line comes from

| Line | From the record | Example |
|---|---|---|
| Name | `Horse.name` | MIDNIGHT BRAMBLE |
| Box | The open `StableStay`: the stable's label | Box 12 |
| Breeding | The pedigree record (`pedigree.PedigreeHorse`): sire and dam with their suffixes. Else `Horse.sire_name` and `Horse.dam_name`. Else `Horse.breeding`. | Copper Ridge (IRE) – Hedgerow Lady (GB) |
| Dam's sire | The dam's sire in the pedigree record, if there is one | Dam by Northern Veil (USA) |
| Born | The year of `Horse.date_of_birth`, the colour, the sex, and the age by the 1 January rule (`core/identity.py`, `age_on`) | 2022 · bay filly · 4yo |
| Owners | The current ownership shares, primary owner first. More than 4 owners: "A, B, C and 2 others". | Mr J. Harper & Mrs A. Harper |
| Colours | The colours the horse runs in (section 3.2) | (the drawing) |
| Colours in words | Made from the colours, or the registered words | Royal blue, white chevron, red sleeves, white cap |
| Notes | The door tag's own notes. Empty at the start. | Box walker. Feed last. |

**Notes are separate from the horse's notes.** `Horse.notes` can hold private facts, for example about money or an owner. A door is public. So the tag has its own notes field, and the editor shows the horse's notes beside it to copy from.

**Ages change on 1 January.** Every racing age goes up by 1 on that day. The printed tags are then wrong. The barn print (section 7) prints all the tags again in one step. From 1 to 7 January the dashboard shows **Print the door tags again**, until somebody prints the tags of many horses (step 3).

## 5. Sizes and paper

| Size | Width x height | Use |
|---|---|---|
| C7 | 114 x 81 mm | Small door holders |
| A6 | 148 x 105 mm | Postcard size |
| **C6** | **162 x 114 mm** | **Default.** Fits a C6 envelope or a C6 plastic sleeve. |
| DL | 220 x 110 mm | Long, narrow holders |
| A5 | 210 x 148 mm | Large tags, easy to read from a distance |

All tags are landscape. Each measure on the tag is a part of the tag's height, so the same layout works at each size.

Two ways to print:

- **One tag on each page.** The page is the size of the tag. Use this with card stock or envelopes in the printer's manual feed.
- **On A4, with cut lines.** The app puts as many tags as fit on each A4 sheet: 4 C7, 2 A6, 2 C6, 1 DL or 1 A5. It turns the sheet to landscape when more tags fit that way.

The yard sets its default size and way to print in Settings (Yard setup, Door tags). The person can change both before each print.

## 6. Editing a tag

The door tag editor is one page for each horse. It has the form on the left and a live preview on the right. On a phone, the preview is above the form.

1. Each line shows the text from the record.
2. Type in a line to change it on the tag only. The horse record does not change.
3. A changed line shows "Typed for the tag" and a **Use the record** link. The link deletes the typed text, and the line follows the record again.
4. A line that is not changed follows the record. If the office corrects the dam's name on the horse page, the next print shows the correct name.
5. The preview updates as you type (HTMX, about 400 ms after the last key).
6. **Save and open PDF** saves the tag and opens the PDF in a new tab, at the selected size and paper.

The colours have their own editor on the owner page: a selector for each colour and design, and a preview of the drawing. In the door tag editor, a menu selects whose colours the horse runs in.

The colours editor opens in the side pop-out (December 2026). The menu of the round picture on the owner page opens it (**Create racing colours** or **Edit the racing colours**), and the owner page stays under it.

- The preview is at the top of the sheet: the drawing beside the words. It stays there while the fields move under it.
- **Save colours** closes the sheet. The card on the owner page then shows the new colours.
- **Remove** is at the left of the footer when the owner has colours. It asks before it removes them.
- The icon at the top right opens the full page of the editor (`racing/colours_form.html`). The sheet and the page use the same fields (`racing/_colours_fields.html`).

## 7. Where to find it

| Place | Action |
|---|---|
| Horse page | **Door tag** in the actions menu. Opens the editor. |
| Owner page | **Racing colours** card. Shows the drawing and the words. **Edit colours** opens the colours editor. |
| A barn on the Locations page | **Print door tags**. One PDF for each horse in the barn, in box order. |
| Horse list (and the other lists with the bulk bar) | **Print door tags** in the bulk bar. One PDF for the selected horses. |
| Dashboard, 1 to 7 January | **Print the door tags again**. One PDF for all the horses on the yard. |
| Settings, Yard setup | **Door tags**: the yard's default size and paper, and the QR code. |

Access uses the **Horses** feature in the role matrix. View access can print. Full access can open the editor and change tags. The colours use the **Owners** feature. The yard's defaults use the **Settings** feature (full access).

## 8. How to build it

### 8.1 Where the code goes

A new app, `racing`. The modules plan (`docs/MODULES_PLAN.md`, section 6a) puts racing features in a racing module. Door tags are the first part of it. Racing shows in a yard when two switches are on: the server switch `RACING_ENABLED` (on by default) and the yard's own switch, which only platform staff change (section 15). The yard's switch is the first part of the module switches in the modules plan (step 0.4).

### 8.2 Data

| Model | Fields | Multi-tenancy group |
|---|---|---|
| `RacingColours` | `organisation`, `owner` (one-to-one; it becomes optional when ownership groups get colours), body colour, body design, body design colour, sleeves colour, sleeve design, sleeve design colour, cap colour, cap design, cap design colour, `registered_words` (can be empty), dates | `yard_data` |
| `DoorTag` | `organisation`, `horse` (one-to-one), `typed` (the lines typed for the tag; a line not in it follows the record), `show_colours`, `colours` (can be empty: the primary owner's), `notes`, `size`, `sheet`, `updated_by`, dates | `yard_data` |
| `DoorTagSettings` | `organisation`, default size, default way to print, show QR code, the date of the last print of many tags | `yard_settings` (one row for each yard) |

Each model gets the `organisation` key, the yard filter (`OrgScopedManager`) and a row-level security policy. Each model goes in `organisations/registry.py`, or in `organisation_groups` on the app's config. The two-yard leak test gets a case for each model.

A `DoorTag` row is made the first time the person saves the editor. With no row, the tag is all from the record. So a barn print works for horses that nobody edited.

### 8.3 Files

| File | Contents |
|---|---|
| `racing/silks.py` | From the prototype: colours, designs, words, the drawing, the SVG and ReportLab renderers |
| `racing/door_tag_pdf.py` | From the prototype: the tag layout and the A4 sheets |
| `racing/door_tags.py` | `TagView(horse)`: reads the record and the `DoorTag`, and gives the text of each line |
| `racing/models.py`, `forms.py`, `views.py`, `urls.py` | The 3 models, the 2 editors, the PDF views |
| `templates/racing/` | The editors, the preview partial, the owner page card |

Step 2 deleted the prototype (`horse_management/tools/door_tag_prototype/`).

### 8.4 Tests

- Each line: from the record, typed for the tag, and back to the record.
- Breeding from the pedigree record, from the sire and dam names, and from the free text.
- Ages on 31 December and 1 January. A horse foaled in the southern hemisphere.
- Owners: 1 owner, 2 owners, 6 owners, no owners.
- Colours: the primary owner's, another owner's, none.
- Colours in words for each design.
- PDF: each size, each way to print. Long names fit. Non-English letters print (DejaVu Sans).
- Access: view access can print and not save. No access gets nothing.
- Two yards: a yard cannot open, print or select another yard's tags or colours.

## 9. Steps

| Step | Work | Size |
|---|---|---|
| 1 | Racing colours: the model, the colours editor with a live drawing, the card on the owner page. **Built** (section 12). | 2 to 3 days |
| 2 | One door tag: `tag_content`, the `DoorTag` model, the editor with a live preview, the PDF in each size, both ways to print. **Built** (section 13). | 2 to 3 days |
| 3 | Many tags: barn print and the bulk bar, `DoorTagSettings`, the QR code, the January reminder. **Built** (section 14). | 2 days |

Each step is one pull request with its tests.

## 10. Later

- Colours for ownership groups, when roadmap R.6 builds them.
- The colours on the owner portal and in race updates to owners.
- Import colours from a spreadsheet, as the pedigree import does.
- Portrait tags, if a yard's door holders need them.
- A photo of the horse on the tag, as an option.

## 11. Decisions to make

| # | Question | Recommendation |
|---|---|---|
| 1 | Draw the silks, or show colour blocks only? | Draw the silks. The prototype shows that the drawing is clear at C7 size. |
| 2 | Colours on the owner, with a choice for each horse? | Yes. It agrees with how racing registers colours. |
| 3 | The default size and way to print? | C6, one tag on each page. Change it if the yard prints on A4 and cuts. |
| 4 | Separate notes for the tag, or the horse's notes? | Separate. A door is public. |
| 5 | QR code on the tag? | Yes, but off by default. Roadmap item 1.4 (QR cards) can use the same code. |
| 6 | The box number in the header? | Yes, from the open stable stay. |
| 7 | Show door tags to yards that are not racing yards? | Yes, without the colours. A livery yard can also use a name tag. Decide after step 2. |

## 12. What step 1 built

| Part | Where |
|---|---|
| The `racing` app and the `RACING_ENABLED` switch (on by default since 14 December 2026; on in the tests) | `racing/apps.py`, `racing/access.py`, `horse_management/settings.py` |
| `RacingColours`: one set for each owner. A design needs its own colour, not the colour it is on. A plain part keeps no design colour. | `racing/models.py`, `racing/migrations/0001_initial.py` |
| The colours in fields, in words and as a drawing (SVG now, ReportLab for step 2) | `racing/silks.py` |
| The editor. The preview updates after each change and saves nothing. On a phone the preview is small and above the form. | `racing/views.py`, `racing/forms.py`, `templates/racing/colours_form.html`, `templates/racing/_colours_preview.html` |
| The **Racing colours** card on the owner page. **Add** or **Edit** for full access to Owners. View access sees the colours only. | `templates/racing/_owner_colours_card.html`, `templates/owners/owner_detail.html` |
| Multi-tenancy: the yard key, the yard manager, the `yard_data` group (in `organisation_groups` on the app config), so row-level security covers the table | `racing/apps.py`, `racing/models.py` |
| Tests: words, every design on screen and on paper, the model rules, the pages, access, the switch, two yards | `racing/tests.py` |

The server switch is on by default. To hide racing in every yard, set `RACING_ENABLED=False` in the environment. For one yard, see section 15.

## 13. What step 2 built

| Part | Where |
|---|---|
| `DoorTag`: one for each horse. It keeps only the lines typed for the tag (`typed`). Each other line follows the record, so a correction on the horse page shows on the next print. Also the colours choice, the notes, the size and the paper. | `racing/models.py`, `racing/migrations/0002_door_tag.py` |
| The text of each line from the record: box from the open stable stay, breeding from the pedigree record (then the sire and dam names, then the free text), born with the age on 1 January (1 August in the southern hemisphere), owners with the primary owner first | `racing/door_tags.py` |
| The PDF: 5 sizes, one tag on each page or on A4 with cut lines. Long text gets smaller, then is cut with '…'. `layout()` decides the lines and sizes; the PDF and the preview both use it, so they show the same lines. | `racing/door_tag_pdf.py` |
| The editor: each line with "Typed for the tag" and **Use the record**, the colours menu (the primary owner's, another owner's, or none), notes, size, paper, **Save**, **Save and open PDF**. When the colours change, the colours in words change too, if nobody typed them. | `racing/views.py`, `racing/forms.py`, `templates/racing/door_tag_form.html`, `templates/racing/_door_tag_line.html`, `templates/racing/_door_tag_preview.html` |
| **Door tag** in the actions menu on the horse page (full access to Horses) | `templates/horses/horse_detail.html` |
| Tests: each line, breeding fallbacks, ages, owners, colours, the layout, the PDF in each size and paper, the pages, access, the switch, two yards | `racing/tests.py` |

Not in step 2 (step 3 built both):

- View access to Horses can print the PDF, but the editor is for full access only. The horse page has no PDF link for view access.
- The yard's default size and paper (`DoorTagSettings`). Until then each tag starts at C6, one tag on each page.

## 14. What step 3 built

| Part | Where |
|---|---|
| `DoorTagSettings`: one row for each yard. The default size and paper, and the QR code (off by default). A new tag starts with the yard's size and paper. | `racing/models.py`, `racing/migrations/0003_door_tag_settings.py` |
| **Door tags** on Settings, Yard setup, and its page (full access to Settings) | `templates/racing/_settings_card.html`, `templates/racing/door_tag_settings.html`, `templates/settings.html` |
| One PDF for many horses, in box order: barn by barn in the order of the stables, then the horses that are not in a stable, by name. At most 200 tags in one print. | `racing/views.py` (`door_tags_print`, `door_tags_pdf`), `racing/door_tags.py` (`in_box_order`) |
| **Door tags** on a barn's page. **Print door tags** in the bulk bar (horse list, location page, owner page). Both open a pop-up with the size and the paper, then the PDF in a new tab. View access to Horses can print. | `templates/locations/location_detail.html`, `templates/health/partials/bulk_action_bar.html`, `templates/racing/_door_tags_print_form.html` |
| The QR code: since December 2026 a secret address for each horse, in EquiTab's colours (docs/DOOR_TAG_QR_PLAN.md). Only on tags 100 mm high or more (all sizes except C7). The preview shows it too. | `racing/qr_brand.py`, `racing/door_tag_pdf.py`, `racing/templatetags/racing_tags.py` (`qr_svg`) |
| The January reminder: **Print the door tags again** in Needs action, from 1 to 7 January, for a yard that uses door tags. It stops after a print of many tags this year. An Administrator can dismiss it for the year. It is also a **Door tags** row on the profile's Notifications tab (in the app, by email, to the phone), only while racing is on. | `racing/attention.py`, `core/dashboard/attention.py`, `core/sections.py`, `notifications/topics.py` |
| Tests: box order, the settings, the QR code, the pages, the PDF size and paper, access, the switch, the reminder, two yards | `racing/tests.py` |

## 15. The racing switch for each yard

Built on 14 December 2026. Racing shows in a yard only when both switches are on:

1. The server switch `RACING_ENABLED` in the environment. On by default. Off: no yard sees racing.
2. The yard's own switch, `Organisation.racing_enabled`. Only platform staff change it, on the yard's page in the Django admin (Organisations). The yard's own people cannot see or change it. The yard's history keeps who changed it, and when.

| Part | Where |
|---|---|
| The yard's switch. A new yard starts with racing off. Organisation 1 (the first yard on a new server) starts with it on. | `organisations/models.py` |
| The migration turns racing on for each yard that existed then, so nothing changed for them. | `organisations/migrations/0005_racing_switch.py` |
| `module_on('racing')`: both switches, for the current yard. In a request it reads the yard row that the middleware already loaded: no query, and a change shows on the next page. A background task reads a cache (60 seconds for each yard); a save of the yard clears it in that process, and another process sees the change within 60 seconds. | `organisations/modules.py`, `organisations/middleware.py`, `organisations/signals.py` |
| Every racing check uses it: the pages (404 when off), the owner card, the horse menu, the barn button, the bulk bar, the Settings card, the January reminder, and the **Door tags** notification topic. | `racing/access.py`, `notifications/topics.py` |
| The switch on the yard's page, on the new-yard form, in the list of yards (a column and a filter) and in the history | `organisations/admin.py` |
| Tests: the switch in each yard, the server switch, the cache, the migration, the admin, a yard Administrator cannot change it, every racing page with the yard's switch off | `organisations/tests/test_modules.py`, `racing/tests.py` |

To switch racing on or off for a yard: Django admin → Organisations → the yard → **Racing** → Save.
