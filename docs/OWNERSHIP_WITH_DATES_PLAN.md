# Ownership with dates: a plan

Status: **Proposed (8 December 2026).** Not built. Decide before roadmap item R.6 (syndicates).

**The request (8 December 2026):** the owners review found that ownership is kept in too many layers. Item 5.1 asked for a safe first step and a design for ownership with dates. The safe first step is built (section 6). This document is the design.

---

## 0. Summary

| Question | Answer |
|---|---|
| What is wrong now? | Ownership has no dates. So the app copies "who paid" into 3 other places when the owners change. The code must keep 4 stores in step. |
| What do we propose? | Give each ownership share a **start date** and an **end date**. Billing reads the shares that were in force on each day. |
| What goes away? | `PlacementPayer`, `ChargePayer`, the copy of the owner on each stay (`Placement.owner`, as a billing input), and the legacy `HorseOwnership` table. |
| Why now? | Syndicates (R.6) need members who join and leave on dates. Racing prize money (R.7) must be split by the shares on race day. Both need dated shares. |
| How big? | About 3–4 weeks for one developer, with a long test period on a copy of the live data. |
| Risk | High. It changes how every invoice finds its payers. Section 5 says how to control the risk. |

---

## 1. How ownership is kept today

| Store | What it holds | Dates? | Who writes it |
|---|---|---|---|
| `OwnershipShare` | Who owns the horse **now**: owner, share %, primary contact | No | The ownership form, the arrival form, a move with a new owner |
| `Placement.owner` | The owner the stay is billed to. It follows the primary share (`sync_placement_owner`). | The stay's dates | Arrival, move, change of owners |
| `PlacementPayer` | Who pays for a stay that ended before the owners changed (a frozen copy of the old shares) | Through the stay | `PlacementService.change_owners` |
| `ChargePayer` | Who pays for a charge dated before the owners changed (a frozen copy of the old shares) | Through the charge | `PlacementService._keep_charge_payers` |
| `HorseOwnership` (legacy) | Dated shares from an early version. Nothing reads or writes it now. | Yes | Nothing |

The rule for "who owns this horse" now lives in one place (`core.models.owner_from`, item 5.2). The data is still in 4 live stores.

**Problems this causes:**

1. **A change of owners must split stays and freeze payers.** `change_owners` cuts the open stay in two, writes `PlacementPayer` rows for the earlier stays and `ChargePayer` rows for the earlier charges. Each of these was a bug fix. Each new kind of bill (training fees, prize money) needs the same care again.
2. **No history.** The app cannot answer "who owned this horse on 1 March?". It can only answer "who pays for this stay?".
3. **Syndicates cannot fit.** A member who joins in June must not pay for May. Today that needs a change of owners for each join and each leave, with a split stay each time.
4. **Two rules for billing.** The invoice run bills co-owned horses by share and single-owner horses by the stay's owner (`InvoiceService.calculate_livery_charges`). This is correct but hard to follow.

---

## 2. The proposal

### 2.1 Model

Add two fields to `OwnershipShare`:

| Field | Type | Meaning |
|---|---|---|
| `starts_on` | Date, required | The first day the share is in force |
| `ends_on` | Date, can be empty | The last day the share is in force. Empty means "still in force". |

Rules (database constraints where possible):

- `ends_on` is on or after `starts_on`.
- On each day, the shares of a horse that are in force add up to exactly 100%, or the horse has no shares on that day.
- On each day, at most one share of a horse is the primary contact.
- `unique_together (horse, owner)` changes to "no two shares of the same owner and horse overlap in time".

The "add up to 100%" rule covers many rows, so a check constraint cannot hold it. The form and a service function check it, inside a transaction that locks the horse row (as `BaseOwnershipShareFormSet.save` does now).

### 2.2 Reading the shares

One function answers every question:

```python
def shares_on(horse, day) -> list[OwnershipShare]
def shares_between(horse, first_day, last_day) -> list[(share, from, to)]
```

- The horse page, the owner page and the reminders use `shares_on(horse, today)`.
- The invoice run uses `shares_between(horse, period_start, period_end)` and bills each part of the period to the shares in force.
- A charge is billed by `shares_on(horse, charge.date)`.
- Prize money (R.7) is split by `shares_on(horse, race_day)`.

