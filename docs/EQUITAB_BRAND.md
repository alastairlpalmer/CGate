# EquiTab brand pack

Version 3.0, 18 December 2026 (the two-bar logo; one palette for the
website and the app).

EquiTab is the name of the company and of the whole product. The product
has 2 parts:

- **Yard app:** yard management software (horses, health, fields, staff,
  owners).
- **Finance:** billing, books and tax (owner bills, payments, Xero, VAT,
  payroll).

The logo files are in `horse_management/static/brand/equitab/`. The plan
that puts the brand into the website and the app, step by step, is
`docs/EQUITAB_REBRAND_PLAN.md`.

## 1. Brand structure

- **EquiTab** is the master brand. Its logo goes in the header and the
  footer of every page, in the app's sidebar, in the favicon, the app icon
  and the share pictures.
- Name a part with the EquiTab logo and a plain label next to it:
  **"Yard app: yard management software"** and **"Finance: billing, books
  and tax"** (`content.EQUITAB['parts']`). Do not make a new logo for a
  part.
- Write the name as **EquiTab** in text: capital E, capital T, one word.
  Not "Equitab" or "Equi Tab". Only the logo sets it in capitals
  (EQUITAB).
- **The old brands:** the C-Gate files and the first EquiTab horse stay in
  `horse_management/static/brand/` for history, but no page shows them.

## 2. The logo

The mark is two bars, one over the other:

- **Top bar, Sage.** A full round corner at the top left; the bottom left
  is square; the right end is round.
- **Bottom bar, Teal.** The left end is round; the top right is square; a
  full round corner at the bottom right.
- The gap between the bars is half the height of a bar.

The word is **EQUITAB** in Montserrat SemiBold (600), with a round "E",
turned into outlines. It sits to the right of the mark (horizontal logo)
or under it (stacked logo).

| File | Use |
| --- | --- |
| `equitab-logo-horizontal.svg` | The default. The mark beside the word, Teal word, for white, Paper or Mist. 1254 x 170. |
| `equitab-logo-horizontal-reverse.svg` | The same in white (Sage top bar), for Teal, Deep Teal or a dark photo. |
| `equitab-logo.svg` | Stacked logo (the mark over the word). Large use: a cover, a sign, a social picture. 947 x 383. |
| `equitab-logo-reverse.svg` | Stacked logo in white, for Teal or Deep Teal. |
| `equitab-mark.svg` | The mark alone. Small places: an app header, a bill, a chip. Use it as `<svg><use href=".../equitab-mark.svg#mark"/></svg>`: the bottom bar takes the text colour (`currentColor`), the top bar is Sage (set `--eq-top` to change it). 226 x 143. |
| `equitab-mark-reverse.svg` | The mark alone, Sage over white. |
| `equitab-app-icon.svg` | App icon: the Sage and white mark on a Teal square with round corners. |
| `*.png` | The same files as pictures, for email, documents and slides. The app icon is at 512, 180, 32 and 16 px. |

The files are made by
`horse_management/tools/equitab_brand/build_brand.py` (the SVGs, from the
Montserrat font in `static/fonts/`) and `render_png.js` (the PNGs and the
icons in `static/icons/`). Run them again if the logo changes. Do not edit
the files by hand.

On the website, use `templates/marketing/_logo.html` or `_equitab.html`.
Do not place the files by hand.

## 3. Clear space and smallest size

- **Clear space:** keep a space of half the mark's height free on every
  side. No text, edge or other logo goes in it.
- **Smallest size:** horizontal logo 16 px high on screen (about 118 px
  wide). Stacked logo 48 px high. The mark alone 12 px high.

## 4. Colours

| Name | Hex | Token (website) | Tailwind (app) | Use |
| --- | --- | --- | --- | --- |
| Teal | `#1C4A4A` | `equitab`, `forest` | `forest` | The main colour. The logo, buttons, links, headings. |
| Teal hover | `#245858` | `forest-light` | `forest-light` | A button or a link under the pointer. |
| Deep Teal | `#123535` | `equitab-teal` | `forest-deep` | Large dark surfaces: the app sidebar, the website footer. |
| Sage | `#88B4A5` | `equitab-lime`, `gold` | `sage-400`, `gold` | The top bar of the logo. Small accents on Teal or Deep Teal only: the active item in the sidebar, ticks, a focus ring. |
| Sage Deep | `#4A7468` | `equitab-field`, `gold-deep` | `sage`, `gold-deep` | Sage for text and icons on a light ground. |
| Mist | `#E4EEEA` | `equitab-cream` | `sage-100`, `light-sage` | Light panels, chips, selected rows. |
| Paper | `#F7F7F7` | `equitab-paper`, `ivory` | `ivory`, `parchment` | The page ground. |
| Ink | `#101A1A` | `equitab-ink`, `charcoal` | `charcoal` | Body text. |
| Ink light | `#4A5656` | `charcoal-light` | `charcoal-light` | Second text: dates, hints. |

The website tokens are in `horse_management/static/css/marketing.input.css`
(`--color-equitab-*` and the old names, which now give the EquiTab
colours). The app palette is in `horse_management/tailwind.config.js`. The
status colours (Meadow green, Saddle, red and blue) do not change.

**Contrast (WCAG 2.2):**

| Pair | Ratio | Result |
| --- | --- | --- |
| White on Teal | 9.9:1 | AA and AAA, all sizes |
| White on Teal hover | 8.0:1 | AA and AAA, all sizes |
| White on Deep Teal | 13.2:1 | AA and AAA, all sizes |
| Paper on Teal | 9.2:1 | AA and AAA, all sizes |
| Sage on Deep Teal | 5.8:1 | AA, all sizes |
| Sage on Teal | 4.3:1 | AA for large text and icons only |
| Teal on Mist | 8.3:1 | AA and AAA, all sizes |
| Sage Deep on white | 5.3:1 | AA, all sizes |
| Sage Deep on Paper | 4.9:1 | AA, all sizes |
| Ink on Paper | 16.6:1 | AA and AAA, all sizes |
| Ink light on white | 7.6:1 | AA and AAA, all sizes |
| Sage on white | 2.3:1 | Do not use for text |

## 5. Type

- **Headings:** Montserrat, 600 (SemiBold), self-hosted
  (`static/fonts/Montserrat-Variable.woff2`, SIL Open Font License). Its
  fallback font face ("Montserrat Fallback") has the same measures, so the
  page does not move when the font loads.
- **Text:** Inter.
- Sentence case for all headings and buttons.

## 6. How to show the 2 parts

- **The 2 parts side by side:** use the part's own title ("Yard
  Management App", "Finances & payroll"). Do not repeat the EquiTab logo
  over each part: the header already shows it.
- **A section about Finance:** Deep Teal background, the white horizontal
  logo, "Finance: billing, books and tax" next to it, Sage ticks.
- **A tile or card about Finance:** Teal for the tile's colour, and a Sage
  ring on a featured tile. No EquiTab chip on a single card.
- **A price:** Mist card, Sage Deep ticks, the logo and the Finance label
  at the foot, and a Teal button.

## 7. Do not

- Do not show the C-Gate logo or the old EquiTab horse.
- Do not change the colours of the logo: Sage over Teal, or Sage over
  white on a dark ground.
- Do not change the corners of the bars, or the gap between them.
- Do not stretch, turn, outline or add a shadow or glow to the logo.
- Do not put Sage text on white, Paper or Mist: use Sage Deep.
- Do not set the name "EQUITAB" in a font as a logo. Use the files.
- Do not put the logo on a busy photo without a dark layer behind it.
- Do not make a separate logo for the Yard app or for Finance.
