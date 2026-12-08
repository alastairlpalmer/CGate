# Owner updates

Status: built (December 2026). Off until a yard sets `OWNER_UPDATES_ENABLED=True`.

The app writes a draft update about each horse for its owners. The yard and the office read the draft, add their own word, plans and photos, and send it. The trainer does not write updates from nothing.

Code: `horse_management/owner_updates/`.

## 1. The parts

| Part | Where | What it does |
| --- | --- | --- |
| Ready to send | Office > Owner updates | The drafts. "Needs your word" first, then "Ready to send" with **Send all**. Also: updates that wait for the morning, horses with no update for 14 days, and the updates sent. |
| The edit pop-up | "Add your word" on a draft | The yard's own word, plans (for example "aim for Newbury in March"), photos and a voice note. **Save** or **Save and send**. |
| Quick update | Owner updates > Quick update, or Record > Owner update on a horse | One message, photos and a voice note for one horse or many. **Send now** or **Save to Ready to send**. Made for a phone. |
| Races | Owner updates > Races, or Record > Race entry on a horse | Race entries and results. Each change of status starts a draft. |
| The owner's page | The link in each email (`/o/<key>/`) | The horse's sent updates, photos and voice notes. No password. |
| Update links | The owner's page in the app | How many links work, when one was last opened, and **Stop their links**. |
| Dashboard | Needs action (Office) | "N owner updates to send" and "N horses with no owner update for 14 days". |

## 2. The rules

1. **Nothing is sent by itself.** The app drafts. A person sends.
2. **Some news needs a personal word.** A draft waits ("Needs your word") until the yard writes its own word, when the week has:
   - a vet visit
   - a new condition
   - a cost at or above `OWNER_UPDATES_LARGE_COST` (default £250)
   - a non-runner
   - nothing recorded
3. **Injury and vet photos are not added by the app.** The yard can tick them by hand.
4. **Every owner gets it.** All co-owners of the horse, not only the primary contact. A horse with no shares goes to the owner of its stay.
5. **One email for each owner.** All their horses' updates are in one email. Up to 3 photos show in the email. The rest are on the owner's page.
6. **Quiet hours.** An update sent in quiet hours (default 21:00 to 07:00) waits. It goes when they end. The scheduled job runs every 15 minutes.
7. **No email that works.** The owner is marked "(no email)" on the draft. The yard uses **Share from phone** (the phone's share sheet: WhatsApp, a text), then **I shared it**. If no owner of the horse can get email, the update stays a draft.
8. **Replies go to the yard.** The email's Reply-To is the yard's email in Settings.

## 3. The weekly draft

On Friday at 06:10 the app drafts an update for each horse on the yard. It covers the 7 days that end yesterday. It reads:

- work done (when Training is on)
- moves to a new location
- the farrier, vaccinations and worming
- vet visits and new conditions (these hold the draft, see rule 2)
- large costs (these hold the draft, but the amount is not in the text)
- photos of the week, but not injury or vet photos

**Draft this week's updates now** on Ready to send does the same at any time. It is safe to run twice: a horse gets one weekly update for each week.

## 4. Race news

A new race entry, or a change of status, starts a draft. Two changes before a send make one draft, not two.

| Status | The draft says | Needs a word |
| --- | --- | --- |
| Entered | "X is entered for the Y at Newbury on 14 March (2m 4f)." | No |
| Declared | "X is declared to run in ... ridden by Z." | No |
| Non-runner | "X will not run in ..." | Yes: say why |
| Ran | "X finished 2nd of 12 in ..." | No |

## 5. The owner's page and its link

- Each owner has their own link to each horse. The yard can stop one owner's link and keep the others.
- A link works for `OWNER_UPDATES_LINK_DAYS` (default 90) after the last update that carried it.
- A link stops when the owner no longer owns the horse.
- **Stop their links** on the owner's page stops all their links (a sale, a lost phone). The next update has a new link.
- The page shows only updates that were sent, and only their photos. It sends `Referrer-Policy: no-referrer`, `Cache-Control: private, no-store` and `X-Robots-Tag: noindex`.
- A link that stopped shows "This link has stopped working".

## 6. Who can do what

The Owners feature controls it. There is no new feature key.

| Access on Owners | Can |
| --- | --- |
| View | See Ready to send and Races |
| Full | Draft, edit, send, skip, share, add race entries, stop links |

## 7. Personal data

- `OwnerUpdate.sent_to` keeps who each update went to: the owner, their name and the address.
- The owner's data export has `owner_updates.csv`.
- Erase and anonymise delete the owner's links and take the address out of `sent_to` (`owner_updates/privacy.py`).
- Emails already sent are not reached (docs/DATA_RETENTION.md).

## 8. Settings

| Setting | Default | What it does |
| --- | --- | --- |
| `OWNER_UPDATES_ENABLED` | False | The switch. Off: the pages are 404, the menu link is gone, the jobs do nothing. |
| `OWNER_UPDATES_LARGE_COST` | 250 | A charge at or above this (£) holds the draft. |
| `OWNER_UPDATES_QUIET_START` | 21 | Quiet hours start (hour, local time). |
| `OWNER_UPDATES_QUIET_END` | 7 | Quiet hours end. |
| `OWNER_UPDATES_LINK_DAYS` | 90 | How long a link works. |
| `OWNER_UPDATES_STALE_DAYS` | 14 | The dashboard lists horses with no update for this many days. |

## 9. Not built

- Recording a voice note in the page. The phone's file picker records one (`accept="audio/*"`), so no new script was needed. The app's script budget is nearly full.
- Push or SMS to owners. Email and the phone's share sheet only.
- Entries from the racing calendar (Weatherbys). The yard types the entry.
