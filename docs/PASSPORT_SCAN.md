# Passport scan on Add horse

**Goal:** Take a photo of a horse passport and get a filled Add horse form.

**Status:** built (December 2026). It is off until two things are done:

1. Set `GROQ_API_KEY` on the Railway **Web** service. The key comes from
   console.groq.com. Switch on **Zero Data Retention** there first (Settings,
   Data Controls). To use Claude, set `ANTHROPIC_API_KEY` instead (see "Groq or
   Claude").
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
| Sire, dam | Sire name, Dam, with their suffix. The save also puts them in the pedigree. A name that is on file already needs a person: a message says so, and the pedigree form starts from it |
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
  a chip that is not 15 digits (with Groq: every chip), a UELN that is not 15 characters, a date that
  cannot be right, and each value that the model was not sure of.
- **The form's own checks stay.** A chip or UELN that is on another horse shows
  under its box, as when it is typed.

## How it works

- `static/js/passport_scan.js` makes the photo smaller on the phone, sends it,
  and fills the form.
- `core.views.horses.horse_passport_scan` checks the file, the yard's switch and
  the daily limit. It needs full access to Horses.
- `core/passport_scan.py` turns the photo upright, removes its place (GPS) and
  sends it to Groq or Claude with a fixed answer format. `form_values()` turns
  the answer into form values.
- The app logs the number of tokens for each scan. It does not log the details.

## Settings

| Variable | Default | What it does |
|---|---|---|
| `GROQ_API_KEY` | empty | Groq reads the photos |
| `ANTHROPIC_API_KEY` | empty | Claude reads the photos, when there is no Groq key |
| `PASSPORT_SCAN_MODEL` | empty | Empty: `qwen/qwen3.8-27b` with Groq, `claude-opus-5-6` with Claude |
| `PASSPORT_SCAN_TIMEOUT` | 45 | Seconds for one try (Groq 1 try, Claude 2 at most) |
| `PASSPORT_SCAN_DAILY_LIMIT` | 200 | Photos for one yard in 24 hours |

With both keys empty, no yard sees the scan.

## Groq or Claude

The key decides. The scan card, Settings and the privacy policy show the name
of the company in use, so a change of key needs no change of text.

| | Groq (owner's choice, 26 December 2026) | Claude |
|---|---|---|
| Cost | Free plan | A few pence for each photo (estimate) |
| Limit | For all yards together: 100 photos a day, 10 requests and 8,000 tokens a minute. In practice about 1 photo a minute | The spend limit that you set |
| Model | `qwen/qwen3.8-27b`, a **preview** model: Groq says not to use these in production, and can remove one at short notice | `claude-opus-5-6` |
| Data | In the USA. Not used for training. Up to 30 days in some cases, or none with Zero Data Retention | In the USA. Not used for training. Up to 30 days |

- Groq's agreement leaves "preview" services out of its data processing
  addendum. It does not say if that includes preview models. Ask Groq before
  customers use the scan.
- If Groq removes the model, the scan says that it is not set up, and the log
  has the reason. Set `PASSPORT_SCAN_MODEL` to a new one that reads pictures
  and has strict structured outputs, or change to Claude.
- Limits and terms were read on 26 December 2026: console.groq.com/docs
  (`vision`, `rate-limits`, `models`, `your-data`, `legal/services-agreement`).

## Before you tell customers about it

Test it with 20 to 30 real passports, with the correct values written down:
Weatherbys, other issuers, old handwritten ones, and Argentine papers. Count
the correct values for each box.
