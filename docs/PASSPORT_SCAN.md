# Passport scan on Add horse

**Goal:** Take a photo of a horse passport and get a filled Add horse form.

**Status:** built (December 2026). It is off until two things are done:

1. Set `ANTHROPIC_API_KEY` on the Railway **Web** service. The key comes from
   the Claude Console (platform.claude.com). Set a monthly spend limit there.
2. In each yard: **Settings → Business → Read passports from a photo**.

## What the person does

1. Opens **Add horse**.
2. Takes a photo of the page with the name and the microchip, or chooses a
   picture.
3. Waits while the page is read.
4. Looks at the boxes marked **Check**, and compares the rest with the picture.
5. Scans another page if the passport has the details on two pages.
6. Saves. The pictures become **Passport** documents of the horse.

Nothing is saved before step 6.

## What goes where

| On the passport | In the form |
|---|---|
| Name, "COPPER RIDGE (GB)" | Registered name, and Horse name (the yard can change it) |
| Country of birth, or the suffix of the name | Country (suffix) |
| Sire, dam | Sire name, Dam, with their suffix |
| Sex, with a stamp or a written change | Sex: the changed one. **Check** says what was printed |
| Date of birth, or a year only | Foaling date, or the year box |
| Colour | Colour. **Check** when the words differ, for example "Dark Bay" |
| Unique Life Number | UELN |
| Microchip number | Microchip |
| Issuing authority | Passport issuer |
| Head, limbs, body and marks | Markings, one line for each part |
| Passport number, breed, breeder | The same boxes, only when the page has them |

## Rules

- **Empty, not guessed.** The model gives an empty value for a detail that it
  cannot read. The app gives no value that breaks a rule of
  `core/identity.py` without a **Check** line.
- **A person's typing wins.** The scan fills empty boxes only. A different
  value shows below the box with **Use it**.
- **Check lines** come for: a changed sex, a colt or filly of 5 years or more,
  a chip that is not 15 digits, a UELN that is not 15 characters, a date that
  cannot be right, and each value that the model was not sure of.
- **The form's own checks stay.** A chip or UELN that is on another horse shows
  under its box, as when it is typed.

## How it works

- `static/js/passport_scan.js` makes the photo smaller on the phone, sends it,
  and fills the form.
- `core.views.horses.horse_passport_scan` checks the file, the yard's switch and
  the daily limit. It needs full access to Horses.
- `core/passport_scan.py` turns the photo upright, removes its place (GPS) and
  sends it to the Claude API with a fixed answer format. `form_values()` turns
  the answer into form values.
- The app logs the number of tokens for each scan. It does not log the details.

## Settings

| Variable | Default | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | empty | Empty: no yard sees the scan |
| `PASSPORT_SCAN_MODEL` | `claude-opus-5-6` | The model |
| `PASSPORT_SCAN_TIMEOUT` | 45 | Seconds for one try (2 tries at most) |
| `PASSPORT_SCAN_DAILY_LIMIT` | 200 | Photos for one yard in 24 hours |

## Cost and data

- Each photo costs a few pence (an estimate: up to about 5,000 tokens in for
  the photo at $4 a million, and 1,000 to 2,500 out at $20 a million). The log
  gives the real number.
- The photo goes to Anthropic, which can keep it for up to 30 days and does not
  train on it. The privacy policy and `DATA_RETENTION.md` say so.

## Before you tell customers about it

Test it with 20 to 30 real passports, with the correct values written down:
Weatherbys, other issuers, old handwritten ones, and Argentine papers. Count
the correct values for each box.
