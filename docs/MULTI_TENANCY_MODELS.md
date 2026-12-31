# Multi-tenancy: the list of models

Date: 10 December 2026. Status: for review. Wave 0 of
[`MULTI_TENANCY_PLAN.md`](MULTI_TENANCY_PLAN.md), section 7.6.

**The list is now in code:** `horse_management/organisations/registry.py`.
When this page and the code differ, the code is correct.

Each model of the app, and what happens to it when one platform serves
many yards. Wave 0 adds the `organisation` key to the models in the first
four groups. Decision 1 in section 3 is answered. Decision 2 can wait
until wave 2.

## 1. Summary

| Group | Models | What happens |
|---|---|---|
| Yard data | 87 | Gets the `organisation` key. Every query is for the current yard. |
| Yard settings | 5 | Gets the key. One row for each yard, in place of one row for the whole install. |
| Platform, with a yard key that can be empty | 3 | Gets a key that can be empty. |
| C-vet practice data | 12 | No yard key. Already kept for one practice (`practice` key, `cvet/access.py`). |
| The person | 8 | No key. It follows the person to every yard. |
| Replaced | 1 | See the note. |
| Platform | 3 | No key. One for the whole platform. |
| Organisation and members | 2 | New in wave 0. Not filtered by yard: the app reads them to find the yard. |
| **Total** | **121** | |

So **95 models get the key**: the 87 yard models (with the 2 pedigree models, and the 3 of messaging capture added on 11 Dec 2026), the 5 yard settings, and the 3 platform models with a key that can be empty (`ScheduledRun` from wave 2, step 2).

How the list was made: every model class in a `models.py` file, with
its links to other models (a script reads the code). Django gave the
same count: 111 models, plus 21 history tables. Wave 0 then added
`Organisation` and `Membership`, with their 2 history tables. A history
table (`django-simple-history`) copies the fields of its model, so it gets
the key with its model.

Since wave 0, step 2, all 87 models have the key. Each one has the same
field, `organisation = organisation_key()` (`organisations/fields.py`):

- a key to `Organisation`, `on_delete=PROTECT`;
- `editable=False`: no form takes the yard from what a person sends;
- a value is needed, except on `AuditEvent`, `FailedTask` and (from wave 2) `ScheduledRun`;
- wave 0 only: a new row with no current yard gets organisation 1, and
  the database fills in 1 when an insert has no value. Wave 3 removes
  both.

The test `organisations/tests/test_registry.py` runs in CI. It fails when:

- a model is in no group;
- a yard model has no `organisation` key, or the key is wrong: not
  `on_delete=PROTECT`, editable in a form, or empty where it must have
  a value;
- a model of a person, C-vet or the platform has the key;
- a yard model (the 85 with a required key) has a manager that is not the
  yard manager (`organisations/managers.py`, wave 0 step 3), or a model
  with no key has one.

People (`auth.User`) have no key: one person can belong to more than one
yard. A yard's lists of people show only its members
(`organisations/people.py`, wave 1 step 2). A membership says that a person
belongs to a yard: staff, a farrier or a vet with a sign-in, or an owner
with a portal sign-in. It gives no access by itself; the role does. Signing
in, and the check that an email address or user name is free, are not
filtered: both are for the whole platform.

So a model made from now on gets its key and its manager on the day it is
made. Wave 1, step 1 added the save guard (`organisations/guards.py`): a
yard model's row is saved only while its yard is current, and a link from
it goes only to a row of the same yard. A test checks that each yard model
has the guard. `AuditEvent` and `FailedTask` keep the plain manager for now: their
rows can have no yard. Wave 1 decides what each yard sees of them.

## 2. The models

### Yard data (83)

Gets the `organisation` key. Every query is for the current yard.

