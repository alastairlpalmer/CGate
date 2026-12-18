# Import from Yardman: plan

Status: built, 17 December 2026. It adds the Yardman preset of the import
tool (`MULTI_TENANCY_PLAN.md`, section 7.5).

## 1. Goal

A yard that leaves Yardman uploads its Yardman report files in Cgate and
gets its owners, horses, locations, rates and current stays in one step. No
developer and no command line are necessary.

## 2. The Yardman files

Yardman exports reports as CSV files. We have five samples (15 December
2026, Colgate Farm, 215 current horses):

| File | Columns | What it gives |
|---|---|---|
| Horses by name (simple) | `HorseName`, `CurrentOwnership`, `CurrentKeepStatus` | Name, age, colour, sex, breeding. The owner and the date from which they own the horse. The keep (rate) and its start date. |
| Horses by location | `SinceDate`, `Location`, `Box`, `Horse`, `Owners`, `Description`, `Breeding` | The field of each horse, and the date it went there. |
| Owner holdings by owner | `OwnerName`, `HorseName`, `SexColour`, `Owned`, `TrainingFee` | Each owner's horses and the share (per cent). |
| Keep history | `Horse`, `KeepDates`, `Keep`, `Comments` | Past keeps of each horse, with dates and notes. |
| Keep history by invoice period | `Yard`, ..., `Horse`, `InvoiceHorse`, `ArrivalDate`, `DepartureDate`, `KeepStatus`, `From`, `To`, `KeepRate`, `NoDays`, `NetAmount`, `Owner` | The same history for an invoice period, with horses that have gone. |

Things to know about the files:

- Some files are Windows-1252, not UTF-8 (the £ sign). The tool reads
  UTF-8, then Windows-1252, then Latin-1.
- Owner names come in two forms: "Mr Andrew Hine" and "Hine, Mr Andrew".
  Some have extra text: "Mr Mikey Howe 3.50", "Mr Antonino Menard 4.72 incl
  vat", double spaces. The tool makes one owner from each form.
- The horse cell is "Name, 13yo grey gelding, By X out of Y". A name can
  have a comma ("Heidi and Jubilee, now just heidi"). Age 126 means "not
  known".
- The keep is "Grass Livery incl hay @£5.5 per day since 23/09/2026". The
  rate is in the text in many forms (`@£9day`, `£3.5 pd`, `@ £26.25/day`).
- `*Away (temp)` is a keep with no charge. 140 of 215 horses have it.
  `*Gone` means the horse left.
- Locations are "Somerford - The Banks" (site, then field) or "Colgate
  The Big Field" (no mark between site and field), and "(unspecified)".
- Two different horses have the same name ("Bella"), with other owners.
- The files have no email, phone or address of owners, and no passport
  or microchip numbers.

## 3. What the tool makes

| Cgate record | From | Rules |
|---|---|---|
| Owner | All files | One owner for each name, after the name is tidied. An owner with the same name in the yard is used, not made again. A horse with no owner gets the owner "Owner not known". |
| Horse | Horses by name, then the other files | Name, age, colour, sex, breeding, sire and dam (from "By X out of Y"), "no passport". A horse that is in the yard (same name, and the same owner when two horses have the name) is left out. |
| Ownership share | Owner holdings (else the current owner at 100%) | The largest share is the primary contact. |
| Location (site and field) | Horses by location | "Site - Field" splits at the dash. With no dash, the first words that two or more locations share are the site. The person can correct each site and field name on the check page. A location in the yard is used. |
| Rate type | The keeps | Name and daily rate from the text, rounded to pennies (4.725 becomes 4.73). `*Away (temp)` becomes a rate "Away (temp)" at £0.00. A rate used only in the past is made inactive. The person can correct each name and rate. |
| Current stay (placement) | Horses by name and horses by location | The horse's field, its owner and its rate. It starts on the latest of: the keep date, the field date, the owner date. |
| Diary note | Keep history files | One note on each horse with its Yardman keep history (dates, keep, comments). |

Not made: past stays, horses that have gone, invoices and balances. See
section 5.

## 4. The steps for the person

1. Owners, **Import from Yardman** (Administrators only).
2. Upload one or more of the five files at the same time. The tool knows
   each file from its first row.
