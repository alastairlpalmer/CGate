"""What search engines see: robots.txt, the sitemap, X-Robots-Tag, titles,
the share card and the structured data (marketing/search.py)."""

import json
import re
from xml.etree import ElementTree

from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from core.roles_testutils import make_user_with_access

from . import search
from .middleware import SearchIndexMiddleware

MAIN = 'c-gate.app'
PREVIEW = 'c-gate-git-branch.vercel.app'
HOSTS = [MAIN, PREVIEW, 'testserver']
PUBLIC = ('/', '/features/', '/xero-for-livery-yards/',
          '/livery-yard-invoicing/', '/how-to-choose-livery-yard-software/', '/livery-yard-spreadsheet/',
          '/racing-yard-software/', '/polo-yard-software/', '/horse-owner-updates/',
          '/horse-co-ownership-billing/', '/pricing/', '/about/', '/your-data/', '/help-centre/',
          '/help-centre/install-the-app/', '/help-centre/search/', '/help-centre/notifications/',
          '/help-centre/profile-and-security/', '/help-centre/horses/', '/help-centre/locations/',
          '/help-centre/feed/', '/help-centre/owners/', '/help-centre/staff/', '/help-centre/health/',
          '/help-centre/farrier/', '/help-centre/charges-and-invoices/', '/help-centre/costs-and-finances/',
          '/help-centre/xero/', '/help-centre/users-and-roles/', '/contact/', '/privacy/')
SITEMAP_NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
JSON_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)

ON_MAIN = override_settings(MARKETING_SITE_ENABLED=True, SITE_URL='https://c-gate.app/', ALLOWED_HOSTS=HOSTS)


def meta(html, attribute, name):
    """The content of <meta {attribute}="{name}" content="...">."""
    found = re.search(rf'<meta {attribute}="{re.escape(name)}" content="([^"]*)"', html)
    return found.group(1) if found else None


@ON_MAIN
class RobotsTxtTests(TestCase):

    def test_the_main_host_allows_the_public_pages_only(self):
        response = self.client.get('/robots.txt', HTTP_HOST=MAIN)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        lines = response.content.decode().splitlines()
        self.assertEqual(lines[0], 'User-agent: *')
        for rule in ('Allow: /$', 'Allow: /features/', 'Allow: /xero-for-livery-yards/', 'Allow: /livery-yard-invoicing/',
                     'Allow: /pricing/', 'Allow: /about/', 'Allow: /contact/', 'Allow: /privacy/', 'Allow: /static/', 'Allow: /accounts/login/'):
            self.assertIn(rule, lines)
        self.assertIn('Disallow: /', lines)
        self.assertIn('Sitemap: https://c-gate.app/sitemap.xml', lines)
        # One group for every crawler: the AI crawlers are named in it, and
        # none is blocked.
        body = response.content.decode()
        self.assertEqual(body.count('Disallow:'), 1)
        self.assertEqual(lines.index('Allow: /$'), 1 + len(search.AI_CRAWLERS))
        for name in ('Google-Extended', 'GPTBot', 'ChatGPT-User', 'ClaudeBot', 'Claude-User', 'PerplexityBot'):
            self.assertIn(f'User-agent: {name}', lines)
        self.assertNotIn('X-Robots-Tag', response)

    def test_every_page_in_the_sitemap_may_be_crawled(self):
        # /your-data/ was in the sitemap but not allowed, until 14 December 2026.
        lines = self.client.get('/robots.txt', HTTP_HOST=MAIN).content.decode().splitlines()
        allowed = [line.removeprefix('Allow: ') for line in lines if line.startswith('Allow: ')]
        for path in PUBLIC[1:]:
            self.assertTrue(any(path.startswith(rule) for rule in allowed), path)
        self.assertIn('Allow: /help-centre/', lines)
        self.assertIn('Allow: /your-data/', lines)

    def test_another_host_may_crawl_nothing(self):
        response = self.client.get('/robots.txt', HTTP_HOST=PREVIEW)
        self.assertEqual(response.content.decode(), 'User-agent: *\nDisallow: /\n')
        self.assertEqual(response['X-Robots-Tag'], 'noindex, nofollow')

    @override_settings(MARKETING_SITE_ENABLED=False)
    def test_with_the_site_off_nothing_may_be_crawled(self):
        response = self.client.get('/robots.txt', HTTP_HOST=MAIN)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), 'User-agent: *\nDisallow: /\n')

    @override_settings(SITE_URL='')
    def test_with_no_site_url_the_sitemap_is_on_the_request_host(self):
        body = self.client.get('/robots.txt').content.decode()
        self.assertIn('Sitemap: http://testserver/sitemap.xml', body)
        self.assertIn('Allow: /pricing/', body)