| App | Model | Note |
|---|---|---|
| `billing` | `ServiceProvider` | The yard's farrier, vet and so on. Supplier logins above yards come later (roadmap 4.7), as for owners. |
| `billing` | `ExtraCharge` |  |
| `billing` | `ChargePayer` |  |
| `billing` | `YardCost` |  |
| `billing` | `ChargeRequest` |  |
| `billing` | `FeedOut` |  |
| `billing` | `FeedStock` |  |
| `billing` | `FeedType` | The yard's own list of feed types (Settings, Feed Types). |
| `billing` | `ServiceItem` |  |
| `core` | `Owner` | The yard's record of an owner. An owner account above yards comes later (section 2.2, part 11). |
| `core` | `OwnerImport` | One file of owners from the import tool (`core/owner_import.py`): the ids it made, for undo. |
| `core` | `YardmanImport` | One upload of Yardman files (`core/yardman_import.py`): the checked data until Import or Cancel, then only the ids it made, for undo. |
| `core` | `Location` |  |
| `core` | `Stable` |  |
| `core` | `LocationBoundaryHistory` |  |
| `core` | `LocationUsagePeriod` |  |
| `core` | `Horse` |  |
| `core` | `StableStay` |  |
| `core` | `Turnout` |  |
| `core` | `RateType` |  |
| `core` | `RatePrice` |  |
| `core` | `Placement` |  |
| `core` | `HorseNote` | Added 12 Dec 2026. The Diary of a horse. |
| `core` | `HorseOwnership` |  |
| `core` | `OwnershipShare` |  |
| `core` | `PlacementPayer` |  |
| `core` | `CalendarEntry` |  |
| `core` | `BillingBusiness` | Added 31 Dec 2026. Another business that the yard sends invoices from, with its own number series, bank details, VAT and Xero account. The main business is `BusinessSettings`. |
| `core` | `DashboardPreference` | One for each person at each yard: it holds a pinned location. |
| `core` | `Document` |  |
| `core` | `HorseIdentifier` |  |
| `core` | `HorsePhoto` |  |
| `core` | `Role` | Custom roles belong to a yard. The starter roles are made for each new yard. |
| `core` | `AttentionDismissal` | Dismisses one yard's item. |
| `cvet` | `PracticeYardLink` | The link between a practice and a yard. Gets the yard key, as its comment says. |
| `health` | `VaccinationType` | Each yard has its own list, made from the starter list. |
| `health` | `Vaccination` |  |
| `health` | `ProviderVisit` |  |
| `health` | `FarrierVisit` |  |
| `health` | `FarrierJob` |  |
| `health` | `FarrierNote` |  |
| `health` | `WormingTreatment` |  |
| `health` | `HorseMeasurement` |  |
| `health` | `WormEggCount` |  |
| `health` | `MedicalCondition` |  |
| `health` | `ConditionPhoto` |  |
| `health` | `VetVisit` |  |
| `health` | `VisitPhoto` |  |
| `health` | `Treatment` |  |
| `health` | `TreatmentPhoto` |  |
| `health` | `BreedingRecord` |  |
| `health` | `Covering` |  |
| `health` | `FoalNote` |  |
| `health` | `PregnancyScan` |  |
| `invoicing` | `ClientCredit` | One Xero credit once in each yard. |
| `invoicing` | `Invoice` | Invoice numbers become unique for each yard (section 2.2, part 10). |
| `invoicing` | `InvoiceLineItem` |  |
| `invoicing` | `Payment` |  |
| `messaging` | `ChatLink` | Added 11 Dec 2026. The link of a person's Telegram account to their user at one yard. Found by the base manager, because the yard is not known until the link is found (`messaging/capture.py`). |
| `messaging` | `LinkCode` | Added 11 Dec 2026. Found by the base manager, as `ChatLink`. |
| `messaging` | `Capture` | Added 11 Dec 2026. |
| `notifications` | `Notification` | A notification is about one yard's horse, invoice or job. |
| `notifications` | `PushSummarySent` | Added 17 Dec 2026. The claim of one person's daily phone summary in one yard: the summary is one yard's work, so a person in two yards gets one from each. |
| `owner_updates` | `RaceEntry` |  |
| `owner_updates` | `OwnerUpdate` |  |
| `owner_updates` | `OwnerLink` |  |
| `racing` | `RacingColours` | Added 13 Dec 2026 (docs/DOOR_TAGS_PLAN.md). Its group is in `organisation_groups` on the app config. |
| `racing` | `DoorTag` | Added 13 Dec 2026 (docs/DOOR_TAGS_PLAN.md, step 2). One for each horse. Its group is in `organisation_groups` on the app config. |
| `pedigree` | `ImportBatch` | Also the pattern for the new import tool (section 7.5). |
| `pedigree` | `ImportRow` |  |
| `pedigree` | `ProposedChange` |  |
| `pedigree` | `PedigreeHorse` | One set for each yard (section 3, decision 1). |
| `pedigree` | `PedigreeMerge` | Follows `PedigreeHorse`. |
| `staff` | `StaffMember` |  |
| `staff` | `Certificate` |  |
| `staff` | `WorkDay` |  |
| `staff` | `DayMark` |  |
| `staff` | `EnteredWeek` |  |
| `staff` | `MonthLock` |  |
| `staff` | `Shift` |  |
| `training` | `WorkType` | Each yard has its own list. |
| `training` | `Activity` |  |
| `training` | `Lot` |  |
| `training` | `LotMember` |  |
| `training` | `HorseTraining` |  |
| `training` | `LotDay` |  |
| `training` | `Venue` |  |
| `training` | `Rider` |  |
| `training` | `LotWeekPlan` |  |
| `training` | `TrainingNote` |  |
| `training` | `DayNote` |  |
| `xero_integration` | `XeroContactMapping` | One for each client in each Xero organisation. |
| `xero_integration` | `XeroInvoiceSync` |  |

