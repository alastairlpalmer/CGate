# EquiTab brand pack

Version 2.0, 17 December 2026 (EquiTab is the master brand).

EquiTab is the name of the company and of the whole product. The product
has 2 parts:

- **Yard app:** yard management software (horses, health, fields, staff,
  owners).
- **Finance:** billing, books and tax (owner bills, payments, Xero, VAT,
  payroll).

The files are in `horse_management/static/brand/equitab/`.

## 1. Brand structure

- **EquiTab** is the master brand. Its logo goes in the header and the
  footer of every page, in the favicon and in the share pictures.
- Name a part with the EquiTab logo and a plain label next to it:
  **"Yard app: yard management software"** and **"Finance: billing, books
  and tax"** (`content.EQUITAB['parts']`). Do not make a new logo for a
  part.
- Write the name as **EquiTab**: capital E, capital T, one word. Not
  "Equitab", "EQUITAB" or "Equi Tab".
- **The old C-Gate brand:** its files stay in
  `horse_management/static/brand/` (and `static/icons/` for the app), but
  the marketing site does not show them. Do not delete them.

## 2. Logo files

| File | Use |
| --- | --- |
| `equitab-logo.svg` | Stacked logo (the horse over the name). Large use: a cover, a sign, a social picture. |
| `equitab-logo-reverse.svg` | Stacked logo in Cream, for Racing Green or a dark photo. |
| `equitab-logo-horizontal.svg` | Horizontal logo (the horse beside the name). The default on web pages. |
| `equitab-logo-horizontal-reverse.svg` | Horizontal logo in Cream, for Racing Green or a dark photo. |
| `equitab-mark.svg` | The horse alone. Small places: an app header, a bill, a chip. Use it as `<svg><use href=".../equitab-mark.svg#mark"/></svg>` to take the text colour. |
| `equitab-mark-reverse.svg` | The horse alone, in Cream. |
| `equitab-app-icon.svg` | App icon: the Cream horse on a Racing Green square with round corners. |
| `*.png` | The same files as pictures, for email, documents and slides. The app icon is at 512, 180 and 32 px. |

How the files were made: the horse is traced from EquiTab's supplied logo.
The name is set in Montserrat (SIL Open Font License): "Equi" in ExtraBold
(800) and "Tab" in Regular (400), turned into outlines. Do not set the
name again in another font.

On the website, use `templates/marketing/_equitab.html`. Do not place the
files by hand.

## 3. Clear space and smallest size

- **Clear space:** keep a space the height of the "E" free on every side.
  No text, edge or other logo goes in it.
- **Smallest size:** horizontal logo 14 px high on screen (about 75 px
  wide). Stacked logo 48 px high. The horse alone 16 px high. Smaller than
  this, the lines of the horse close up.

## 4. Colours

Deep Teal (the colour of the old C-Gate brand) stays in the palette and
blends with the EquiTab greens. On the website, Deep Teal is the ground of
large surfaces (sections, tiles, buttons, the browser bar), and Racing
Green, Lime and Mint sit on it. Racing Green is always the colour of the
logo on a light ground.

| Name | Hex | Token | Use |
| --- | --- | --- | --- |
| Racing Green | `#0D3B2E` | `equitab` | The main colour. The logo, EquiTab panels, buttons. |
| Field Green | `#14805A` | `equitab-field` | Text, icons and ticks on white or Cream. |
| Lime | `#C8F36C` | `equitab-lime` | Small accents on Racing Green only: ticks, a "done" state, a focus ring. |
| Mint | `#7FE0B4` | `equitab-mint` | Small accents on Racing Green only: bars of a chart, a second state. |
| Cream | `#F4F1E6` | `equitab-cream` | The reverse logo, and light EquiTab panels. |
| Deep Teal | `#1E4A4C` | `equitab-teal` | From the old C-Gate brand. The ground for large surfaces on the website: sections, tiles, buttons, the browser bar colour. |
| Ink | `#0A1410` | none | Body text. The website still uses its Charcoal for body text. |

The tokens are in `horse_management/static/css/marketing.input.css`, as
`--color-equitab-*` and as Tailwind classes (`bg-equitab`,
`text-equitab-field` and so on).