# A plain test key: a random-looking one trips the secret scan.
INDEXNOW_TEST_KEY = 'k' * 32


@ON_MAIN
@override_settings(INDEXNOW_KEY=INDEXNOW_TEST_KEY)
class IndexNowKeyTests(TestCase):
    """The key file that Bing reads before it takes a list of pages (docs/AI_SEARCH_PLAN.md)."""

    KEY = INDEXNOW_TEST_KEY

    def test_the_main_host_serves_the_key(self):
        response = self.client.get(f'/{self.KEY}.txt', HTTP_HOST=MAIN)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), self.KEY)
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        self.assertEqual(response['X-Robots-Tag'], 'noindex')
        self.assertIn(f'Allow: /{self.KEY}.txt', self.client.get('/robots.txt', HTTP_HOST=MAIN).content.decode())

    def test_another_name_or_host_is_not_found(self):
        self.assertEqual(self.client.get(f'/{"j" * 32}.txt', HTTP_HOST=MAIN).status_code, 404)
        self.assertEqual(self.client.get(f'/{self.KEY}.txt', HTTP_HOST=PREVIEW).status_code, 404)

    @override_settings(INDEXNOW_KEY='')
    def test_without_a_key_there_is_no_file_and_no_rule(self):
        self.assertEqual(self.client.get(f'/{self.KEY}.txt', HTTP_HOST=MAIN).status_code, 404)
        self.assertNotIn('.txt', self.client.get('/robots.txt', HTTP_HOST=MAIN).content.decode())


@ON_MAIN
class SitemapTests(TestCase):

    def locations(self, response):
        root = ElementTree.fromstring(response.content)  # nosec B314 - the app's own sitemap, made in this test
        self.assertEqual(root.tag, f'{SITEMAP_NS}urlset')
        return [loc.text for loc in root.iter(f'{SITEMAP_NS}loc')]

    def test_it_names_the_public_pages_on_the_main_address(self):
        response = self.client.get('/sitemap.xml', HTTP_HOST=MAIN)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/xml')
        self.assertEqual(self.locations(response), [f'https://c-gate.app{path}' for path in PUBLIC])
        self.assertNotIn('X-Robots-Tag', response)

    def test_a_preview_names_the_main_address_too(self):
        response = self.client.get('/sitemap.xml', HTTP_HOST=PREVIEW)
        self.assertEqual(self.locations(response), [f'https://c-gate.app{path}' for path in PUBLIC])

    @override_settings(SITE_URL='')
    def test_with_no_site_url_it_uses_the_request_host(self):
        self.assertEqual(self.locations(self.client.get('/sitemap.xml')), [f'http://testserver{path}' for path in PUBLIC])

    @override_settings(MARKETING_SITE_ENABLED=False)
    def test_with_the_site_off_it_is_not_found(self):
        self.assertEqual(self.client.get('/sitemap.xml', HTTP_HOST=MAIN).status_code, 404)


