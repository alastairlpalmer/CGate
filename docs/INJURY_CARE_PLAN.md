# Injury care: updates on the Timeline, treatments, and a new injury from a vet visit

Date: 6 December 2026. Status: built.

The owner tested an injury on a horse ("Cut front leg" on Ginger) and found three problems with how an injury, a vet visit and the later care work together. This plan follows sections 9.5 to 9.13 of `TRAINING_BOARD_REDESIGN_PLAN.md`, which built the injury form, photos on an injury, and the link from a vet visit to an injury.

## 1. The problems

| # | What the owner saw | Cause in the code |
|---|---|---|
| 1 | Photos added to the injury today ("Changing bandage", Day 2) do not show on the horse's Timeline. They show only in the injury pop-out. | `build_horse_timeline` adds one row for a condition, on its first day. "Add photos" makes `ConditionPhoto` rows, and nothing reads them for the Timeline. |
| 2 | There is no record for care that the yard gives itself: walking out, stretches, a new bandage, cold hosing. | The only record of a treatment is the Treatment box of a vet visit. A visit is the vet's work, and it has a cost. The yard puts its own care in the note of a photo, or nowhere. |
| 3 | The vet visit form asks for a reason or an injury, but it cannot make a new injury. | `VetVisitForm` lists only the conditions that exist. With no condition, the box is not there. The line at the top sends the person to another form, and what they typed is lost. |

A fourth fault came from the same check: on the Timeline, only an **injury** opens the pop-out. A condition of the kind Illness or Other does not, also when it has photos.

## 2. The fixes

### 2.1 Every update of an injury is on the Timeline

| Row | When it shows | What it shows |
|---|---|---|
| The injury or condition | On its first day, as before. | Now also the photos of that day, as small pictures. |
| **Photos** (new) | One row for each later day with photos from **Add photos**. | "Photos · Cut front leg · Day 2", the note typed with the photos, and the small pictures. A tap opens the viewer. |
| **Treatment** (new, 2.2) | On the day of the treatment. | What was done, how long, the note, the injury it is for, and its photos. |
| Vet visit | As before. | It keeps its photos. |

- The new rows are in the **Conditions** filter.
- The name of each injury or condition on the Timeline opens the pop-out, whatever its kind.
- A photo is shown on one row only: the row of the record that it came with.

### 2.2 A Treatment record

A treatment is care that the yard gives, not the vet: walking in hand, stretches, a new bandage, cold hosing, a poultice, medicine.

| Field | Rule |
|---|---|
| For an injury or condition | Optional. When the horse has one open condition, it is chosen at the start. From the injury pop-out, that injury is chosen. |
| Date | Today at the start. Not after today. Not before the date of the injury. |
| What did you do? | Required. Buttons under the box fill it: Changed the bandage, Cold hosed, Walked in hand, Stretches, Poultice, Gave medicine. |
| Minutes | Optional. |
| Notes | Optional. |
| Photos | Optional. Take photo or From gallery. |

Where a person finds it:

- **Treatment** tile on the Record card, in the group **Vet and health** (on a phone: **More**, then **Treatment**).
- **Add treatment** in the injury pop-out. After the save, the pop-out shows again with the new treatment.
- The pop-out has a **Treatments** part, after **Vet visits**, with **Edit** on each one.
- The Timeline row has **Edit**. The edit form has **Delete**.
- On a phone the pop-out footer has room for two buttons only: **Add photos** and **Add treatment**. **Close** is hidden there, because the X at the top of the sheet closes it. On a computer the three buttons show.

Data: `health.Treatment` and `health.TreatmentPhoto`, migration `health/0023`. Two new tables, so the code before it works during the deploy. The photos of a treatment have the shape of the photos of a vet visit: a `core.HorsePhoto` with the category Injury and a link row. They are in the horse's Photos card, and the injury shows them in its photos by day with the mark "Treatment". The text of the treatment is the note of its photos.

A treatment has no cost and makes no charge. To see it needs View on Health. To add, edit or delete it needs Full on Health. Delete keeps the photos on the horse's Photos card.

The training profile's list (Health and rest) shows treatments also.

### 2.3 A new injury from the vet visit form

- The box **For an injury or condition** is always there. Its choices: "Not for an injury or condition", the conditions of the horse, and **New injury or condition…**.
- **New injury or condition…** shows three boxes: **What is it?**, **Kind** (Injury at the start) and **Part of the body**.
- One save makes the condition (Active, on the date of the visit, or today if the visit is booked for a later day) and the visit joined to it. A fault in one part saves no part.
- **Reason** is optional when the visit is for an injury or condition: the name of the injury is the reason. A visit for no injury still needs a reason.
- The box is now its own part, because it can open more boxes. In the pop-up sheet it comes right after **Reason** (`PopupFormMixin.popup_main_extra_at`): the hint below Reason says that an injury can be the reason, so the box must be next to it. The browser check found it below **Cost** first.
- The line at the top changes. It shows only when the person can set the training status: "Box rest or rest from work? Use Record an injury. It also sets the training status."

## 3. Rules kept

- A vet visit, a treatment and a photo are never joined to a condition of another horse.
- One form, one transaction: a fault saves nothing. Photos are saved after the record: a bad file is reported, and the record stays.
- The horse list's preview pane does not change (it shows no conditions).

## 4. Tests

- `health/test_treatments.py`: the model, the form rules, add, edit, delete, access, photos, the pop-out, the Record tile.
- `health/test_injury_timeline_updates.py`: the Photos rows, Day 0 photos on the condition row, Treatment rows, the filter, the pop-out link for every kind.
- `health/test_visit_new_injury.py`: the box for a horse with no condition, a new injury in one save, the reason rules, the edit form, the hint line.
- Changed tests that expected the box to be absent for a horse with no condition, and the old hint text.