### Yard settings (5)

Gets the key. One row for each yard, in place of one row for the whole install.

| App | Model | Note |
|---|---|---|
| `core` | `SiteSettings` | One row for each yard. |
| `core` | `BusinessSettings` | One row for each yard (today `pk=1`). `get_settings()` reads the current yard. |
| `racing` | `DoorTagSettings` | One row for each yard. Added 14 Dec 2026 (docs/DOOR_TAGS_PLAN.md, step 3). Its group is in `organisation_groups` on the app config. |
| `training` | `TrainingSettings` | One row for each yard. |
| `xero_integration` | `XeroConnection` | One row for each yard for the main business (`business` is empty), and one for each `BillingBusiness`. Each row connects its own Xero organisation. |

### Platform, with a yard key that can be empty (3)

Gets a key that can be empty.

| App | Model | Note |
|---|---|---|
| `core` | `FailedTask` | Yard key that can be empty: a task that runs for one yard records it (section 2.2, part 9). A yard sees only its own (`organisations/history.py`, wave 1 step 4). |
| `core` | `AuditEvent` | Yard key that can be empty: a sign-in has no yard; a change to a record has one. A yard sees only its own; a row with no yard is for the platform only (wave 1 step 4). |
| `core` | `ScheduledRun` | The run of a scheduled task for one yard (wave 2 step 2). Each yard claims its own run each day. A task for the whole platform (the backup) has no yard. |

### C-vet practice data (12)

No yard key. Already kept for one practice (`practice` key, `cvet/access.py`).

| App | Models |
|---|---|
| `cvet` | `Practice`, `PracticeMember`, `Client`, `ClientHorse`, `Visit`, `ClinicalNote`, `PriceItem`, `NoteLine`, `Bill`, `BillLine`, `ClinicalFile`, `SyncReceipt` |

### The person (8)

No key. It follows the person to every yard.

| App | Model | Note |
|---|---|---|
| `core` | `MFAExemption` | Replaced on 30 Dec 2026 by `Membership.two_step_excused`: each yard decides for itself. No code reads this table. |
| `core` | `GoogleIdentity` | The person's Google link. The same at every yard. |
| `core` | `UserProfile` | The person: text size, and so on. The same at every yard. |
| `notifications` | `NotificationPreference` | Old table, no longer written. |
| `notifications` | `NotificationTopicPreference` | The person's choice for each topic. **Decide in wave 2:** the same at every yard, or one for each yard. |
| `notifications` | `PushSettings` | The person's summary hour and quiet hours. |
| `notifications` | `PushSubscription` | A device of the person. |
| `notifications` | `AppPushDevice` | An iPhone of the person, with the C-Gate app (Apple push, `notifications/apns.py`). |

### Replaced (1)

See the note.

| App | Model | Note |
|---|---|---|
| `core` | `UserRole` | Replaced by `Membership` (person, yard, role) in wave 2, step 4. Kept as a copy of the role in organisation 1 until wave 3; no code reads its rows. The role history before migration `organisations 0004` reads its history table (`core/audit.py`, `tracked_history`). |

### Platform (3)

No key. One for the whole platform.

