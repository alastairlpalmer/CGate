# Browser tests

These tests use the app as a person does. A real browser (Chromium) opens
the real app, at the size of a phone (iPhone 13) and at the size of a
computer (1440 x 900). It taps, types, takes photos from files, and reads
the screen.

`python manage.py test` is the main test suite: it is fast and it checks
the rules. The browser tests find the faults that it cannot see: a button
below another part, a sheet that is too wide for a phone, a script that
does not run, a save that the screen does not show.

CI runs them on each pull request (the **Browser tests** job in
`.github/workflows/ci.yml`).

## Run them

From the folder of `manage.py`, with the Python that has the app's
packages:

```bash
cd horse_management
(cd e2e && npm ci && npx playwright install chromium)   # one time
python e2e/run.py
```

The run takes about 5 minutes. It makes its own database in a temporary
folder. It does not use the database, the file store, the email service or
the task queue of your settings: `run.py` gives each of those settings its
own safe value, and a value in the environment wins over a `.env` file.

```bash
python e2e/run.py visit_photos          # one test
python e2e/run.py --list                # the names of the tests
python e2e/run.py --out /tmp/e2e        # keep the logs and screenshots there
python e2e/run.py --jobs 1              # one lane at a time (a slow computer)
```

The last line gives the result, for example `642 of 642 checks passed`.
The exit code is 0 only when each check passed, no test stopped early, and
the app gave no answer of 500.

## The tests

| Test | What it does | Checks |
|---|---|---|
| `injury_flow` | Records an injury with photos and a vet visit, opens it, adds photos for a later day, and gives a file that is not a photo. | 76 |
| `injury_more` | Who sees an injury (three roles), the Training part, the other ways to the form, a browser with no script, the Photos card, Edit and Resolved. | 88 |
| `injury_tile` | The Injury tile on a horse with no note, and the pointer on the vet visit form. | 26 |
| `record_tiles` | The Record tiles in their groups. | 25 |
| `phone_screens` | The screens where a test on a real phone found faults: the tabs of the Health page, the quick view of a horse, the vet visit sheet. | 88 |
| `injury_edge` | A fault from the server, three taps on Save, ten photos, a 13 MB file, no signal, an ended sign-in. | 38 |
| `visit_injury_link` | A vet visit that is for an injury, and the injury that shows its vet visits. | 60 |
| `visit_vaccinations` | The vaccinations that the vet gave at a vet visit. A tap ticks its own row, and the message of a fault is in view. | 48 |
| `worming_egg_count` | A worming treatment that is for an egg count. | 40 |
| `visit_photos` | Photos on a vet visit: the form, the Timeline, the lists, the Photos card, the injury. | 134 |
| `push_settings` | The profile's Notifications tab: turn notifications on and off for a device, send a test, the choices per topic, the summary hour and quiet hours, sign-out. The browser's push parts are a stand-in, and the app sends nothing (`WEB_PUSH_DRY_RUN`). | 82 |
| `locations_filters` | The Locations page: the top bar, All sites (the map moves to the site of a row), the Fields, Barns, All filter in the list, in Cards and on the phone, the site menu and Usage. Map tiles are a stand-in. | 24 |
| `horse_popup` | A horse's record in the pop-up over the Locations page: the title, the foot, the address does not change, the arrows and the → key through three horses, Close, an action in the same sheet, Back on a phone. It puts three horses in a field of its own on the map. | 45 |
| `invoice_livery_banner` | The invoice list's Livery check warning and the count on its button, which load after the list. | 4 |
| `departure` | A departure from the page of a horse: the form does not cover the name, the stay or the pedigree, and the horse goes off the Needs action list at once. | 20 |
| `arrival_dates` | A new arrival with a leaving date before the arrival: the reason is in view at the top and beside the box, "Tomorrow" is off for the arrival, and the corrected form saves. It adds two horses. | 16 |
| `bulk_owner` | Change Owner in the bar for ticked horses: a horse with two owners is not ticked, a refusal keeps the ticks and the new owner, and the ticked horses have the new owner after the save. | 10 |
| `month_end` | The question before many invoices are sent or marked paid, a payment that is made void, the statement of an owner. | 16 |
| `bulk_invoices` | Bulk invoices: the list and its ticks, other dates for one client, "Already billed until", the drafts, and the check of each draft up to the button that sends the checked ones. | 22 |
| `owner_filters` | The Filter menu in the bar of the owner table: two groups together with the menu open, the short address, Back, a filter that matches nobody, Clear. Select sets "Invoice from" for two owners. It adds one owner and two businesses. | 32 |
| `weak_signal` | Yard staff add a note and a photo. The preview of a horse with no signal has Try again. A save that fails says so, and to close the form keeps the entries. | 43 |
| `training_day` | A trainer records the work of a long lot. Done, Undo done and Did not work keep the horse where it is on the screen, and Up on the Lots tab does too. A picker with no tick stays open. | 36 |

