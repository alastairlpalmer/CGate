# One-off QA scripts

Throwaway scripts written to check a specific change by driving the app or
the ORM directly. They are **not** part of the application and nothing
imports them.

They live here rather than beside the Django apps for two reasons:

* They read as production code when they sit in the package root. A
  reviewer has to open each one to find out it is scratch work.
* Several write to hard-coded paths under `/tmp` and take screenshots.
  Keeping them out of the package makes it obvious they never run on a
  server.

The real test suite is `python manage.py test`. Prefer adding a test there
over adding a script here.

The browser tests that CI runs are not here: they are in `e2e/` (see
`e2e/README.md`). They use three seeds from this folder for their data:
`seed_qa.py`, `mobile_seed.py` and `phone_yard_seed.py`. Those tests name
horses by their number, so a change to one of the three seeds can break
them. Run `python e2e/run.py` after such a change.

The QA reports under `docs/` cite several of these by bare filename (for
example "`verify_final.py` TEST H"). Those reports are a record of what was
checked at the time; the scripts they name are the ones in this directory.

## The farrier phone check

`farrier_seed.py` and `farrier_phone_qa.js` are kept on purpose: they are
step 7 of `docs/FARRIER_PAGE_PLAN.md` and can be run again after a change
to the farrier page. Run them against a throwaway database:

```bash
export DATABASE_URL=sqlite:////tmp/farrier-qa.sqlite3 DEBUG=True QA_NO_TOOLBAR=1 MFA_REQUIRED_FOR_ADMINS=False AXES_ENABLED=False
python manage.py migrate
python manage.py shell < tools/qa/farrier_seed.py
python manage.py runserver 127.0.0.1:8765
node tools/qa/farrier_phone_qa.js http://127.0.0.1:8765 /tmp/farrier-qa
```

The report lists, per phone and screen, overflow and tap targets under
44 px. Screenshots go in the same folder.

## The phone review

`phone_yard_seed.py` and `phone_review.js` are kept on purpose: they are
the check for each phase of `docs/MOBILE_APP_PLAN.md`. Run them against a
throwaway database, with the features on that the phone shows:

```bash
export DATABASE_URL=sqlite:////tmp/phone-qa.sqlite3 DEBUG=True QA_NO_TOOLBAR=1 MFA_REQUIRED_FOR_ADMINS=False AXES_ENABLED=False
export TRAINING_ENABLED=True LOCATION_MAPS_ENABLED=True
python manage.py migrate
python manage.py shell < tools/qa/seed_qa.py
python manage.py shell < tools/qa/mobile_seed.py
python manage.py shell < tools/qa/phone_yard_seed.py
python manage.py runserver 127.0.0.1:8765 --noreload
mkdir -p /tmp/phone-qa && node tools/qa/phone_review.js http://127.0.0.1:8765 /tmp/phone-qa
```

Part 1 prints one line for each page: its height in screens, the fixed
bars, the share of text that is 12 px or smaller, and the size of the
HTML. Part 2 prints PASS or FAIL for the behaviour items of the plan (a
tap with no signal, a save with no signal, an ended sign-in, the Back
button, page copies after sign-out, the download for one tap).
Screenshots go in the same folder. It is Chromium, not a phone: the test
on real phones is section 8 of the plan.

## The C-vet offline check

`cvet_offline_qa.js` is kept on purpose: it is the browser check of the
C-vet app (`docs/C_VET_PLAN.md`, sections 7 to 7c). It uses the
farrier seed above for its horses, and `cvet_seed.py` for the practice
and the vet login. Start the server with the test page on, and store the
test's files somewhere throwaway:

```bash
python manage.py shell < tools/qa/cvet_seed.py
export CVET_ENABLED=True MEDIA_ROOT=/tmp/cvet-qa-media
python manage.py runserver 127.0.0.1:8765
node tools/qa/cvet_offline_qa.js http://127.0.0.1:8765 /tmp/cvet-qa
```

It runs a day of visits with no network: it opens the client, treats one
horse (items from the item list, a changed price, a note, a recheck, a
photo, a voice recording), adds one item to three horses at once, makes a
new client and its horse, reads both visits folded and unfolded, and
finishes them. With the network back, it reads a sent visit: the words
of its note, its recording and its photo.
Then it brings the network back, loses the reply to one upload on
purpose, reads the records back, adds a price and signs out. It prints
what the server must then hold. It is Chromium, not an iPhone: the test
on the real phone is section 8 of the plan.

`cvet_desktop_qa.js` is the same app on a wide screen (section 7h of the
plan). Run it after the offline check, on the same server:

```bash
node tools/qa/cvet_desktop_qa.js http://127.0.0.1:8765 /tmp/cvet-qa
```

The run above is in test mode, as a new server is: a test bill is made and
nothing goes into the yard's records. To check the real path, set
`CVET_TEST_MODE=False` for the server and for the script, on a fresh
throwaway database. The script then prints the yard records to look for:
vaccination records, a vet visit record, charges and a cost.

## The pictures in the app's manifest

`app_shots_seed.py` and `app_shots.js` are kept on purpose: they make the
three pictures that `static/manifest.json` names
(`docs/MOBILE_APP_PLAN.md`, item D3). Android shows them when it offers
to install the app. The seed is a small yard with made-up names, so no
real horse or owner is in a picture. Run them again after a change to the
dashboard, the horse list or a horse page on a phone. The steps are at
the top of `app_shots_seed.py`.

`tools/make_start_images.py` draws the pictures an iPhone shows while
the installed app starts (`static/start/`). Run it again when the icon
changes or a new screen size is added to `core/start_images.py`.
