"""Guards for phase 4: where Owners sits, and what we call a Location.

"Location" is the model name and the word the interface uses. "Field" is
wrong the moment the record is Big Barn or Stables Block A, and it crept
in once already through the archive work — so it is worth a lint.

"Field" is correct where it names a field and not a barn: the Fields |
Barns | All filter on the Locations page, and counts such as "11 fields ·
1 barn" (docs/LOCATIONS_FILTERS_PLAN.md 2). Those lines say "fields"
with no determiner in front, so the lint below does not see them.
"""

import re
from pathlib import Path

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.roles_testutils import make_admin, make_user_with_access

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / 'templates'

# "field" is also Django's own word — form fields, update_fields, model
# field classes — so matching the bare word finds mostly framework noise.
# Match the fault instead: a determiner in front of it is what makes it a
# noun for a place ("this field", "every archived field").
FAULT = re.compile(
    r'\b(a|an|the|this|that|these|those|its|their|our|every|each|'
    r'archived|empty|resting|full|no)\s+fields?\b',
    re.I,
)
# Real place names are not the vocabulary fault — Top Field is a name.
PLACE_NAME = re.compile(r'(top|bottom|front|back|home|mare|hay)\s+fields?', re.I)
# The generic form-field renderer documents Django's "field" throughout.
SKIP_FILES = {'includes/form_field.html'}


class LocationVocabularyLintTests(SimpleTestCase):
    """No template should call a Location a "field"."""

    def _offending_lines(self):
        for path in sorted(TEMPLATES_DIR.rglob('*.html')):
            relative = str(path.relative_to(TEMPLATES_DIR))
            if relative in SKIP_FILES:
                continue
            for number, line in enumerate(path.read_text().split('\n'), 1):
                if not FAULT.search(line) or PLACE_NAME.search(line):
                    continue
                yield f"{relative}:{number}: {line.strip()}"

    def test_scan_reaches_the_templates(self):
        """A lint that matches nothing proves nothing."""
        self.assertGreater(len(list(TEMPLATES_DIR.rglob('*.html'))), 50)

    def test_the_rule_catches_the_wording_it_is_meant_to(self):
        self.assertTrue(FAULT.search('This field is out of use.'))
        self.assertTrue(FAULT.search('Restore every archived field on Colgate'))
        self.assertFalse(FAULT.search('{% for field in form %}'))
        self.assertFalse(FAULT.search('class="field-invalid"'))
        self.assertFalse(FAULT.search('Horses in Top Field'))

    def test_no_template_calls_a_location_a_field(self):
        offenders = list(self._offending_lines())
        self.assertEqual(
            offenders, [],
            'Say "location", not "field" — a Location can be a barn or a '
            'stable block:\n  ' + '\n  '.join(offenders),
        )


class TemplateCommentLintTests(SimpleTestCase):
    """`{# … #}` only comments out the rest of ONE line.

    Wrap it over two and Django renders the text to the page. It has
    happened three times in this work and once before it, so catch it in
    the source rather than one rendered page at a time.
    """

    def _unclosed_comments(self):
        for path in sorted(TEMPLATES_DIR.rglob('*.html')):
            for number, line in enumerate(path.read_text().split('\n'), 1):
                if '{#' not in line:
                    continue
                if '#}' in line.split('{#', 1)[1]:
                    continue
                yield (
                    f"{path.relative_to(TEMPLATES_DIR)}:{number}: "
                    f"{line.strip()[:70]}"
                )

    def test_no_template_comment_runs_past_its_line(self):
        offenders = list(self._unclosed_comments())
        self.assertEqual(
            offenders, [],
            'A {# #} comment must open and close on one line, or Django '
            'renders it as body text. Use {% comment %} for several '
            'lines:\n  ' + '\n  '.join(offenders),
        )

    def test_the_rule_reads_a_real_comment_correctly(self):
        self.assertIn('{# ok #}', '{# ok #}')
        one_line = '<div>{# fine #}</div>'
        wrapped = '{# not fine'
        self.assertNotIn('#}', wrapped.split('{#', 1)[1])
        self.assertIn('#}', one_line.split('{#', 1)[1])


class OwnersInOfficeTests(TestCase):
    """Owners belongs to the Office group: its page is contacts and billing.
    Horses and Locations are in Yard (templates/includes/_sidebar.html)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin('navver')

    def setUp(self):
        self.client.force_login(self.user)

    def _sidebar(self, name='horse_list'):
        html = self.client.get(reverse(name)).content.decode()
        start = html.index('<aside class="app-sidebar')
        return html[start:html.index('User footer', start)]

    def test_owners_sits_in_the_office_group(self):
        sidebar = self._sidebar()
        manage = sidebar.index('id="nav-group-manage"')
        office = sidebar.index('id="nav-group-office"')
        # The Office name links to Owners too: find the Owners item.
        owners = sidebar.index('data-nav="owners"')
        self.assertLess(manage, office)
        self.assertLess(office, owners, 'Owners should be in the Office group')

    def test_yard_holds_horses_and_locations(self):
        sidebar = self._sidebar()
        yard = sidebar.index('id="nav-group-yard"')
        manage = sidebar.index('id="nav-group-manage"')
        # The Yard name links to Horses too: find the items.
        for name in ('horses', 'locations'):
            with self.subTest(name=name):
                position = sidebar.index(f'data-nav="{name}"')
                self.assertLess(yard, position)
                self.assertLess(position, manage)

    def test_office_group_shows_for_an_owners_only_role(self):
        """Owners alone must still get its group."""
        user = make_user_with_access('ownersonly', horses='view', owners='view')
        self.client.force_login(user)
        sidebar = self._sidebar()
        self.assertIn('>Office<', sidebar)
        self.assertIn(reverse('owner_list'), sidebar)

    def test_manage_group_hidden_when_only_owners_is_visible(self):
        """Owners does not keep the Manage group alive on its own."""
        user = make_user_with_access('financeonly', owners='view')
        self.client.force_login(user)
        sidebar = self._sidebar('owner_list')
        self.assertNotIn('>Manage<', sidebar)
        self.assertIn('>Office<', sidebar)
