# One hover and one selected look (Dec 2026)

## 1. The problem

Each page had its own hover and selected look.

- Hover used about 15 colours: parchment, light sage, sage 50, sand 50,
  sand 100, cream, and forest at 4 %, 6 % and 7 %.
- A location card on hover had a 4px forest bar on its left edge. No other
  part of the app had that bar.
- Selected used 5 different styles:
  - a forest tint with a 2px forest edge (horse list, view switcher)
  - a solid forest fill with white text (status pills, pane tabs, chips)
  - a light grey fill (help menu, sort menu)
  - a white tile with a shadow (site switch)
  - a blue fill (Show chips in the horse list Sort menu)

## 2. The rule

| State | Look | Where it is set |
|---|---|---|
| Hover | Forest tint at 6 % (`hover-tint`). Nothing else changes: no bar, no border colour, no shadow. | `--color-hover-tint` in `@theme` |
| Pressed (touch) | Forest tint at 10 % (`chosen-tint`). | `--color-chosen-tint` in `@theme` |
| Selected | Forest tint at 10 %, a 2px forest edge on the inside, forest text. Hover on it changes nothing. | The `chosen` utility, and one grouped rule at the end of `input.css` |

The 2px edge is the same on every shape. A shape with a 1px border sets
`--chosen-edge: 1px`, so its border (forest) and the inset line make 2px.

The selected rows of the horse list, the Locations list and ticked rows
keep the forest edge and tint, but only the name goes forest (the other
columns keep their colours).

## 3. What uses it

- Rows: tables, phone list cards, pedigree records, help rows, menu items
  (More menu, Add menu, sort menu, site menu, row menu, quick find).
- Cards and tiles in a list: location cards, barn cells, plan cells.
- Chips and pills: filter chips, Needs chips, Show chips, choice chips,
  date buttons, training lot chips, pane chips, kind filter, sort chips.
- Tabs and switches: segmented view switch, pane tabs, Health tabs on a
  phone, site switch, settings menu, help menu, phone tab bar, More sheet.
- Status and range groups on Placements and on a location's History and
  Usage tabs.
- Neutral buttons: secondary, ghost, icon and outline buttons.

## 4. What does not change

- Filled action buttons (Add, Save, Delete, Record) get darker on hover.
  They are actions, not choices.
- The dark sidebar uses a white tint on its dark background, in the same
  shape.
- Underline tabs (Horse page, Notifications, Health from the sm width)
  show the open tab with a forest line under it.
- Map controls (Fit, Map, Open) sit on the map, so their hover stays a
  solid colour (sage 50, the same colour as the tint on white).
- Colours that carry meaning: red for delete, rust for "needs attention",
  and the colours of the data (an occupied stable, a field's state).
- Cards that open a page (dashboard tiles) lift on hover.

## 5. Size

The selected look is one rule with a list of selectors, not a copy in
each component. The app CSS is 44,826 bytes gzipped (limit 45,000), less
than before (44,866). After main added the Yard page, it is 44,894 (main alone: 44,992).

## 6. Tests

`core/tests/test_hover_and_selected.py`:

- No template and no component uses an old hover colour.
- The location card has no edge bar.
- The selected rule is the last rule in `input.css`, and every kind of
  choice is in it.
- No template selects with a solid forest fill.
