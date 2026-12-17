# EquiTab brand pack

Version 1.1, 17 December 2026 (Deep Teal kept in the palette).

EquiTab is Cgate's product for the money side of a yard: owner bills,
payments, Xero, the books, VAT, payroll and tax. Cgate is the main brand.
EquiTab has its own logo and colours, and it always reads as a Cgate
product.

The files are in `horse_management/static/brand/equitab/`.

## 1. Brand structure

- **Cgate** is the company and the main brand. Its logo goes in the header
  and the footer of every page. EquiTab never replaces it.
- **EquiTab** is a Cgate product. Use its logo only where a page talks
  about EquiTab's work.
- Say whose it is near the logo: **"Billing, books and tax by Cgate"**
  (`content.EQUITAB['by']`).
- Write the name as **EquiTab**: capital E, capital T, one word. Not
  "Equitab", "EQUITAB" or "Equi Tab".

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

EquiTab keeps Cgate's Deep Teal in its palette, so the two brands blend.
On the Cgate site, Deep Teal is the ground of EquiTab's large surfaces, and
Racing Green, Lime and Mint sit on it. Racing Green leads on EquiTab's own
materials and is always the colour of the logo on a light ground.

| Name | Hex | Token | Use |
| --- | --- | --- | --- |
| Racing Green | `#0D3B2E` | `equitab` | The main colour. The logo, EquiTab panels, buttons. |
| Field Green | `#14805A` | `equitab-field` | Text, icons and ticks on white or Cream. |
| Lime | `#C8F36C` | `equitab-lime` | Small accents on Racing Green only: ticks, a "done" state, a focus ring. |
| Mint | `#7FE0B4` | `equitab-mint` | Small accents on Racing Green only: bars of a chart, a second state. |
| Cream | `#F4F1E6` | `equitab-cream` | The reverse logo, and light EquiTab panels. |
| Deep Teal (Cgate) | `#1E4A4C` | `equitab-teal` | Shared with Cgate. On the Cgate site, the ground for EquiTab's large surfaces: sections, tiles and buttons. |
| Ink | `#0A1410` | none | Body text on EquiTab's own site. On the Cgate site, use Cgate's Charcoal. |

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

- **On the Cgate site:** EquiTab sections use Cgate's fonts. Jost for
  headings, Inter for text. Only the logo uses Montserrat, as an outline.
- **On EquiTab's own pages:** Inter Tight for headings (600 to 800, tight
  letter spacing), Inter for text.
- Sentence case for all headings and buttons.

## 6. How EquiTab sits with Cgate

- **Side by side:** when a page shows a Cgate part and an EquiTab part
  together, put each product's logo over its own part, at the same height
  of name. Example: Home, "Better records make better books".
- **A section of EquiTab's work:** Deep Teal background, the Cream
  horizontal logo, "Billing, books and tax by Cgate" next to it, Lime
  ticks, and Racing Green for cards inside it.
  Example: Home, "A finance team, without hiring one".
- **A tile or card of EquiTab's work:** the EquiTab chip (the logo in a
  small pill) where a badge goes, Deep Teal for the tile's colour, and a
  Lime ring on a featured tile.
  Example: Features, "Invoices and Xero", "Payment portal", "Accounts and
  tax".
- **A price:** Cream card, Field Green ticks, the logo and the "by Cgate"
  line at the foot, and a Deep Teal button. Example: Pricing,
  "Accountancy add-on".

## 7. Do not

- Do not put the EquiTab logo in the Cgate header or footer, or use it for
  a Cgate feature that is not EquiTab's work (horses, health, fields,
  staff).
- Do not change the colours of the logo. Use Racing Green or Cream only.
- Do not stretch, turn, outline or add a shadow or glow to the logo.
- Do not put Lime or Mint on white or Cream.
- Do not put Racing Green text on Deep Teal (1.3:1): they are both dark.
- Do not set the name "EquiTab" in a font as a logo. Use the files.
- Do not put the logo on a busy photo without a dark layer behind it.
- Do not join the two logos into one new logo.

## 8. Where the site uses it now

| Page | Part | What changed |
| --- | --- | --- |
| Home | "Better records make better books" | The Cgate logo over "Yard Management App", the EquiTab logo over "Finances & payroll"; EquiTab colours in the Finances panel. |
| Home | "A finance team, without hiring one" | Deep Teal background, EquiTab logo and "by Cgate" line, Lime ticks, EquiTab horse on the owner's bill. |
| Features | Invoices and Xero, Payment portal, Accounts and tax | Deep Teal tiles with the EquiTab chip; a Lime border on Accounts and tax. |
| Features | Accounts and tax demo | The EquiTab horse and "Hill Farm, kept by EquiTab" at the top. |
| Pricing | Accountancy add-on | Cream card, EquiTab logo, Field Green ticks, Deep Teal button. |

The product app is not changed.