Each test runs its steps one time at phone size and one time at computer
size.

## How a run works

1. **The data.** `run.py` makes a new SQLite database and runs the
   migrations. Then it runs the three seeds of `tools/qa`
   (`seed_qa.py`, `mobile_seed.py`, `phone_yard_seed.py`) and
   `e2e/seed.py`. The tests name horses by their number, and `seed.py`
   lists which test has which horses. **A change to a seed can move the
   numbers and break the tests.**
2. **The files to upload.** `make_assets.py` makes them: photos of
   different sizes, a 7 MB photo, a 13 MB PNG, and a text file with the
   name of a photo. They are not in the repository.
3. **The lanes.** The tests are in three lanes (`LANES` in `run.py`). Each
   lane gets its own copy of the database and its own running app, on a
   free port. The tests of a lane run in order, and the lanes run at the
   same time. `injury_more` reads the injuries that `injury_flow` made,
   so the two are in one lane, in that order (`NEEDS`).
4. **The result.** A test prints `PASS` or `FAIL` for each check. `run.py`
   counts them, and it reads the log of the app for an answer of 500.

In CI, a lane that fails runs one more time on a new database
(`--retries 1`). A test that fails and then passes is reported as
`NOT STABLE`: the job passes, and the test needs a correction.

## When a test fails

- The output gives each failed check: its name, and what the test found.
- The folder of the run has `logs/<test>.log`, `shots/` (the screenshots
  that the test took on its way), and `lane-<name>/server.log` (the log
  of the app, with the traceback of an error). In CI, these are in the
  **browser-tests** artifact of the job.
- Run that one test: `python e2e/run.py <test> --out /tmp/e2e`.
- To see the browser, change `chromium.launch()` in `lib.js` to
  `chromium.launch({ headless: false, slowMo: 200 })` for the run.

A test fails for one of three reasons. The app has a fault: correct the
app. The app changed on purpose (new words on a button, a new step):
change the test in the same pull request. The test waits for a fixed time
and the computer was slow: change the wait to a wait for the thing itself
(`waitForSelector`, `waitForFunction`).

## Add a test

1. Copy a short test, for example `tests/worming_egg_count.js`.
2. Give it horses that no other test in its lane uses. Add them to the
   table in `seed.py`, and prepare them there.
3. Use `check(name, ok, detail)` for each thing that must be true. End
   with `process.exit(summary() ? 1 : 0)`.
4. Add the name to a lane in `run.py`, and a row to the table above.

`lib.js` has the shared parts: `open(kind)` gives a browser that is
signed in, `db(code)` asks the database of the run with a line of Python,
`A` is the folder of the files to upload, and `OUT` is the folder for
screenshots.

## What these tests do not do

- They use Chromium. They do not prove Safari on an iPhone: the tests on
  real phones are section 8 of `docs/MOBILE_APP_PLAN.md`.
- They use SQLite and the development server, with `DEBUG=True`.
- They cover the health records of November and December 2026 (injuries,
  vet visits, vaccinations, egg counts, photos). The other parts of the
  app have the one-off scripts of `tools/qa`, which CI does not run.