@ON_MAIN
class RobotsHeaderTests(TestCase):
    """X-Robots-Tag: the public pages on the main host only."""

    def test_the_public_pages_may_be_indexed(self):
        for path in PUBLIC:
            response = self.client.get(path, HTTP_HOST=MAIN)
            self.assertEqual(response.status_code, 200, path)
            self.assertNotIn('X-Robots-Tag', response, path)

    def test_sign_in_and_password_reset_are_not_indexed(self):
        for path in (reverse('login'), reverse('password_reset')):
            response = self.client.get(path, HTTP_HOST=MAIN)
            self.assertEqual(response.status_code, 200, path)
            self.assertEqual(response['X-Robots-Tag'], 'noindex', path)

    def test_app_pages_are_not_indexed(self):
        # A visitor is sent to sign in; the redirect carries the header too.
        self.assertEqual(self.client.get('/horses/', HTTP_HOST=MAIN)['X-Robots-Tag'], 'noindex')
        self.client.force_login(make_user_with_access('yard', dashboard='full', horses='view'))
        for path in ('/', '/horses/'):
            response = self.client.get(path, HTTP_HOST=MAIN)
            # "/" can send a role to its own section page: a redirect needs the header too.
            self.assertIn(response.status_code, (200, 302), path)
            self.assertEqual(response['X-Robots-Tag'], 'noindex', path)

    def test_the_old_section_addresses_are_not_indexed(self):
        # The old feature pages go to their part of /features/ (15 December 2026).
        for path in ('/features/yard/', '/features/manage/', '/features/office/'):
            response = self.client.get(path, HTTP_HOST=MAIN)
            self.assertEqual(response.status_code, 301, path)
            self.assertEqual(response['X-Robots-Tag'], 'noindex', path)

    def test_another_host_is_never_indexed(self):
        for path in PUBLIC + (reverse('login'),):
            response = self.client.get(path, HTTP_HOST=PREVIEW)
            self.assertEqual(response['X-Robots-Tag'], 'noindex, nofollow', path)

    def test_the_host_is_compared_without_its_port_or_case(self):
        self.assertNotIn('X-Robots-Tag', self.client.get('/pricing/', HTTP_HOST='C-Gate.app:443'))

    @override_settings(MARKETING_SITE_ENABLED=False)
    def test_with_the_site_off_nothing_is_indexed(self):
        response = self.client.get('/privacy/', HTTP_HOST=MAIN)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['X-Robots-Tag'], 'noindex')

    @override_settings(SITE_URL='')
    def test_with_no_site_url_every_host_counts_as_main(self):
        self.assertNotIn('X-Robots-Tag', self.client.get('/pricing/', HTTP_HOST=PREVIEW))

    def test_static_files_on_the_main_host_are_not_hidden(self):
        middleware = SearchIndexMiddleware(lambda request: HttpResponse())
        factory = RequestFactory(HTTP_HOST=MAIN)
        self.assertNotIn('X-Robots-Tag', middleware(factory.get('/static/marketing/og-image.png')))
        self.assertEqual(middleware(factory.get('/sw.js'))['X-Robots-Tag'], 'noindex')
        preview = RequestFactory(HTTP_HOST=PREVIEW).get('/static/marketing/og-image.png')
        self.assertEqual(middleware(preview)['X-Robots-Tag'], 'noindex, nofollow')


