"""One hover and one selected look in the whole app.

docs/HOVER_AND_SELECTED_PLAN.md. Hover is the light forest tint
(`hover-tint`). Selected is a stronger tint with a 2px forest edge and
forest text (the `chosen` utility, and one grouped rule at the end of
input.css for the components). These tests stop a page from bringing back
its own hover colour or its own selected style.
"""

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

BASE = Path(settings.BASE_DIR)
CSS = BASE / 'static' / 'css' / 'input.css'
BUILT = BASE / 'static' / 'css' / 'styles.css'
TEMPLATES = BASE / 'templates'

# The hover colours that pages used before: parchment, light sage, sage,
# sand, cream and faint forest tints. Hover now has one colour.
OLD_HOVER = re.compile(
    r'(?:hover|focus|active|focus-within):bg-'
    r'(?:parchment|light-sage|sage-50|sage-100|sand-50|sand-100|cream|forest/\[0\.\d+\])'
)
# Map controls sit on the map, so their hover stays solid; an occupied
# stable darkens its own data colour.
CSS_EXCEPTIONS = ('.location-map-fit', '.location-map-open', 'barn-cell.is-occupied')


def app_templates():
    for path in TEMPLATES.rglob('*.html'):
        if 'marketing' in path.parts:
            continue
        yield path


class OneHoverTests(SimpleTestCase):
    def test_the_theme_has_the_two_tints(self):
        css = CSS.read_text()
        self.assertIn('--color-hover-tint: rgb(61 90 99 / 0.06);', css)
        self.assertIn('--color-chosen-tint: rgb(61 90 99 / 0.1);', css)

    def test_no_template_has_its_own_hover_colour(self):
        for path in app_templates():
            with self.subTest(template=str(path.relative_to(TEMPLATES))):
                self.assertEqual(OLD_HOVER.findall(path.read_text()), [])

    def test_no_component_has_its_own_hover_colour(self):
        found = []
        for number, line in enumerate(CSS.read_text().splitlines(), 1):
            if OLD_HOVER.search(line) and not any(name in line for name in CSS_EXCEPTIONS):
                found.append(f'{number}: {line.strip()[:100]}')
        self.assertEqual(found, [])

    def test_a_location_card_has_no_edge_bar_on_hover(self):
        css = CSS.read_text()
        self.assertNotIn('inset 4px 0 0', css)
        self.assertIn('.loc-card.is-hover { @apply bg-hover-tint; }', css)


class OneSelectedLookTests(SimpleTestCase):
    def group(self):
        css = CSS.read_text()
        head = css.rindex('/* ── Selected ──')
        selectors, body = css[head:].split('*/', 1)[1].split('{', 1)
        return [s.strip() for s in selectors.split(',')], body

    def test_the_selected_rule_is_last_and_has_the_one_look(self):
        css = CSS.read_text()
        selectors, body = self.group()
        self.assertTrue(css.rstrip().endswith('}'))
        self.assertEqual(css[css.rindex('/* ── Selected ──'):].count('{'), 1)
        self.assertIn('background-color: var(--color-chosen-tint);', body)
        self.assertIn('box-shadow: inset 0 0 0 var(--chosen-edge, 2px) --theme(--color-forest);', body)
        self.assertIn('color: --theme(--color-forest);', body)

    def test_every_kind_of_choice_uses_it(self):
        selectors, _ = self.group()
        for selector in (
            '.loc-card.is-selected', '.loc-kind-item.is-active', '.loc-sort.is-active',
            '.segmented-thumb', '.chip-on', '.chip-count.is-active', '.needs-chip.is-active',
            '.pane-tab.is-active', '.pane-chip.is-active', '.settings-nav-link.is-active',
            '.help-nav-link.is-active', '.site-menu-item.is-active', '.cal-day.is-selected',
            '.choice-chip-btn.is-on', '.choice-seg-btn.is-on', '.date-quick-btn[aria-pressed="true"]', '.show-chip.is-active',
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, selectors)

    def test_the_utility_is_built(self):
        built = BUILT.read_text()
        self.assertRegex(built, r'\.chosen\{background-color:var\(--color-chosen-tint\)')
        self.assertIn('--color-hover-tint:', built)

    def test_no_template_selects_with_a_solid_fill(self):
        solid = re.compile(r'\{% if [^%]*%\}\s*bg-forest text-white')
        for path in app_templates():
            with self.subTest(template=str(path.relative_to(TEMPLATES))):
                self.assertEqual(solid.findall(path.read_text()), [])

    def test_the_rows_keep_the_same_selected_values(self):
        css = CSS.read_text()
        self.assertIn('.loc-row.is-selected { @apply bg-chosen-tint ring-2 ring-inset ring-forest; }', css)
        self.assertEqual(css.count('@apply bg-chosen-tint ring-2 ring-inset ring-forest;'), 3)
