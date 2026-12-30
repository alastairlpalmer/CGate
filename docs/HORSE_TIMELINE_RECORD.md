# The horse Timeline is the full record

Date: 12 December 2026. Status: built.

## Why

The owner sent a note from Telegram and could not find it on the horse
page. The Diary fixed that note. The owner then asked for the Timeline to
be a good record of each comment and update about a horse.

Eight kinds of record were not on the Timeline. Each one was only in its
own card, or nowhere.

## The rule

Each thing that a person writes or adds about a horse is a row of the
Timeline of the horse page.

- A card is where a person adds or changes a record.
- The Timeline is where a person reads all the records in date order.

This replaces item A3 of `HORSE_PAGE_UX_REVIEW.md` for training and
breeding. A3 left them off the Timeline because they have cards. The
owner now wants one full record, so they are on the Timeline again.

## What is on the Timeline now

| Row | Date of the row | Who sees it | Filter |
|---|---|---|---|
| Diary note, with the name and the time | The day it was written | All roles with Horses | Notes & photos |
| Photos, one row for each day | The day of the photo | All roles with Horses | Notes & photos |
| Training note | The date of the note | Roles with Training | Notes & photos |
| Training work (done, did not work) | The day of the work | Roles with Training | Training |
| Breeding record | The covering date | Roles with Breeding | Breeding |
| Weight and condition | The date measured | Roles with Health | Weights |
| Vaccination, farrier visit and note, worming, egg count, vet visit, condition, treatment | The date of the record | Roles with Health | One for each kind |
| Document | The day it was added | All roles with Horses | Documents |
| Departure | The last day of the stay | All roles with Horses | Placements |

A photo of an injury, a vet visit or a treatment is not in a photo row.
It is on the row of that record, as before.

A departure is a placement that ended with no new placement on the next
day. A move is not a departure.

## Who added each row

Each row shows a small label: who added it, a person of the yard or a
supplier. See `TIMELINE_ADDED_BY_PLAN.md`.

## Limits

The Timeline shows the newest of each kind: 30 Diary notes, 20 training
notes, 60 photos, 20 training records, 20 measurements, 20 documents.
A line at the end says when a kind is cut. The first 10 rows show, then
**Show older**.

Charges and invoices are not on the Timeline. They are money records and
have their own card and pages.

## Code

- `core/horse_record.py`: the photo rows, the departures, the limits.
- `core/views/horses.py`: `build_horse_timeline` (new arguments, all
  optional, so the preview pane of the list does not change),
  `TIMELINE_FILTERS`, `HorseDetailView`.
- `templates/horses/partials/timeline_record_head.html` and
  `timeline_record_body.html`: the new rows.
- Tests: `core/tests/test_horse_timeline_record.py`, and the browser test
  `e2e/tests/horse_diary.js`.

The page makes two more database queries (photos, training notes). The
notes, the documents, the weights and the training work come from queries
that the page made before.