@ON_MAIN
class PageHeadTests(TestCase):
    """Canonical address, titles, the share card and the Organization data."""

    def html(self, path, host=MAIN):
        return self.client.get(path, HTTP_HOST=host).content.decode()

    def test_the_canonical_address_is_on_the_main_host(self):
        for host in (MAIN, PREVIEW):
            for path in ('/', '/pricing/', '/contact/'):
                html = self.html(path, host)
                self.assertIn(f'<link rel="canonical" href="https://c-gate.app{path}">', html, (host, path))
                self.assertEqual(meta(html, 'property', 'og:url'), f'https://c-gate.app{path}', (host, path))

    @override_settings(SITE_URL='')
    def test_with_no_site_url_the_canonical_address_is_the_request_host(self):
        self.assertIn('<link rel="canonical" href="http://testserver/pricing/">', self.html('/pricing/', 'testserver'))

    def test_each_page_has_its_title_and_the_same_og_title(self):
        titles = {
            '/': 'Livery yard management software | EquiTab',
            '/pricing/': 'Pricing: livery yard software from £1.25 per horse a month | EquiTab',
            '/contact/': 'Get in touch | EquiTab',
            '/about/': 'About EquiTab: a horse CRM, built by those doing it | EquiTab',
            '/features/': 'Features: horses, owners, charges and invoices | EquiTab',
            '/xero-for-livery-yards/': 'Xero for livery yards: invoices and payments in sync | EquiTab',
            '/livery-yard-invoicing/': 'Livery yard invoicing software: monthly invoices in one click | EquiTab',
        }
        for path, title in titles.items():
            html = self.html(path)
            self.assertIn(f'<title>{title}</title>', html, path)
            self.assertEqual(meta(html, 'property', 'og:title'), title, path)

    def test_home_has_its_description(self):
        description = ('Yard management software and horse CRM for UK livery, racing, polo and stud yards: horses, '
                       'owners, invoices, costs and Xero. From £1.25 per horse a month.')
        html = self.html('/')
        self.assertEqual(meta(html, 'name', 'description'), description)
        self.assertEqual(meta(html, 'property', 'og:description'), description)

    def test_each_page_has_its_own_large_share_picture(self):
        pictures = {
            '/': 'og-image.png', '/pricing/': 'og/pricing.jpg', '/contact/': 'og/contact.jpg', '/about/': 'og/about.jpg',
            '/features/': 'og/yard.jpg',
            '/xero-for-livery-yards/': 'og/xero-for-livery-yards.jpg',
            '/livery-yard-invoicing/': 'og/livery-yard-invoicing.jpg',
            '/how-to-choose-livery-yard-software/': 'og/how-to-choose-livery-yard-software.jpg',
            '/livery-yard-spreadsheet/': 'og/livery-yard-spreadsheet.jpg',
            '/racing-yard-software/': 'og/racing-yard-software.jpg',
            '/polo-yard-software/': 'og/polo-yard-software.jpg',
            '/your-data/': 'og/your-data.jpg',
            '/horse-owner-updates/': 'og/horse-owner-updates.jpg',
            '/horse-co-ownership-billing/': 'og/horse-co-ownership-billing.jpg',
            '/help-centre/': 'og/help-centre.jpg',
            '/help-centre/feed/': 'og/help-centre.jpg',
        }
        for path, picture in pictures.items():
            html = self.html(path, PREVIEW)
            self.assertEqual(meta(html, 'property', 'og:image'), f'https://c-gate.app/static/marketing/{picture}', path)
            self.assertEqual(meta(html, 'property', 'og:image:width'), '1200')
            self.assertEqual(meta(html, 'property', 'og:image:height'), '630')
            self.assertTrue(meta(html, 'property', 'og:image:alt'))
            self.assertEqual(meta(html, 'name', 'twitter:card'), 'summary_large_image')

    def test_the_share_pictures_are_1200_by_630_and_small(self):
        from PIL import Image

        for name, kind in [('og-image.png', 'PNG')] + [(f'og/{page}.jpg', 'JPEG') for page in
                                                       ('pricing', 'contact', 'yard', 'manage', 'office',
                                                        'xero-for-livery-yards', 'livery-yard-invoicing',
                                                        'how-to-choose-livery-yard-software',
                                                        'livery-yard-spreadsheet', 'racing-yard-software',
                                                        'polo-yard-software', 'your-data', 'horse-owner-updates',
                                                        'horse-co-ownership-billing', 'help-centre')]:
            path = finders.find(f'marketing/{name}')
            self.assertIsNotNone(path, name)
            with Image.open(path) as picture:
                self.assertEqual(picture.size, (1200, 630), name)
                self.assertEqual(picture.format, kind, name)
            with open(path, 'rb') as file:
                self.assertLess(len(file.read()), 150 * 1024, name)

    def test_home_has_the_organization_data(self):
        blocks = JSON_LD.findall(self.html('/', PREVIEW))
        self.assertEqual(len(blocks), 1)
        self.assertEqual(json.loads(blocks[0]), {
            '@context': 'https://schema.org',
            '@type': 'Organization',
            'name': 'EquiTab',
            'legalName': 'EquiTab Limited',
            'url': 'https://c-gate.app/',
            'logo': 'https://c-gate.app/static/icons/icon-512.png',
            'description': 'Yard management software for UK livery, racing, polo and stud yards, with a link to Xero.',
            'areaServed': 'GB',
        })

    def test_the_contact_page_has_no_structured_data(self):
        self.assertNotIn('application/ld+json', self.html('/contact/'))
        html = self.html('/')
        self.assertNotIn('FAQPage', html)
        self.assertNotIn('SoftwareApplication', html)

    def test_pricing_has_its_questions_as_faq_data(self):
        from . import content

        blocks = [json.loads(block) for block in JSON_LD.findall(self.html('/pricing/', PREVIEW))]
        self.assertEqual([block['@type'] for block in blocks], ['FAQPage'])
        questions = blocks[0]['mainEntity']
        self.assertEqual([q['name'] for q in questions], [question for question, _ in content.PRICING_FAQ])
        self.assertEqual(questions[0]['acceptedAnswer'], {'@type': 'Answer', 'text': content.PRICING_FAQ[0][1]})

    @override_settings(MARKETING_VIDEO_URL='https://videos.example.com/v1')
    def test_a_search_page_has_its_films_and_its_questions(self):
        from . import content

        for slug, page in content.TOPIC_PAGES.items():
            blocks = JSON_LD.findall(self.html(f'/{slug}/', PREVIEW))
            films, faq = json.loads(blocks[0]), json.loads(blocks[1])
            self.assertEqual([film['@type'] for film in films], ['VideoObject'] * len(page['videos']), slug)
            self.assertEqual(faq['@type'], 'FAQPage', slug)
            self.assertEqual([q['name'] for q in faq['mainEntity']], [question for question, _ in page['faq']], slug)

    @override_settings(SITE_URL='https://c-gate.app/</script><script>alert(1)</script>')
    def test_a_site_url_cannot_add_a_script(self):
        html = self.html('/')
        self.assertNotIn('<script>alert(1)', html)
        data = json.loads(JSON_LD.findall(html)[0])
        self.assertEqual(data['url'], 'https://c-gate.app/</script><script>alert(1)</script>/')


