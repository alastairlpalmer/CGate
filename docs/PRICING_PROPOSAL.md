# Pricing proposal: one price for each size of yard

Status: **live on the site:** Basic, Pro and the Accountancy add-on, a
price for each horse, chosen on 16 December 2026 (section 9). The three
tiers (section 8) were live from 9 to 16 December 2026. Option A
(section 7) was live from 8 to 9 December 2026.

## 1. The idea

- Every yard gets every feature.
- The price depends only on the size of the yard: a band of horses.
- Small yards pay little. A yard knows its price at once.

This replaces Core (£5 per horse) and Pro (£7 per horse), the add-ons and
the sign-up offer.

## 2. What Prism does (prism.horse/pricing, read on 8 December 2026)

| Band | Horses | Price (A$) | About £ (at £0.49 for A$1) |
|---|---|---|---|
| Starter | 1–14 | from A$30 a month | £15 |
| Light | 15–49 | from A$90 a month | £44 |
| Premium | 50–99 | from A$125 a month | £61 |
| Ultimate | 100+ | from A$150 a month | £74 |

Important facts:

- **Prism charges per module**, not for all features. Each price is "per
  month / per module". The modules are: stable management, finance,
  website, communications, HR, agistment and farm, and breeding.
- A yard that needs records and invoices needs at least 2 modules
  (stable or agistment, and finance): about £29, £88, £122 or £147 a month.
- The prices do not include set-up and onboarding fees.
- The page does not say if GST is included.
- Free trial: 14 days.
- The exchange rate is an assumption. Check it on the day.

So your idea (all features, one price per band) is simpler than Prism.

## 3. Two options

The same bands for both. Prices are per month, plus VAT.

| Band | Horses | Option A (recommended) | Option B (higher) |
|---|---|---|---|
| Small | up to 15 | **£39** | £49 |
| Medium | 16–40 | **£99** | £139 |
| Large | 41–80 | **£179** | £259 |
| Very large | 81–150 | **£279** | £429 |
| More than 150 | | We agree a price with you | We agree a price with you |

Why these bands: most UK livery yards have 5 to 40 horses. Racing and
stud yards often have 50 to 150.

### What a yard pays, a month

| Horses | Core now | Pro now | Option A | Option B | Prism, 2 modules |
|---|---|---|---|---|---|
| 5 | £25 | £35 | £39 | £49 | about £29 + set-up |
| 10 | £50 | £70 | £39 | £49 | about £29 + set-up |
| 15 | £75 | £105 | £39 | £49 | about £88 + set-up |
| 20 | £100 | £140 | £99 | £139 | about £88 + set-up |
| 30 | £150 | £210 | £99 | £139 | about £88 + set-up |
| 40 | £200 | £280 | £99 | £139 | about £88 + set-up |
| 60 | £300 | £420 | £179 | £259 | about £122 + set-up |
| 80 | £400 | £560 | £179 | £259 | about £122 + set-up |
| 120 | £600 | £840 | £279 | £429 | about £147 + set-up |

- **Option A:** a yard with 6 or more horses pays less than Pro today, and gets everything
  in Pro. A yard with 8 to 15 horses, or 20 or more, also pays less than
  Core today. A yard with 16 to 19 pays a little more than Core. It is
  close to Prism with 2 modules, and set-up is included.
- **Option B:** about the same as Core today at the middle of each band,
  but with every feature. Less income is lost. It is less attractive
  against Prism.

A small yard pays more than Core today: fewer than 8 horses in Option A,
fewer than 10 in Option B. If small private yards are important, add a
band "up to 5 horses, £19".

## 4. The terms

- **Every feature, for every yard:** horses, health, feed, fields and the
  map, owners, invoices, extras, Xero, staff and the rota. Training and
  Breeding too, when they are out.
- **No charge per staff login.** The price is for the yard.
- **How we count horses:** the horses on the yard on the 1st of each
  month. If you are over your band for 2 months in a row, you move up. If
  you go under it, you move down the next month.
- **Set-up and the move of your data: included.** (Prism charges for this.)
- **Free trial: 30 days.** (Prism: 14 days.)
- **No contract:** month by month, 1 month's notice. As now.
- **Pay for a year:** 2 months free (you pay for 10). Optional.
- **The sign-up offer (25% off for 6 months):** stop it. It makes the
  price harder to read.
- **Build partners:** no price offer any more, because Training and
  Breeding are included. A build partner gets them first and helps shape
  them.