3. **Check.** A summary (for example "37 owners, 215 horses, 21 fields,
   9 rates, 215 stays"), each horse with its owner, field, rate and start
   date, and each problem. The sites, fields and rates can be corrected
   here. Nothing is saved.
4. **Import.** All of it in one transaction, as one batch. One audit
   event.
5. **Undo.** In the first 14 days, the whole batch is deleted if no invoice
   was made for its horses or owners. A record that was in the yard
   before the import is never deleted.

## 5. Choices made (tell us to change them)

1. **Past keeps become a note, not stays.** Past stays in Cgate can be
   invoiced again by mistake, and the files do not say which field a horse
   was in before. The note keeps all the history on the horse page.
2. **`*Away (temp)` horses get a stay at their location, at the rate
   "Away (temp)", £0.00.** They stay on the boards and in counts, but
   cost nothing. This is what the first import of Colgate Farm did, and
   the owner chose it (17 December 2026). The check page has the other
   choice too: add them as horses that have left the yard (no stay).
3. **Horses that have gone are left out.** The check page gives their
   number.
4. **"horse" (h) as sex becomes "Stallion"**: in UK records "horse" is an
   entire male. "bay/brown" becomes "Bay".
5. `InvoiceHorse = No` and `TrainingFee` are not used. Cgate has no flag
   for "do not invoice"; the check page lists these horses.
6. **Invoices:** a stay is billed from its start date. Do not make Cgate
   invoices for a month that Yardman has invoiced.

## 6. Safety

- Administrators only. Every record is made for the current yard.
- The files are personal data. They are not kept. The checked data waits
  in a batch row until Import or Cancel; at Import only the ids of the
  records stay, for Undo.
- Size limits: 2 MB a file, 2,000 rows a file.
- No notification or email goes out for the new horses.

## 7. Code

- `core/yardman_import.py`: reads and checks the files (no database
  writes), then saves and undoes a batch.
- `core/views/yardman_import.py`, `templates/owners/yardman_import.html`.
- `core.YardmanImport`: the batch (migration).
- Tests: `core/tests/test_yardman_import.py`, with small made-up files in
  each Yardman format.

## 8. Where it shows, and when it goes (added 17 December 2026)

`core/switching.py`. For Administrators only.

| Stage | When | Where |
|---|---|---|
| Start | No import yet, and the yard is new: in its trial, or no horses yet. | Dashboard card "Moving from Yardman?" (Import from Yardman, We do not use Yardman). Horses, Add menu, "Import from Yardman". Owners, button "Import from Yardman". |
| Finish | An import in the last 60 days. | Dashboard card "Finish the move from Yardman": check the horses Yardman left unclear, add owner emails (Import owners fills them in), send the first invoices, Finish. The same Horses and Owners entries. |
| Gone | Finish, "We do not use Yardman" or "We have moved: remove it", or 60 days after the import. An established yard that never imported never sees it. | Settings, Data, "Import from Yardman": Open, and Show again. |

## 9. Improvements (added 18 December 2026, PR 627)

1. **Bill livery from a date.** `BusinessSettings.livery_billed_from`: invoices leave out the days before it. The import sets it to the day after Yardman's invoice report period. Undo puts the old value back.
2. **Run Yardman and Cgate side by side.** A second import compares each horse in the yard with Yardman. A new location, rate or (for a horse with one owner) owner becomes one move (`PlacementService.move_horse`), from the latest date that Yardman gives. A date after today is left out. The check page shows each change, and a checkbox turns updates off. Undo uses `PlacementService.undo_move_group`. Two horses with one name and one owner are told apart by their passport.
3. **Rates with one name and two prices.** In the real files, "Grass Livery incl hay" has three prices (£4.73, £5.50, £7.00), each paid by horses now. One rate with a price history would change what horses pay, so they stay separate rates. The check page names them, and "Merge into" gives one rate's horses another price.
4. **Horses that have gone.** Horses in the keep history that are not in the yard can be added as past horses: no stay, their owner (from the invoice report) and their keep history as a note. Off unless the person asks for it.
5. **Smaller items.** Excel (.xlsx) reports read as CSV (standard library only, no new package). Each correction saves when it changes (htmx). An import of 400 or more horses runs as the task `core.tasks.run_yardman_import`; the page polls and shows when it is done, or why it stopped (nothing is saved then: the import is one transaction).
6. **Health records.** Waits for sample Yardman reports.
