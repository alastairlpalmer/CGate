# Owner updates

Status: built (December 2026). Off until a yard sets `OWNER_UPDATES_ENABLED=True`.

The app writes a draft update about each horse for its owners. The yard and the office read the draft, add their own word, plans and photos, and send it. The trainer does not write updates from nothing.

Owner updates live inside **Office > Owners**. There is no menu link of their own (December 2026). Two icons at the top of the Owners page switch between the list of owners and the yard-wide **Updates** view. The count on the Updates icon is the number of updates that wait.

Code: `horse_management/owner_updates/`.

## 1. The parts

| Part | Where | What it does |
| --- | --- | --- |
| The Owners switch | The icons beside "Owners" | People icon: the list of owners. Envelope icon: the Updates view (By owner, Quick update, Races) with the number that wait. |
| By owner | Owners > Updates icon | Each owner, with their horses beneath and what each horse's update needs. Pick an owner: their workspace opens on the right (section 4a). Yard news is at the top, on its own. **Send all ready** sends every update that is ready. |
| The workspace | The right-hand pane of By owner (a sheet on a phone) | One owner: a note to them, each of their horses with its update, changed in place, photos sent the moment they are picked, their email to look at, and **Send**. |
| The edit pop-up | "Add your word" on a draft in an owner's panel | The yard's own word, plans (for example "aim for Newbury in March"), photos and a voice note. **Save** or **Save and send**. |
| Quick update | Updates > Quick update, or Record > Owner update on a horse | One message for one horse, for many horses, or for every owner (yard news). **Send now** or **Save as a draft**. Made for a phone. |
| Races | Updates > Races, or Record > Race entry on a horse | Race entries and results. Each change of status starts a draft. |
| The owner's page | The link in each email (`/o/<key>/`) | The horse's sent updates, photos and voice notes. No password. |
| Updates in each owner | The owner's panel and page | What waits to go to this owner, **+ Note**, **Send N now**, **Draft this week's**, and the last updates they got. |
| Preferences and notes | The owner's Contact section, **Edit preferences** | How the owner likes to hear from the yard, and notes about them. Only the yard sees these. |
| Show owner updates | The owner's **Edit** form | On or off, for each owner. Off hides the Updates section on their page and in their panel. Drafts and emails do not change: the Updates view still has them. |
| Update links | The Updates section of the owner's page in the app (in **More** when the section is off) | How many links work, when one was last opened, and **Stop their links**. |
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

## 3. What an update is about

| Kind | Who gets it | Made from |
| --- | --- | --- |
| A horse's update (weekly, quick, race) | Every owner of the horse | The weekly draft, Quick update, Races |
| A note to one owner | That owner only | **+ Note** in the owner's panel or page |
| Yard news | Every owner with a horse on the yard, once each | Quick update > "Every owner (yard news)" |

- **One quick update for many horses** makes one update for each horse. They share a batch. An owner of two of these horses gets one section in the email ("Ace and Dove: news from the yard"), not two.
- **The email order:** notes first, then yard news, then each horse.
- **Notes and yard news have no photos.** They can have plans and a voice note. Use a horse's update for photos.
- **One note waits at a time.** **+ Note** opens the note that waits, if there is one. It goes with the owner's next email, or now with **Save and send**.

## 4. In each owner

The Updates section is in the owner's panel (Owners page, right side) and on the owner's page.

- It lists what waits to go to this owner: a note to them and their horses' updates. Click one to add your word.
- **Send N now** sends the ones that are ready. A horse's update also goes to the horse's co-owners. Yard news is not sent from here: it goes to every owner, so send it from the Updates view.
- **Draft this week's** drafts the weekly update for each of this owner's horses on the yard now.
- **Last sent to them** shows the last updates this owner got, notes and yard news included.
- After a send or a draft, the Owners page loads again with the same owner's panel open.

## 4a. By owner: the workspace

The Updates view lists owners, not drafts (December 2026). Each owner has their horses beneath. A horse with two owners is under each owner. It has one update: a change under one owner shows under the other, and each owner gets it in their own email.

**The list (left)**

- Each horse shows what its update needs: **Needs your word**, **Ready**, **Started** (no words yet), **Goes at 07:00** (quiet hours), **No news since 3 Nov** (nothing for 14 days or more), or **Sent 3 Dec**.
- The owners that need something come first: a word, then ready, then started, then no news. Then the rest, A to Z.
- Filters: **To do** (the first view), **Needs your word**, **Ready**, **No news**, **All**. Each shows its number.
- The list keeps itself up to date after each change on the right.

**The workspace (right)**

From a wide screen the first owner opens by itself, so the right-hand side is not empty. Click an owner to open them. Click a horse under an owner to open the owner at that horse.

1. **Who.** The owner's name, how they like to hear from the yard (Email, WhatsApp, a call, a text), the address the email goes to, and the yard's notes about them. "No email that works" shows in red.
2. **A note to them.** **+ Note** opens a box in place. Only this owner gets it, in this email.
3. **Each horse.** Its badge, "Also goes to" its other owners, and when the last update went. Then its update, as the owner will read it.
   - **Add your word** (or **Add a word, plans, photos**) opens the update in place. No pop-up. The cursor is in the word box.
   - **Start update** shows when the horse has no update waiting. It makes this week's update from the records, or an empty one when this week's went already, and opens it.
   - **Skip** takes the update out. Its owners do not get it.