| App | Model | Note |
|---|---|---|
| `core` | `BackupRun` | The backup of the whole database. |
| `marketing` | `ContactMessage` | A message from the public marketing site. |
| `notifications` | `PushKey` | The server's key for web push. One for the platform. |

### Organisation and members (2)

New in wave 0. Not filtered by yard: the app reads them to find the yard.

| App | Model | Note |
|---|---|---|
| `organisations` | `Organisation` | A yard. Organisation 1 is the yard the install served before (migration `0002`, its name from `BusinessSettings`). |
| `organisations` | `Membership` | A person at a yard. Wave 0: one row for each person with a role. Wave 1, step 2: one row for each person (migration `0003`), and a new person is a member of the yard where they are made (`organisations/signals.py`). Wave 2, step 4: it has the person's role in that yard (`role`), and access is read from it (`organisations/roles.py`). With no role, it gives no access. Wave 2, step 5: a person in two yards has two rows, and chooses the yard in the side menu (`organisations/middleware.py`). |

## 3. Decisions

1. **Pedigree records** (`PedigreeHorse`, `PedigreeMerge`). One set for
   each yard, or one set shared by all yards? **Recommended: one for each
   yard now.** A shared stallion record that one yard edits would change
   what another yard sees, and `checked_by` is a person at one yard. A
   shared reference list of stallions can come later, read only.

   **Answer (10 December 2026): one set for each yard.** The aim for
   later is a central source: data from Weatherbys (or another source)
   in one place, and a yard selects a horse from it into its own yard.
   That is not possible now (Weatherbys has no public API; its data
   feeds are licensed, `HORSE_IDENTITY_AND_PEDIGREE_PLAN.md`, section 5).
   The design for later, so that nothing done now must be undone:

   - A **reference table** on the platform (group "Platform", no yard
     key), read only, filled from the licensed source.
   - Each yard's `PedigreeHorse` gets a link to a reference row. To
     "select a horse into the yard" makes or updates the yard's row from
     the reference row, and keeps the link.
   - The match uses the identifiers that the yard already keeps
     (`core.HorseIdentifier`: stud book, racing, microchip, passport),
     then the name, country and year of birth (`pedigree/matching.py`).
   - Check the licence first: it can say if data from the source may be
     shown to every yard, or only to the yard that pays for it.
2. **Notification choices** (`NotificationTopicPreference`). The same
   at every yard, or one set for each yard? This can wait until wave 2.
   Recommended: the same at every yard for now; most people work at one
   yard.

## 4. Links to check in wave 1

These links go from one group to another. Wave 1 checks that each one
stays inside one yard.

| From | To | Check |
|---|---|---|
| `cvet.ClinicalNote.horse` | `core.Horse` | The horse is at a yard that the practice is linked to (`PracticeYardLink`). |
| `cvet.Bill.to_owner`, `cvet.Bill.yard_cost` | `core.Owner`, `billing.YardCost` | The same yard as the bill's link. |
| `cvet.PracticeYardLink.service_provider` | `billing.ServiceProvider` | The same yard as the link. |
| `core.MFAExemption.granted_by` | a person | An Administrator of one of the person's yards. |
| Every link between two yard models | | Both rows are in the same yard. The save guard (`organisations/guards.py`, wave 1 step 1) checks it: a foreign key to a row that is already loaded, and each many-to-many link. |

## 5. Wave 1 work list: lists of yard rows built at import

**Closed in wave 1, step 1 (11 December 2026), with no change to the
forms.** The yard manager now reads the yard when a query runs, not when
Python makes the queryset (`organisations/managers.py`,
`CurrentOrganisation`). A list that Python makes at import is filtered by
the yard of the request that uses it. The test
`organisations/tests/test_forms.py` checks the list of yard rows in each
form of the project (93 lists in 109 forms on 11 December 2026). It fails
for a list that does not use the yard manager.

In wave 3 (strict mode) a list made at import is not refused: making a
queryset is not a query. Only a query that runs with no yard is refused.

Found by the yard manager's warn mode (wave 0, step 3) on 11 December
2026: **55 places in 9 files** built a list of yard rows when Python
imported the module. No yard was current then. With the manager of wave
0, the list was never filtered by yard, also when a request used it
later. With two yards, a form could have offered another yard's horses.

