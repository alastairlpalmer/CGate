"""The public help centre (marketing/help_centre.py, your request of 14 December 2026)."""

import json
import re

from django.template.loader import render_to_string
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from core import help as guides
from core.roles_testutils import make_user_with_access

from . import help_centre
from .content import HELP_CENTRE

JSON_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


@override_settings(MARKETING_SITE_ENABLED=True)
class HelpCentreTests(TestCase):

    def test_the_index_lists_each_public_guide_in_its_group(self):
        html = self.client.get('/help-centre/').content.decode()
        self.assertIn(f'<title>{escape(HELP_CENTRE["title"])}</title>', html)
        for slug in HELP_CENTRE['guides']:
            guide = guides.GUIDES_BY_SLUG[slug]
            self.assertIn(f'href="/help-centre/{slug}/"', html)
            self.assertIn(escape(guide.title), html)
            self.assertIn(escape(guide.summary), html)
        for name in ('Start here', 'The yard', 'Health', 'Money', 'Administration'):
            self.assertIn(f'>{name}</h2>', html)

    def test_each_public_guide_has_the_words_of_the_app_guide(self):
        for slug in HELP_CENTRE['guides']:
            with self.subTest(guide=slug):
                guide = guides.GUIDES_BY_SLUG[slug]
                response = self.client.get(f'/help-centre/{slug}/')
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertIn(f'<title>{escape(guide.title)} | C-GATE help centre</title>', html)
                self.assertIn(f'>{escape(guide.title)}</h1>', html)
                self.assertIn('class="help-lead"', html)
                self.assertIn('aria-current="page"', html)
                self.assertNotIn('{%', html)

    def test_hidden_guides_are_not_public(self):
        # Training is off in production; the site says Breeding is coming soon; Getting started names both.
        for slug in ('training', 'breeding', 'getting-started', 'no-such-guide'):
            self.assertEqual(self.client.get(f'/help-centre/{slug}/').status_code, 404, slug)
        html = self.client.get('/help-centre/').content.decode()
        for slug in ('training', 'breeding', 'getting-started'):
            self.assertNotIn(f'/help-centre/{slug}/', html)

    def test_no_public_guide_names_training_or_breeding_as_a_feature(self):
        for slug in HELP_CENTRE['guides']:
            article = str(help_centre.article(guides.GUIDES_BY_SLUG[slug]))
            for words in ('Training', 'Breeding', 'breeding emails', 'record a foaling', 'Also a rider'):
                self.assertNotIn(words, article, slug)

    def test_the_app_guides_keep_their_training_and_breeding_lines(self):
        # Signed in, the guides do not change: the lines are only left out of the public page.
        self.assertIn('When Training is on', render_to_string('help/articles/health.html'))
        self.assertIn('Also a rider', render_to_string('help/articles/staff.html'))
        self.assertIn('farrier and breeding emails', render_to_string('help/articles/owners.html'))
        self.assertIn('Training and Breeding', render_to_string('help/articles/users-and-roles.html'))
        self.assertIn('record a foaling', render_to_string('help/articles/horses.html'))
        self.assertIn('vaccination and farrier emails', str(help_centre.article(guides.GUIDES_BY_SLUG['owners'])))

    def test_links_to_other_guides_stay_on_the_public_site(self):
        app_help = reverse('help_index')
        for slug in HELP_CENTRE['guides']:
            article = str(help_centre.article(guides.GUIDES_BY_SLUG[slug]))
            self.assertNotIn(f'href="{app_help}', article, slug)
        horses = str(help_centre.article(guides.GUIDES_BY_SLUG['horses']))
        self.assertIn('href="/help-centre/locations/#move-horses"', horses)
        self.assertIn('href="/help-centre/health/#record-injury"', horses)
        phone = str(help_centre.article(guides.GUIDES_BY_SLUG['install-the-app']))
        self.assertIn('href="/help-centre/notifications/#phone"', phone)

    def test_a_link_to_a_guide_that_is_not_public_becomes_words(self):
        html = '<p>See <a href="/help/training/#lots">the lots</a> and <a href="/help/feed/">Feed</a>.</p>'
        self.assertEqual(help_centre._APP_LINK.sub(help_centre._public_link, html),
                         '<p>See the lots and <a href="/help-centre/feed/">Feed</a>.</p>')

    def test_a_guide_has_breadcrumbs_and_its_questions_as_structured_data(self):
        html = self.client.get('/help-centre/feed/').content.decode()
        blocks = [json.loads(block) for block in JSON_LD.findall(html)]
        crumbs = next(block for block in blocks if block['@type'] == 'BreadcrumbList')
        self.assertEqual([item['name'] for item in crumbs['itemListElement']], ['Home', 'Help centre', 'Feed'])
        self.assertTrue(crumbs['itemListElement'][2]['item'].endswith('/help-centre/feed/'))
        faq = next(block for block in blocks if block['@type'] == 'FAQPage')
        first = faq['mainEntity'][0]
        self.assertEqual(first['name'], 'I recorded a feed out, but the stock did not go down. Why?')
        self.assertEqual(first['acceptedAnswer']['text'], 'The feed out must have a Quantity and a Unit. The site, '
                                                          'feed type and unit must be the same as on the delivery.')

    def test_every_page_links_to_the_help_centre_from_the_footer(self):
        for path in ('/', '/pricing/', '/about/'):
            self.assertIn('href="/help-centre/"', self.client.get(path).content.decode(), path)

    def test_a_signed_in_user_also_gets_the_public_page(self):
        user = make_user_with_access('groom-help', horses='view')
        self.client.force_login(user)
        self.assertEqual(self.client.get('/help-centre/feed/').status_code, 200)

    @override_settings(MARKETING_SITE_ENABLED=False)
    def test_with_the_site_off_there_is_no_help_centre(self):
        self.assertEqual(self.client.get('/help-centre/').status_code, 404)
        self.assertEqual(self.client.get('/help-centre/feed/').status_code, 404)

    def test_the_public_list_names_real_guides(self):
        for slug in HELP_CENTRE['guides']:
            self.assertIn(slug, guides.GUIDES_BY_SLUG)
            self.assertFalse(guides.GUIDES_BY_SLUG[slug].requires_setting, slug)


@override_settings(MARKETING_SITE_ENABLED=True, MARKETING_VIDEO_URL='')
class FeatureGuideLinkTests(TestCase):
    """Each feature group links to its public help guide (content.GROUP_GUIDES)."""

    def test_each_group_links_to_its_guide(self):
        yard = self.client.get(reverse('marketing:feature', args=['yard'])).content.decode()
        for slug, title in (('horses', 'Horses'), ('health', 'Health'), ('locations', 'Locations and the map'),
                            ('feed', 'Feed')):
            self.assertIn(f'href="/help-centre/{slug}/"', yard)
            self.assertIn(f'Read the guide: {title}', yard)
        office = self.client.get(reverse('marketing:feature', args=['office'])).content.decode()
        for slug in ('owners', 'staff', 'charges-and-invoices', 'xero'):
            self.assertIn(f'href="/help-centre/{slug}/"', office)

    def test_every_linked_guide_is_public(self):
        from .content import GROUP_GUIDES, GROUPS

        keys = {group['key'] for group in GROUPS}
        for key, slug in GROUP_GUIDES.items():
            self.assertIn(key, keys)
            self.assertIn(slug, HELP_CENTRE['guides'])
        # Owner updates has no guide in the app yet: no link.
        self.assertNotIn('updates', GROUP_GUIDES)