### 2.3 A change of owners

The ownership pop-up keeps its "Owners change from" date. On save:

1. The shares in force before that date get `ends_on = date − 1 day`.
2. The new shares get `starts_on = date`.

Nothing else changes. No stay is split. No payer is frozen. The invoice run reads the dates.

The rule "the owners cannot change from a date that is already on an invoice" stays. The rule "no date in the future" can go: a sale agreed for next month can be entered now.

### 2.4 Stays

`Placement.owner` stays as a field for one release, read only for display, then goes. A stay says where the horse was and at what rate. The shares say who pays.

---

## 3. What goes away

| Goes | Replaced by |
|---|---|
| `PlacementPayer` | `shares_between` on the stay's dates |
| `ChargePayer` | `shares_on` on the charge's date |
| `sync_placement_owner`, the stay split in `change_owners` | Closing and opening shares on a date |
| Two billing rules (co-owned and single-owner) | One rule: bill by the shares in force |
| `HorseOwnership` (legacy) | Its rows become closed shares (section 4, step 3) |
| `manage.py sync_placement_owners` | Not needed |

---

## 4. How to move the data

Each step is its own release. Each is reversible until step 6.

| Step | Work | Check |
|---|---|---|
| 1 | Add `starts_on` and `ends_on`, both empty. | `makemigrations --check` |
| 2 | Fill `starts_on` for each share: the start of the horse's earliest stay with that owner, or else the share's `created_at` date. | A report: shares with no stay. |
| 3 | Run `manage.py check_legacy_ownership --csv` on live data. For each legacy row marked "Ended" or "only record", add a closed share. Rows marked "Same as the current share" give the start date of that share. | The yard confirms the report before the write. |
| 4 | For each `PlacementPayer` and `ChargePayer` group, add closed shares for the old owners up to the day before the change. | The invoice run on a copy of live data gives the **same** invoices, to the penny, for the last 12 months. |
| 5 | Switch the invoice run, reminders and pages to `shares_on` / `shares_between`. Keep the old code behind a setting for one month. | Run both and compare each night. Any difference is an alert. |
| 6 | Drop `PlacementPayer`, `ChargePayer`, `HorseOwnership`, and `Placement.owner` as a billing input. | Full test suite; one month with no differences in step 5. |

---

## 5. Risks and how to control them

| Risk | Control |
|---|---|
| An invoice goes to the wrong owner | Step 4 compares 12 months of invoices to the penny. Step 5 runs both rules side by side for a month. |
| Shares do not add up to 100% on some days | A data check page (roadmap 1.2, invoice run checks) lists each horse and each day range with a wrong total. |
| Staff enter a sale on the wrong date | The pop-up shows what changes: "From 1 March, livery is billed to Jane Smith (100%). Before that, to Tom Brown." |
| Already-invoiced days change payer | The existing rule stays: no change of owners on a day that is on an invoice. |
| Performance: billing reads more rows | Index `(horse, starts_on, ends_on)`. The invoice run already loads shares for each horse. |

---

## 6. Built now (the safe first step, 8 December 2026)

- **`HorseOwnership` is read only and visible.** The admin shows it with no add, change or delete (`core/admin.py`). The model's docstring says what it is.
- **A data check:** `python manage.py check_legacy_ownership [--csv FILE]` lists the rows and says, for each one, whether it agrees with the current shares, is ended history, or is the only record. It changes nothing.
- **It no longer blocks a delete by itself.** An owner whose only record is a legacy row can be deleted. The confirmation names the rows, and they go with the owner. An owner with any other record still can only be archived.
- **Personal data:** the owner's data export has `earlier_ownership.csv`. Erasing an owner's details clears the notes on their legacy rows and on their ownership shares.

---

## 7. Decisions to make

| # | Decision | Recommendation |
|---|---|---|
| 1 | Build dated shares before syndicates (R.6)? | **Yes.** R.6 needs them, and building R.6 on the current model adds a fourth payer store. |
| 2 | Allow a change of owners dated in the future? | **Yes**, once shares have dates. A sale is often agreed before it takes effect. |
| 3 | Keep the legacy rows after step 3? | **No.** After step 3 their facts are in closed shares. Drop the table in step 6. |