4. **Photos.** In the open update:
   - Tick or untick the horse's photos of the last 60 days. Injury and vet photos are not ticked for you.
   - **Take photo** opens the camera. **From gallery** opens the phone's photos (more than one at a time).
   - Each photo shows at once and is sent the moment it is picked. On a phone it is made smaller first (about 500 KB). It goes on the horse's photos and is ticked on the update. **Save** waits until the photos have gone.
   - 6 photos at most for each update. Up to 3 show in the email; the rest are on the owner's page.
   - A photo that did not go shows "Not sent" with an ×. Pick it again.
5. **Save.** The update closes and shows as the owner will read it, with "Saved". The badge, the number on **Send** and the list on the left change at once.
6. **Their email.** The tab, or **Look at the email**, shows the email that goes if you send now: the subject, each section and the photos. It makes no links for the owner. The links in it go nowhere.
7. **Send.** **Send <owner>'s email (N)** sends their note and their horses' updates that are ready, in one email. A horse's update also goes to its other owners, each in their own email. Then the workspace goes on to the next owner in the list.
8. **No email.** For an owner with no email that works, each ready update has **Share from phone** and **I shared it**. **Send** is off.

With no JavaScript, each owner's link opens their workspace as a page, and **Add your word** opens the edit page.

## 5. The weekly draft

On Friday at 06:10 the app drafts an update for each horse on the yard. It covers the 7 days that end yesterday. It reads:

- work done (when Training is on)
- moves to a new location
- the farrier, vaccinations and worming
- vet visits and new conditions (these hold the draft, see section 2, rule 2)
- large costs (these hold the draft, but the amount is not in the text)
- photos of the week, but not injury or vet photos

**Draft this week's updates now** on Updates (when nothing is to do) does the same at any time. **Start update** on a horse in the workspace does it for one horse. It is safe to run twice: a horse gets one weekly update for each week.

## 6. Race news

A new race entry, or a change of status, starts a draft. Two changes before a send make one draft, not two.

| Status | The draft says | Needs a word |
| --- | --- | --- |
| Entered | "X is entered for the Y at Newbury on 14 March (2m 4f)." | No |
| Declared | "X is declared to run in ... ridden by Z." | No |
| Non-runner | "X will not run in ..." | Yes: say why |
| Ran | "X finished 2nd of 12 in ..." | No |

## 7. The owner's page and its link

- Each owner has their own link to each horse. The yard can stop one owner's link and keep the others.
- A link works for `OWNER_UPDATES_LINK_DAYS` (default 90) after the last update that carried it.
- A link stops when the owner no longer owns the horse.
- **Stop their links** on the owner's page stops all their links (a sale, a lost phone). The next update has a new link.
- The page shows only updates that were sent, and only their photos. It also shows the notes and yard news that went to this owner. It sends `Referrer-Policy: no-referrer`, `Cache-Control: private, no-store` and `X-Robots-Tag: noindex`.
- A link that stopped shows "This link has stopped working".

## 8. Who can do what

The Owners feature controls it. There is no new feature key.

| Access on Owners | Can |
| --- | --- |
| View | See the Updates view, each owner's workspace and their email, Races and each owner's Updates section |
| Full | Draft, start, edit, add photos, send, skip, share, add race entries, write notes, edit preferences and notes, stop links |

## 9. Personal data

- `OwnerUpdate.sent_to` keeps who each update went to: the owner, their name and the address.
- The owner's data export has `owner_updates.csv`.
- Erase and anonymise delete the owner's links and the notes to them, and take the address out of `sent_to` (`owner_updates/privacy.py`).
- The export includes notes to the owner and the yard news they got.
- Emails already sent are not reached (docs/DATA_RETENTION.md).

## 10. Settings

| Setting | Default | What it does |
| --- | --- | --- |
| `OWNER_UPDATES_ENABLED` | False | The switch. Off: the pages are 404, the Owners switch and each owner's Updates section are gone, the jobs do nothing. Preferences and notes stay. |
| `OWNER_UPDATES_LARGE_COST` | 250 | A charge at or above this (£) holds the draft. |
| `OWNER_UPDATES_QUIET_START` | 21 | Quiet hours start (hour, local time). |
| `OWNER_UPDATES_QUIET_END` | 7 | Quiet hours end. |
| `OWNER_UPDATES_LINK_DAYS` | 90 | How long a link works. |
| `OWNER_UPDATES_STALE_DAYS` | 14 | The dashboard lists horses with no update for this many days. |

## 11. Not built

- Recording a voice note in the page. The phone's file picker records one (`accept="audio/*"`), so no new script was needed. The app's script budget is nearly full.
- Push or SMS to owners. Email and the phone's share sheet only.
- Entries from the racing calendar (Weatherbys). The yard types the entry.