@ON_MAIN
class SiteVerificationTests(TestCase):
    """The "HTML tag" proof for Search Console and Bing (GO_LIVE_CHECKLIST.md 8.3, 8.4)."""

    @override_settings(GOOGLE_SITE_VERIFICATION=' abc-123_XYZ ', BING_SITE_VERIFICATION='0F1E2D')
    def test_the_public_pages_carry_the_tags(self):
        for path in ('/', '/pricing/', '/features/'):
            html = self.client.get(path, HTTP_HOST=MAIN).content.decode()
            self.assertIn('<meta name="google-site-verification" content="abc-123_XYZ">', html, path)
            self.assertIn('<meta name="msvalidate.01" content="0F1E2D">', html, path)

    @override_settings(GOOGLE_SITE_VERIFICATION='', BING_SITE_VERIFICATION='')
    def test_no_tag_while_unset(self):
        html = self.client.get('/', HTTP_HOST=MAIN).content.decode()
        self.assertNotIn('site-verification', html)
        self.assertNotIn('msvalidate', html)

    @override_settings(GOOGLE_SITE_VERIFICATION='"><script>alert(1)</script>')
    def test_a_code_cannot_break_out_of_the_tag(self):
        html = self.client.get('/', HTTP_HOST=MAIN).content.decode()
        self.assertNotIn('<script>alert(1)</script>', html)
