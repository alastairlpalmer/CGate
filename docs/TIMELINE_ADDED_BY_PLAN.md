# Timeline: who added each row

Date: 15 December 2026. Status: built.

## Why

A person who reads the horse Timeline must see who added each row:
a supplier (a vet, a farrier) or a person of the yard. At the moment,
only a Diary note shows a name.

## The rule

Each row of the Timeline shows one small label: who added the record.

- **Yard**: a person of the yard added it. The label shows the first
  name of the person: `Yard · Jo`.
- **Supplier**: a supplier added it from their own tool (the farrier
  page or C-vet). The label shows the type and the business name:
  `Vet · Ames Equine`, `Farrier · J Smith`.
- **No label**: the app does not know who added it (an old record, a
  record from an import or a scheduled task).

"Added by" is not "done by". A groom can add a vaccination and select the
vet who gave it. That row shows `Yard · Jo`. The vet stays in the body
of the row, as now.

## How the label looks

- One pill, after the kind name in the head of the row:
  `[icon] Vet visit   (stethoscope) Vet · Ames Equine`.
- Small: `text-[11px]`, a 12 px icon, a light tint, no border.
- Only Tailwind utilities that `styles.css` has already: the stylesheet
  is at its size limit (`core/tests/test_phone_speed.py`), and the pill
  adds 0 bytes to it.
- Two colours only, one for each group. Do not use rust (`saddle`): it
  means "needs attention" on the Timeline.
  - Yard: `sage` text on a light sage tint, a person icon (`i-user`).
  - Supplier: `info-blue` text on a light blue tint, the icon of the
    supplier type (stethoscope, horseshoe; the person icon for others).
- The text says the group, so the colour is not the only signal.
- A screen reader hears "Added by Jo, yard" (an `sr-only` prefix).
- The Diary note, training note and document rows showed the name in
  their body. The pill replaces that name, so the name does not show two
  times. The tooltip gives the full name of a person of the yard.
- On a phone, the pill goes to a second line when the head is too long.

## Where "who" comes from

### 1. Records that keep the user now

| Row | Field |
|---|---|
| Diary note | `HorseNote.created_by` |
| Training note | `TrainingNote.created_by` |
| Training work | `Activity.created_by` |
| Treatment | `Treatment.recorded_by` |
| Document | `Document.uploaded_by` |
| Photos | `HorsePhoto.uploaded_by` (a day can have more than one person: show each, up to 2, then "+1") |
| Farrier note | `FarrierNote.created_by` |
| Training status | the `history_user` of the `Horse` history row |

### 2. Records that do not keep the user

Add one field to each: `created_by` (a nullable foreign key to the user,
`SET_NULL`, `related_name='+'`). `save()` fills it on a new row from
`core.audit.request_user()`. This is the same as `ExtraCharge` does now
(`billing/models.py`).

- `Vaccination`, `FarrierVisit`, `WormingTreatment`, `WormEggCount`,
  `VetVisit`, `MedicalCondition`, `BreedingRecord`, the weight and
  condition record, `Placement`, `StableStay`.

The field and the `save()` code are in one abstract model,
`core/added_by.py: AddedBy`, so that each model does not have its own copy.
The field is not editable, so it is on no form.

### 3. Records that a supplier tool makes

- **Farrier page** (`health/farrier.py`): the farrier is signed in, so
  `request_user()` is the farrier's login. Nothing more to do.
- **C-vet** (`cvet/billing.py`): it makes the `Vaccination` and the
  `VetVisit`. Set `created_by` to the note's `author` in the code, so the
  user is correct when no request runs.

### 4. Old records

Migration `cvet 0013` fills them. It is a cvet migration because only the
cvet app may read the clinical notes (`cvet/tests_ownership.py`).

- A `FarrierVisit` with a `provider_visit` came from the farrier page.
  A data migration sets `created_by` to `provider.user`.
- A `Vaccination` or a `VetVisit` in a `ClinicalNote.yard_records` came
  from C-vet. A data migration sets `created_by` to the note's `author`.
- All other old rows stay empty and show no label. Do not guess.

## Is the user a supplier or the yard?

One function, `core/horse_record.py: who(user)`, gives a `Who`
(`group` 'supplier' or 'yard', `kind`, `name`, `icon`) or `None`:

1. No user: `None`.
2. The user has a `ServiceProvider` (`user.service_provider`): supplier.
   Name: the provider name. Type: `provider_type`.
3. The user has a `PracticeMember` (C-vet): supplier, type Vet. Name:
   the practice name.
4. All other users: yard. Name: the first name, else the user name.

`mark_added_by(events)` puts a list on each event as `event['by']` (at
most 2 people; a photo row can have more, the rest is `event['by_more']`).
`build_horse_timeline` calls it. The template reads only `event.by`, so it
does not need to know which field each kind uses. A departure has no
label: the app does not keep who ended the stay.

## Database queries

- `mark_added_by` loads all the users of the rows in one query, with
  their provider and practice.
- More people do not make more queries. A test counts them.
- The preview pane of the horse list uses the same builder. It gets the
  label too, with the same queries.

## Steps

1. Migrations `core 0092` and `health 0025`: add `created_by` to the
   models of section 2.
2. `AddedBy`, and use it on those models.
3. C-vet: set `created_by` when it makes yard records.
4. Migration `cvet 0013` (data): the old farrier page and C-vet rows.
5. `who(user)`, `mark_added_by` and `event['by']` in `build_horse_timeline`.
6. The pill: one new partial, `horses/partials/timeline_added_by.html`,
   included in the head of each row. Remove the name from the Diary
   note body.
7. Tests:
   - each kind gives the correct `by` (yard, farrier, C-vet vet, none);
   - a farrier page save and a C-vet sync fill `created_by`;
   - the query count of the horse page does not go up;
   - `core/tests/test_timeline_added_by.py` and `cvet/tests_added_by.py`.
8. Update `docs/HORSE_TIMELINE_RECORD.md`: add a "Who" column.

## Not in this plan

- A filter for "only supplier rows". It is easy to add later, as a pill.
- "Changed by" for an edit. The label is for the person who added the
  record only.
- Charges and invoices: they are not on the Timeline.

## Decisions

The owner agreed these on 15 December 2026:

1. Old records with no user show no label.
2. A supplier shows the business name.
3. All people of the yard are one group, "Yard".