## 5. What changes on the site, after you choose

1. Pricing page: 4 band cards, one list of every feature, and a "How many
   horses?" choice that shows your price. No plan table and no add-ons.
2. `marketing/content.py`: bands in place of `PLANS`, `ADDONS` and the
   offer. The quote that goes from the pricing page to Contact.
3. Pricing questions (FAQ) and their search data (JSON-LD offers).
4. Home, the feature pages and the guides: no "Pro" tags, and no "Core is
   £5 and Pro is £7".
5. The share picture for Pricing.
6. `docs/MARKETING_LISTINGS.md` (Capterra, G2) and the facts in
   `docs/AI_SEARCH_PLAN.md`.
7. IndexNow, after the deploy.

About 1 day of work, with tests.

## 6. Decisions for you

1. Option A, Option B, or your own prices?
2. Are the bands (15, 40, 80, 150) right?
3. A band "up to 5 horses, £19": yes or no?
4. 2 months free for paying a year: yes or no?
5. Stop the 25% sign-up offer: yes or no?
6. Do any yards pay you now? If yes, do they move to the band price, or
   keep their price until a date you choose?

## 7. The choice (8 December 2026)

1. **Option A:** £39, £99, £179 and £279 a month, plus VAT.
2. **The bands:** up to 15, 16 to 40, 41 to 80 and 81 to 150 horses. Above
   150, we agree a price.
3. **No band "up to 5 horses".** Four bands are simpler, and £39 is low.
4. **Pay for a year:** 2 months free.
5. **The 25% sign-up offer:** stopped.
6. **Yards that pay now:** they move to the band price if it is lower. If
   it is higher, they keep their price for 12 months. (No site change.)

On the site: `marketing/content.py` (`BANDS`, `quote`, `PRICING_FAQ`), the
Pricing page, the Contact quote, Home, the search pages and guides, and the
Pricing share picture. The contact topic "offer" is now "Start a free
trial".

## 8. Three tiers (9 December 2026)

The four bands were changed to three tiers, simpler to read:

| Tier | Horses | A month | A year (2 months free) |
|---|---|---|---|
| Small yard | up to 30 | £39 | £390 |
| Medium yard | 31 to 99 | £149 | £1,490 |
| Large yard | 100 or more | £279 | £2,790 |

Prices plus VAT. Every tier has every feature. The Large tier has no top
limit, so there is no "we agree a price" any more. The Pricing page has no
slider: it shows each feature as a tag, then the three tiers, each with a
"Start a free trial" button (Contact gets `band=small`, `medium` or `large`).


## 9. Basic, Pro and the Accountancy add-on (16 December 2026)

The three tiers by yard size were changed to two plans with a price for
each horse, and an add-on for our finance service. The layout follows the
Plans section of the partner's site (equitab.netlify.app).

| Plan | Price | What it is for |
|---|---|---|
| Basic | £1.25 per horse a month | Run the yard: horses, health, feed, fields, owners, staff and the rota |
| Pro | £1.75 per horse a month | Everything in Basic, and the office: invoices, extras, co-owner shares, costs, Xero, owner updates. Payment portal, Training and Breeding when they are out |
| Accountancy add-on | £350 a month up to 20 horses, £500 for 21 to 50, £650 for more than 50 | Our team: bookkeeping and payroll, payment chasing, VAT returns and management accounts, year-end accounts and tax, advice |

Prices plus VAT.

- **No minimum charge.** We count the horses on the 1st of each month.
- **On Basic and Pro:** a free 2-month trial, in-person onboarding and
  set-up, data moved in, ongoing support, no charge for each member of
  staff, month by month with 1 month's notice.
- **Pay for a year (2 months free):** taken off the page. Ask if it
  should come back.
- **The split of features between Basic and Pro** is a first version, to
  check (`marketing/content.py`, `PLANS` and `COMPARE`).

On the site: `marketing/content.py` (`PLANS`, `ACCOUNTANCY`, `COMPARE`,
`INCLUDED`, `quote`, `PRICING_FAQ`, the search pages' prices), the
Pricing page, the Contact box (`plan=basic`, `pro` or `accountancy`), and
the trial on Home. Still to do: the Pricing share picture
(`static/marketing/og/pricing.jpg`), `docs/MARKETING_LISTINGS.md` and the
facts in `docs/AI_SEARCH_PLAN.md`.
