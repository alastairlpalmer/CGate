# EquiTab rebrand plan (2-bar logo, December 2026)

The approved EquiTab logo is now the 2-bar mark (Sage bar over Teal bar,
soft corners) with the EQUITAB wordmark. This plan puts it everywhere in
the platform: the marketing site, the signed-in app, the pages owners and
payers see, emails, PDFs, the PWA and the iPhone app.

Source files: the EquiTab brand pack (`EquiTab_Brand_Pack.zip`, 75 logo
files, guidelines PDF v1.0).

## Where the brand is today

| Area | Today | Files |
| --- | --- | --- |
| Marketing site | EquiTab horse logo, Racing Green, Lime, Mint, Deep Teal | `static/brand/equitab/`, `static/css/marketing.input.css`, `home.input.css`, `demos.input.css`, `templates/marketing/` |
| Signed-in app | C-GATE logo, Deep Teal, Gold, Sage, Ivory, Jost | `tailwind.config.js`, `static/css/input.css`, `templates/includes/_sidebar.html`, `static/brand/c-gate-*` |
| App name in text | "Cgate" in 555 lines (titles, emails, help, Python strings) | templates, Python, JS, 6 migrations' labels |
| Icons | C-GATE favicon, PWA and apple-touch icons | `static/icons/`, `static/manifest.json` |
| iPhone app | Old icon and splash | `ios-app/ios/App/App/Assets.xcassets/` |
| Share pictures | Horse logo on Deep Teal | `static/marketing/og-image.png`, `og/*.jpg` |
| 3D yard (home page) | Horse logo on the billing sign | `tools/yard_hero`, `static/marketing/yard/` |

## New tokens

| Brand colour | Hex | Replaces |
| --- | --- | --- |
| Teal | `#1C4A4A` | Deep Teal `#1E4A4C` (app `forest`), Racing Green `#0D3B2E` (marketing `equitab`) |
| Deep Teal | `#123535` | dark panels, footer, sidebar ground |
| Sage | `#88B4A5` | Sage `#A9BCB2`, and the accents Gold, Lime and Mint on dark grounds |
| Mist | `#E4EEEA` | light tints (sand, cream panels) |
| Paper | `#F7F7F7` | Ivory and Cream page grounds |
| Ink | `#101A1A` | Charcoal body text |

Text colours keep WCAG AA: every pair is checked before it ships.
Status colours (rust for "needs attention", red for errors, blue for
info) stay: they are not brand colours.

Fonts: Montserrat (SemiBold) for headings, Inter for text. Jost goes.

## Order of work

Each step is one pull request. Each one is tested and checked in a
browser before the next one starts.

1. **Foundation.** New logo files, icons, Montserrat font, colour tokens
   (app and marketing), and this brand doc. Nothing else changes, so the
   whole site takes the new colours from the tokens.
2. **Marketing site.** Logo partial, header and footer, accent rules that
   used Lime and Mint, share pictures, the 3D yard sign, page checks on
   desktop and phone.
3. **Signed-in app.** Sidebar and sign-in logo, the Gold accents, owner
   and payment pages, emails, invoice PDF, charts and maps.
4. **Name.** "Cgate" becomes "EquiTab" in all visible text, Python
   strings, the PWA manifest and model labels (label-only migrations).
   Exception: the Xero steps that quote the app's name in Xero.
5. **iPhone app.** Icon set and splash screen.
6. **Sweep.** Search for any old colour, logo or name. Update tests and
   docs. Screenshots of the main screens.

## Not in scope

- C-vet keeps its own look (decided on 15 December 2026).
- The domain `c-gate.app`, the hosting and the Xero developer app name.
- `website/` (the separate farm website).
- PR 569 (rename to C-GATE) is replaced by step 4.