**Contrast (WCAG 2.2):**

| Pair | Ratio | Result |
| --- | --- | --- |
| White on Racing Green | 12.5:1 | AA and AAA, all sizes |
| Cream on Racing Green | 11.0:1 | AA and AAA, all sizes |
| Lime on Racing Green | 9.8:1 | AA and AAA, all sizes |
| Mint on Racing Green | 7.9:1 | AA and AAA, all sizes |
| Cream on Deep Teal | 8.7:1 | AA and AAA, all sizes |
| Lime on Deep Teal | 7.7:1 | AA and AAA, all sizes |
| Mint on Deep Teal | 6.2:1 | AA, all sizes |
| Field Green on white | 4.9:1 | AA, all sizes |
| Field Green on Cream | 4.4:1 | AA for large text and icons only |
| Lime on white | 1.3:1 | Do not use |
| Mint on white | 1.6:1 | Do not use |

## 5. Type

- **On the website:** Jost for headings, Inter for text. Only the logo
  uses Montserrat, as an outline.
- **On other EquiTab materials:** Inter Tight for headings (600 to 800,
  tight letter spacing), Inter for text.
- Sentence case for all headings and buttons.

## 6. How to show the 2 parts

- **The 2 parts side by side:** use the part's own title ("Yard
  Management App", "Finances & payroll"). Do not repeat the EquiTab logo
  over each part: the header already shows it. Example: Home, "Better
  records make better books".
- **A section about Finance:** Deep Teal background, the Cream horizontal
  logo, "Finance: billing, books and tax" next to it, Lime ticks, and
  Racing Green for cards inside it. Example: Home, "A finance team,
  without hiring one".
- **A tile or card about Finance:** Deep Teal for the tile's colour, and a
  Lime ring on a featured tile. No EquiTab chip: the whole site is
  EquiTab, so a chip on one card says nothing new.
  Example: Features, "Invoices and Xero", "Payment portal", "Accounts and
  tax".
- **A price:** Cream card, Field Green ticks, the logo and the Finance
  label at the foot, and a Deep Teal button. Example: Pricing,
  "Accountancy add-on".

## 7. Do not

- Do not show the C-Gate logo, mark or name on the marketing site.
- Do not change the colours of the logo. Use Racing Green or Cream only.
- Do not stretch, turn, outline or add a shadow or glow to the logo.
- Do not put Lime or Mint on white or Cream.
- Do not put Racing Green text on Deep Teal (1.3:1): they are both dark.
- Do not set the name "EquiTab" in a font as a logo. Use the files.
- Do not put the logo on a busy photo without a dark layer behind it.
- Do not make a separate logo for the Yard app or for Finance.
- Do not put an EquiTab chip or badge on a single card or tile.

## 8. Where the site uses it now

| Place | What it shows |
| --- | --- |
| Header and footer of every page | The EquiTab horizontal logo (Cream in the footer and the demo sidebars). |
| Browser tab and home screen icon | The EquiTab app icon (`equitab-app-icon*.png`, `.svg`). |
| Share pictures (`static/marketing/og-image.png`, `og/*.jpg`) | The Cream EquiTab logo on Deep Teal, with a Lime accent. |
| Page titles, meta text and all copy | "EquiTab" in place of "Cgate". |
| Home, 3D yard | The laptop screen shows the EquiTab name; the sign on the billing island shows the EquiTab logo. |
| Home, "Better records make better books" | The 2 parts by their titles, with no extra logo. |
| Home, "A finance team, without hiring one" | Deep Teal background, EquiTab logo and the Finance label, Lime ticks. |
| Home and Features | Deep Teal tiles for the Finance features, with no EquiTab chip. |
| Pricing | Accountancy add-on: Cream card, EquiTab logo, Deep Teal button. |

Not changed yet:

- The product app (it still says C-Gate).
- The app screenshots in the feature tiles and the films. They show the
  app, so they change when the app changes.
- The help guides, which come from the app (`templates/help/articles`).
- The domain (c-gate.app) and the hosting set-up.