Three kinds:

- **Form class** (27): a `ModelForm` with a key to a yard model. Django
  builds the field's list when it defines the class.
- **Field** (15): a field with a list, for example
  `queryset=Horse.objects.filter(is_active=True)`.
- **`.none()`** (13): an empty list that `__init__` replaces.

The production log (`organisations.scope`) now names only the places that
run a query with no yard: Celery tasks and commands (wave 2).

| Place | Kind | Models |
|---|---|---|
| `billing/forms.py:182` | Form class | `VaccinationType` |
| `billing/forms.py:221` | Form class | `ServiceProvider`, `Horse`, `Owner` |
| `billing/forms.py:263` | Form class | `Horse` |
| `billing/forms.py:306` | Form class | `ServiceProvider`, `Owner` |
| `billing/forms.py:315` | Field | `Horse` |
| `billing/forms.py:362` | Form class | `ServiceProvider` |
| `billing/forms.py:402` | Form class | `StaffMember` |
| `core/forms.py:172` | Field | `Owner` |
| `core/forms.py:638` | `.none()` | `Stable` |
| `core/forms.py:1019` | Form class | `Horse`, `Location`, `Owner`, `RateType` |
| `core/forms.py:1092` | `.none()` | `Stable` |
| `core/forms.py:1157` | `.none()` | `Stable` |
| `core/forms.py:1197` | `.none()` | `Horse` |
| `core/forms.py:1241` | `.none()` | `Horse` |
| `core/forms.py:1287` | Field | `Location` |
| `core/forms.py:1315` | Field | `RateType` |
| `core/forms.py:1460` | Field | `Horse` |
| `core/forms.py:1467` | Field | `RateType` |
| `core/forms.py:1472` | Field | `RateType` |
| `core/forms.py:1491` | `.none()` | `Stable` |
| `core/forms.py:1561` | Field | `Location` |
| `core/forms.py:1576` | Field | `RateType` |
| `core/forms.py:1648` | Field | `Location` |
| `core/forms.py:1652` | Field | `RateType` |
| `core/forms.py:2471` | Form class | `Horse`, `Location` |
| `health/forms.py:113` | Form class | `ServiceProvider`, `Horse`, `VaccinationType` |
| `health/forms.py:272` | Form class | `ServiceProvider`, `Horse` |
| `health/forms.py:345` | Form class | `Horse`, `WormEggCount` |
| `health/forms.py:426` | Form class | `Horse` |
| `health/forms.py:467` | Form class | `Horse` |
| `health/forms.py:491` | Form class | `Horse` |
| `health/forms.py:584` | Form class | `ServiceProvider`, `Horse` |
| `health/forms.py:591` | `.none()` | `MedicalCondition` |
| `health/forms.py:643` | `.none()` | `VaccinationType` |
| `health/forms.py:804` | Form class | `ServiceProvider`, `VaccinationType` |
| `health/forms.py:836` | Form class | `ServiceProvider` |
| `health/forms.py:899` | Form class | `ServiceProvider` |
| `health/forms.py:966` | Form class | `Horse` |
| `health/forms.py:1110` | `.none()` | `Horse` |
| `health/injury.py:91` | `.none()` | `VetVisit` |
| `health/injury.py:100` | `.none()` | `ServiceProvider` |
| `health/treatments.py:70` | Form class | `MedicalCondition` |
| `invoicing/forms.py:46` | Field | `Owner` |
| `owner_updates/forms.py:76` | Form class | `HorsePhoto` |
| `owner_updates/forms.py:135` | `.none()` | `Horse` |
| `owner_updates/forms.py:165` | Form class | `Horse` |
| `pedigree/import_views.py:27` | Field | `Location` |
| `pedigree/import_views.py:30` | Field | `Owner` |
| `pedigree/import_views.py:33` | Field | `RateType` |
| `training/forms.py:169` | Form class | `Horse`, `Venue`, `WorkType` |
| `training/forms.py:196` | Form class | `Venue`, `WorkType` |
| `training/forms.py:250` | Form class | `WorkType` |
| `training/forms.py:288` | `.none()` | `Lot` |
| `training/forms.py:348` | Form class | `Venue`, `WorkType` |
| `training/forms.py:388` | Form class | `StaffMember` |
