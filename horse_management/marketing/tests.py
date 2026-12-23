"""The public marketing pages and the choice at ``/``."""

import re

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from core.roles_testutils import make_user_with_access

PAGES = ('marketing:pricing', 'marketing:about', 'marketing:contact')
OLD_PAGES = ('marketing:features',)


@override_settings(MARKETING_SITE_ENABLED=True)
class SiteOnTests(TestCase):

    def test_a_visitor_at_the_root_gets_the_home_page(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'marketing/home.html')
        self.assertIn('Cookie', response['Vary'])

    def test_the_privacy_page_links_a_visitor_back_to_home(self):
        # The footer of every public page links to it (Privacy, Cookies).
        self.assertIn('<a href="/" class="text-sm font-medium text-forest hover:text-sage underline tap-pad">Back to EquiTab home</a>',
                      self.client.get(reverse('privacy_policy')).content.decode())

    def test_a_signed_in_user_at_the_root_gets_the_dashboard(self):
        user = make_user_with_access('yard', dashboard='full')
        self.client.force_login(user)
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateNotUsed(response, 'marketing/home.html')
        self.assertTemplateUsed(response, 'dashboard.html')
        self.assertIn('Cookie', response['Vary'])

    def test_requests_from_inside_the_app_still_go_to_sign_in(self):
        """An ended session in the app, or the installed phone app, gets the sign-in page."""
        # htmx: SignInRedirectMiddleware turns the redirect into HX-Redirect.
        response = self.client.get('/', HTTP_HX_REQUEST='true')
        self.assertIn(reverse('login'), response['HX-Redirect'])
        response = self.client.get('/', HTTP_X_BACKGROUND='1')
        self.assertEqual(response.status_code, 302)
        response = self.client.get('/?source=app')
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])
        response = self.client.post('/')
        self.assertNotEqual(response.status_code, 200)

    def test_features_is_one_page_and_the_old_pages_go_to_its_parts(self):
        # Your request of 15 December 2026: one Features page, in the tile design of Home. The old pages go to
        # their part of it, for good, so links from search engines and other sites keep working.
        self.assertEqual(self.client.get(reverse('marketing:features')).status_code, 200)
        for old, part in (('yard', 'yard'), ('office', 'office'), ('manage', 'coming')):
            self.assertRedirects(self.client.get(f'/features/{old}/'), f'/features/#{part}', status_code=301,
                                 fetch_redirect_response=False)
        html = self.client.get('/').content.decode()
        self.assertNotIn('href="/#features"', html)
        self.assertNotIn('href="/features/yard/"', html)
        # The menu twice (wide and phone), "See all the features" and the CRM panel's link go to the page,
        # and so does "See more"; the footer goes to its parts.
        self.assertEqual(html.count('href="/features/" class="'), 4)
        self.assertIn('<a class="tl-more-go" href="/features/">', html)
        for part in ('yard', 'office', 'coming'):
            self.assertIn(f'href="/features/#{part}"', html)
        self.assertIn('See all the features', html)
        self.assertIn('aria-current="page">Features', self.client.get('/features/').content.decode())
        self.assertIn('aria-current="true">Features', self.client.get('/xero-for-livery-yards/').content.decode())

    def test_home_says_horse_crm_and_who_does_what(self):
        # "A horse CRM for your whole yard" keeps its words (your request of 16 December 2026), and
        # shows each role with its own tasks (content.CRM_ROLES, _crm_reels.html).
        from .content import CRM_ROLES

        html = self.client.get('/').content.decode()
        self.assertIn('The horse CRM for your yard: manage quicker, get paid faster', html)
        self.assertIn('A horse CRM for your whole yard', html)
        self.assertIn('EquiTab keeps every horse, owner, job and bill in one place, and does the admin from the '
                      'records.', html)
        self.assertIn('data-crm-toggle', html)
        reel = html[html.index('data-crm-reel="tasks"'):]
        reel = reel[:reel.index('data-crm-toggle')]
        for role in CRM_ROLES:
            self.assertIn(escape(role['name']), html)
            for words, _tag in role['tasks']:
                # In the plain list, and in the reel as a row of its own role: the reels pair by data-role.
                self.assertIn(escape(words), html)
                self.assertIn(f'<div class="crm-row" data-role="{role["key"]}"><span class="crm-chip">{escape(words)}', reel)

    def test_the_crm_section_has_the_app_on_a_small_phone(self):
        # Under the CRM's words, a small phone like the owner's bill under the finance year (your request of
        # 17 December 2026; _crm_phone.html): the app in words beside it, the phone for the eye only, its
        # caption for a screen reader, a pause button, and the filled form without the script.
        from .content import CRM_PHONE

        html = self.client.get('/').content.decode()
        section = html[html.index('id="about"'):]
        section = section[:section.index('</section>')]
        self.assertIn(escape(CRM_PHONE['title']), section)
        self.assertIn(escape(CRM_PHONE['line']), section)
        self.assertIn('class="cp-fig sheet form filled" data-cp aria-labelledby="cp-caption"', section)
        self.assertIn('<div class="cp-phone" aria-hidden="true">', section)
        self.assertIn(escape(CRM_PHONE['caption']), section)
        self.assertIn('data-cp-toggle', section)
        for name, place, _tone in CRM_PHONE['rows']:
            self.assertIn(f'<b>{name}</b><small>{place}</small>', section)
        for name in ('row', 'record', 'charge', 'service', 'send'):
            self.assertEqual(section.count(f'data-cp-at="{name}"'), 1)
        self.assertIn('js/crm_phone.js', html)

    def test_home_shows_the_finance_year_after_the_crm(self):
        # The bookkeeping and finances service (your request of 16 December 2026; _finance_year.html):
        # after the CRM section, the four parts of the service in words, and each job our team does, marked in its
        # months. No prices and no figures in it.
        from .content import FINANCES

        html = self.client.get('/').content.decode()
        self.assertLess(html.index('id="about"'), html.index('id="finances"'))
        section = html[html.index('id="finances"'):]
        section = section[:section.index('</section>')]
        self.assertIn(escape(FINANCES['heading']), section)
        for title, line, tag in FINANCES['parts']:
            self.assertIn(escape(title), section)
            self.assertIn(escape(line), section)
        # The owner portal is not out yet (core.models: roadmap phase 2), so it, and only it, says "Soon".
        self.assertEqual([title for title, _line, tag in FINANCES['parts'] if tag == 'soon'], ['Owner portal'])
        self.assertEqual(section.count('class="crm-tag"'), 2)
        self.assertIn('href="/contact/?topic=finances"', section)
        for name, often, months in FINANCES['jobs']:
            self.assertTrue(months and all(1 <= m <= 12 for m in months))
            self.assertIn(f'{escape(name)}: {often.lower()}.', section)
        self.assertEqual(section.count('fy-cell is-on'), sum(len(months) for _n, _o, months in FINANCES['jobs']))
        # Under the year, the owner's portal on a phone (your request of 16 December 2026): the portal in words,
        # tagged "Soon", and the example bill of the Payment portal demo, each charge on its own line. The bill's
        # amounts are the only figures: none in the words or the year.
        from .content import SD_PORTAL
        phone = section[section.index('class="fyp-phone"'):]
        self.assertIn(escape(FINANCES['portal']['line']), section)
        for what, when, amount in SD_PORTAL['lines']:
            self.assertIn(f'<span>{escape(what)}<small>{when}</small></span><b>{amount}</b>', phone)
        self.assertIn(SD_PORTAL['total'], phone)
        self.assertNotIn('£', section[:section.index('class="fyp-phone"')])
        self.assertIn('js/finance_year.js', html)
        # It is EquiTab's work (docs/EQUITAB_BRAND.md): EquiTab's colours, its Cream logo and the line that says it
        # is EquiTab's over the heading, and its horse mark on the owner's bill.
        from .content import EQUITAB
        self.assertIn('class="hm-teal is-equitab', html[html.index('id="finances"') - 60:html.index('id="finances"') + 60])
        self.assertIn('brand/equitab/equitab-logo-horizontal-reverse.svg" alt="EquiTab"', section)
        self.assertIn(escape(EQUITAB['parts']['finance']), section)
        self.assertLess(section.index('equitab-logo-horizontal-reverse.svg'), section.index(escape(FINANCES['heading'])))
        self.assertIn('brand/equitab/equitab-mark.svg#mark', phone)

    def test_the_roles_cover_the_yard_and_their_tags_are_true(self):
        # Vet and farrier are roles (your request of 16 December 2026). "Soon" is only for Training and
        # Breeding, and "Add-on" only for the four parts of the Finances & payroll service.
        from .content import COMING, CRM_ROLES, OFFERS

        names = [role['name'] for role in CRM_ROLES]
        for name in ('Yard owner', 'Yard manager', 'Groom', 'Horse owner', 'Vet', 'Farrier', 'Bookkeeper'):
            self.assertIn(name, names)
        self.assertEqual(len({role['key'] for role in CRM_ROLES}), len(CRM_ROLES))
        soon_icons = {item['icon'] for item in COMING}
        add_ons = [words for role in CRM_ROLES for words, tag in role['tasks'] if tag == 'add-on']
        self.assertEqual(len(add_ons), len(OFFERS['finances']['nodes']))
        for role in CRM_ROLES:
            self.assertGreaterEqual(len(role['tasks']), 3)
            for _words, tag in role['tasks']:
                self.assertIn(tag, ('', 'soon', 'add-on'))
                if tag == 'soon':
                    self.assertIn(role['icon'], soon_icons)

    def test_the_pages_have_their_simple_motion_hooks(self):
        # js/marketing.js "Simple motion": parts rise into place once; nothing is hidden without the script
        # (the hiding needs .mk-reveal-on, which only the script adds).
        home = self.client.get('/').content.decode()
        self.assertGreaterEqual(home.count('data-reveal-group'), 1)
        self.assertNotIn('mk-reveal-on', home)
        pricing = self.client.get(reverse('marketing:pricing')).content.decode()
        self.assertIn('class="grid gap-4 md:grid-cols-3 md:gap-5" data-reveal-group', pricing)
        contact = self.client.get(reverse('marketing:contact')).content.decode()
        self.assertIn('data-contact-form', contact)
        self.assertIn('<span data-send-label>Send</span>', contact)

    def test_training_is_about_work_races_and_fitness_not_charges(self):
        # Your words of 9 December 2026: Training tracks work, race entries, fitness and condition.
        home = self.client.get('/').content.decode()
        manage = self.client.get('/features/').content.decode()
        # Home no longer has the Training stop in "See it working" (15 December 2026); the Features page says it.
        self.assertIn('Enter horses in races', manage)
        for html in (home, manage):
            self.assertNotIn('Work charged to the owner', html)
        self.assertIn('Track fitness and condition', manage)

    def test_no_page_shows_a_template_note(self):
        # A {# ... #} note on more than one line shows as text (it did in the footer, 9 December 2026).
        for path in ('/', '/about/', '/pricing/', '/contact/', '/features/', '/xero-for-livery-yards/',
                     '/how-to-choose-livery-yard-software/'):
            html = self.client.get(path).content.decode()
            self.assertNotIn('{#', html, path)
            self.assertNotIn('{% comment', html, path)

    def test_the_tab_row_holds_its_hidden_words(self):
        # The tabs' hidden "(coming soon)" words are absolute: the row must be positioned, or they sit past its
        # end and make Home wider than a phone (static/css/marketing.input.css, .mk-tabline).
        from django.conf import settings

        css = (settings.BASE_DIR / 'static' / 'css' / 'marketing.input.css').read_text()
        self.assertIn('.mk-tabline { position: relative;', css)

    def test_contact_answers_the_worries_about_moving(self):
        # Your words of 9 December 2026: no numbered steps; how we help with the data move, set-up, a
        # meeting in person, data safety and help.
        from .content import CONTACT_SUPPORT

        page = self.client.get('/contact/').content.decode()
        self.assertIn('We make the move to EquiTab easy', page)
        for _icon, title, _line in CONTACT_SUPPORT:
            self.assertIn(title, page)
        self.assertNotIn('What happens next', page)
        self.assertNotIn('We read your message', page)
        # A short page: Phone and Number of horses share a row on a phone.
        self.assertIn('grid grid-cols-2 items-end', page)

    def test_a_design_partner_link_sets_the_topic(self):
        from .models import ContactMessage

        page = self.client.get('/contact/?topic=partner').content.decode()
        self.assertIn('Use Training and Breeding first', page)
        self.assertIn('name="topic" value="partner"', page)
        self.assertNotIn('Use Training and Breeding first', self.client.get('/contact/').content.decode())
        self.client.post('/contact/', {'topic': 'partner', 'name': 'Ann Lee', 'email': 'ann@example.com'})
        self.assertEqual(ContactMessage.objects.get().topic, ContactMessage.Topic.PARTNER)

    def test_the_finances_link_sets_the_topic(self):
        # Home's Finances & payroll panel: "Ask about finances" (content.OFFERS).
        from .models import ContactMessage

        page = self.client.get('/contact/?topic=finances').content.decode()
        self.assertIn('We keep your books', page)
        self.assertIn('name="topic" value="finances"', page)
        self.assertNotIn('We keep your books', self.client.get('/contact/').content.decode())
        self.client.post('/contact/', {'topic': 'finances', 'name': 'Ann Lee', 'email': 'ann@example.com'})
        self.assertEqual(ContactMessage.objects.get().topic, ContactMessage.Topic.FINANCES)

    def test_the_film_section_heading(self):
        # "See it working": the feature tiles (your request of 15 December 2026), in place of the 3 acts.
        from .content import TILES

        html = self.client.get('/').content.decode()
        self.assertIn(escape(TILES['heading']), html)
        self.assertNotIn('One record for the yard', html)
        # The earlier heading and lead are back (your request of 16 December 2026).
        self.assertEqual(TILES['heading'], 'Automate your office – use a platform that works for everyone')
        self.assertIn(escape(TILES['lead']), html)
        self.assertNotIn('See each part working', html)

    def test_each_home_tile_shows_its_own_picture(self):
        # Each main tile shows the part of its demo that shows it best (your request of 16 December 2026):
        # the map for Stables and fields, the owner in her racing colours for Owners, and so on.
        from django.contrib.staticfiles import finders

        from .content import TILES

        html = self.client.get('/').content.decode()
        cards = [tile['card'] for tile in TILES['tiles']]
        self.assertEqual(len(set(cards)), len(cards))
        for tile in TILES['tiles']:
            self.assertTrue(finders.find(tile['card']), tile['card'])
            self.assertIn(f'/static/{tile["card"]}', html)
        self.assertEqual(TILES['tiles'][1]['card'], 'marketing/tiles/locations.webp')
        self.assertEqual(TILES['tiles'][2]['card'], 'marketing/tiles/updates.webp')
        # Finance and invoices is EquiTab's work: it has EquiTab's class (docs/EQUITAB_BRAND.md).
        self.assertEqual(html.count('class="tl-tile has-card"') + html.count('class="tl-tile has-card is-equitab"'),
                         len(TILES['tiles']))

    def test_the_hero_has_no_button_or_price(self):
        # On a phone, the walk through the app comes up sooner: the header has "Get in touch".
        html = self.client.get('/').content.decode()
        hero = html[html.index('aria-labelledby="hero-title"'):html.index('</section>', html.index('hero-title'))]
        self.assertNotIn('mk-btn', hero)
        self.assertNotIn('/pricing/', hero)
        self.assertIn('Free 2-month trial', hero)

    def test_the_hero_shows_the_racing_yard_in_3d_on_a_laptop(self):
        # On a laptop, the yard in 3D is under the headline (your request of 16 December 2026). The page
        # does not ask for the scene (about 230 KB compressed): js/home_yard.js loads it after the page,
        # and only on a big screen with WebGL. Until then, and if WebGL fails, a still picture shows.
        from django.contrib.staticfiles import finders

        html = self.client.get('/').content.decode()
        hero = html[html.index('aria-labelledby="hero-title"'):html.index('</section>', html.index('hero-title'))]
        self.assertIn('data-yard-stage data-yard-src="/static/marketing/yard/yard.js?v=', hero)
        self.assertNotIn('<script src="/static/marketing/yard/yard.js', html)
        # The still at 1x, 1.5x and 2x (tools/make_image_sizes.py): a 1x screen downloads the 1920 copy.
        self.assertRegex(hero, r'<source media="\(min-width: 1024px\) and \(min-height: 600px\)" '
                               r'srcset="/static/marketing/yard/yard-still-1920w\.webp\?v=\w+ 1920w, '
                               r'/static/marketing/yard/yard-still-2880w\.webp\?v=\w+ 2880w, '
                               r'/static/marketing/yard/yard-still\.webp\?v=\w+ 3840w" sizes="100vw"')
        # The preload asks for the same copy as the <source>, so it is not downloaded twice.
        self.assertIn('imagesrcset="/static/marketing/yard/yard-still-1920w.webp', html)
        self.assertIn('data-band="1" data-theme="page" data-hotspots="0" data-query="0"', hero)
        # A screen reader hears what the scene shows; the scene itself is one picture.
        self.assertRegex(hero, r'class="hm-yard-scene" role="img" aria-label="[^"]+"')
        # It moves for more than 5 seconds, so it has a pause button (WCAG 2.2.2). The scene shows it.
        self.assertIn('data-yard-play data-label-pause="Pause the animation" data-label-play="Play the animation"',
                      hero)
        # The head decides before the first paint, with the same test as js/home_yard.js.
        self.assertIn("classList.add('yard-3d')", html)
        self.assertIn("m('(min-width: 1024px) and (min-height: 600px)')", html)
        self.assertIn('/static/js/home_yard.js', html)
        for path in ('marketing/yard/yard.js', 'marketing/yard/yard-still.webp', 'js/home_yard.js'):
            self.assertTrue(finders.find(path), path)
        # Phones and tablets see the yard as a picture (test_the_hero_shows_the_yard_as_a_picture_on_a_phone).
        self.assertIn('class="hm-yard-phone"', hero)

    def test_the_about_page_tells_how_cgate_started(self):
        from .content import ABOUT

        html = self.client.get(reverse('marketing:about')).content.decode()
        self.assertIn('A horse CRM, built by those doing it', html)
        # Why we built it, in plain words.
        self.assertIn('We manage a farm across two locations', html)
        self.assertIn('We could pay someone to do the admin, or build a system to do it.', html)
        # What it does for a yard: the results.
        for _icon, result, _short, how in ABOUT['results']:
            self.assertIn(result, html)
            self.assertIn(escape(how), html)
        for result in ('Get paid faster', 'Track expenses', 'Keep the team aligned', 'Keep owners informed'):
            self.assertIn(result, html)
        self.assertIn('How we work with you', html)
        # In the style of notion.com (your request of 11 December 2026): your farm photos, small, in one even
        # row, each with words for a screen reader and no caption; and three facts in large type.
        from django.conf import settings
        for file, alt, _width, _height in ABOUT['photos']:
            self.assertIn(f'/static/marketing/about/{file}', html)
            self.assertTrue((settings.BASE_DIR / 'static' / 'marketing' / 'about' / file).exists(), file)
            self.assertIn(f'alt="{escape(alt)}"', html)
        self.assertNotIn('<figcaption', html)
        # Live numbers from our own yard: an empty yard has none above 0, so the section is not shown.
        self.assertNotIn('Live from our own yard on EquiTab', html)
        self.assertNotIn('_page_intro', html)
        # The menu marks it, and Home links to it.
        self.assertRegex(html, r'href="/about/"[^>]*aria-current="page"')
        self.assertIn('href="/about/"', self.client.get('/').content.decode())

    def test_home_holds_the_features_and_about_sections(self):
        from .content import MOBILE

        html = self.client.get('/').content.decode()
        for key in ['features', 'about']:
            self.assertIn(f'id="{key}"', html)
        # Racing yards (13 December 2026): the hero links to their page, and no demo shows Training as out.
        # The hero's racing yards link and 'We set you up' line came off on 17 December 2026 (kept in a comment).
        self.assertNotIn('Run a racing yard? See your barns and owners in EquiTab', html)
        self.assertNotIn('We set you up and move your data in ·', html)
        self.assertNotIn('lot board', html.lower())
        self.assertIn('2 owner updates to send', html)
        # "In the yard, on your phone" (your request of 11 December 2026) is in place of Yard and Office and
        # "One record, used everywhere": the app's phone screens, a groom's charge request sent to the Office.
        self.assertIn('In the yard, on your phone', html)
        self.assertNotIn('One record, used everywhere', html)
        self.assertNotIn('data-joins', html)
        for words in ('Request charge for Fern', 'Send to the Office', 'Office · To approve',
                      'Charge of £4.50 for Fern sent to the Office to approve.'):
            self.assertIn(escape(words), html)
        # It plays round and round, so it has a pause button (WCAG 2.2.2); a screen reader hears what it shows.
        self.assertIn('data-mob-toggle', html)
        self.assertIn('Pause the demo', html)
        self.assertIn(escape(MOBILE['caption']), html)
        for _icon, title, line in MOBILE['points']:
            self.assertIn(escape(title), html)
            self.assertIn(escape(line), html)
        # Training and Breeding are not out. On Home, "See more" names them as coming soon (15 December 2026);
        # on the Features page each is a tile marked "Coming soon", with no demo to open. The design partner
        # link (_coming_next.html) is on About; Home keeps its CRM section short (your request of 16 December 2026).
        self.assertNotIn('<span class="tl-badge">Coming soon</span>', html)
        self.assertIn('<span class="tl-more-soon">Training</span>', html)
        self.assertNotIn('aria-label="See Training working"', html)
        features = self.client.get('/features/').content.decode()
        self.assertEqual(features.count('<span class="tl-badge">Coming soon</span>'), 2)
        self.assertNotIn('aria-label="See Training working"', features)
        # Door tags are for racing yards only (a new yard has racing off), and its tile says so.
        self.assertEqual(features.count('<span class="tl-badge is-for">Racing yards</span>'), 1)
        self.assertIn('Door tags, for racing yards', html)
        self.assertNotIn('href="/contact/?topic=partner"', html)
        self.assertNotIn('data-ped ', html)
        self.assertIn('href="/contact/?topic=partner"', self.client.get(reverse('marketing:about')).content.decode())
        self.assertNotIn('build partner', html)
        self.assertIn('The horse CRM for your yard: manage quicker, get paid faster, and keep your team and owners informed.', html)
        # No template texture, labels or scroll effects (docs/DESIGN_REVIEW.md).
        for old in ('pattern id=', 'mk-reveal', 'mk-fade-in', 'Livery yard management</p>'):
            self.assertNotIn(old, html)
        self.assertNotIn('QuickBooks', html)  # Not built: the site must not say it.

    def test_the_hero_shows_the_yard_as_a_picture_on_a_phone(self):
        from .content import EQUITAB, OFFERS

        html = self.client.get('/').content.decode()
        hero = html[html.index('id="hero-title"'):html.index('id="offers"')]
        # Phones, tablets and screens without WebGL see the same racing yard as the laptop, as a picture
        # (your request of 17 December 2026), in place of "Location to Horse View".
        self.assertIn('class="hm-yard-phone" role="img" aria-label="A racing yard', hero)
        self.assertRegex(hero, r'srcset="/static/marketing/yard/yard-phone-780w\.webp\?v=\w+ 780w, '
                               r'/static/marketing/yard/yard-phone\.webp\?v=\w+ 1170w"')
        self.assertNotIn('data-l2h', hero)
        # Every word on the page is invented. No name from the yard's own screens: its horses, owners,
        # farm, roads, villages or the person signed in. Only the registered office in the footer is real:
        # UK law asks for it (content.EQUITAB "company").
        invented = html.replace(EQUITAB['company']['office'], '')
        for real in ('Lightening', 'Punk Rock', 'Ainsley', 'Snoop', 'Melinda', 'Indigo', 'Connor', 'Tamara',
                     'Nick May', 'Osbourne', 'Menard', 'Land Force', 'Holy Roman', 'Colgate', 'Ham Road',
                     'Ham Hill', 'Cheltenham', 'Cotswold', 'Charlton', 'Whittington', 'Dowdeswell', 'Alastair',
                     'Palmer', 'gmail'):
            self.assertNotIn(real, invented, real)
        # Under the hero, the two things we offer (your requests of 15 and 16 December 2026): the CRM and the
        # Finances & payroll service, each a panel with a diagram, a title and one line, as one flow. The
        # heading says that each helps the other; under it, the visit changes, with a pause button, and a
        # screen reader hears the whole sentence once.
        from .content import INVOICE_VISITS
        offers = html[html.index('id="offers"'):html.index('id="tiles"')]
        self.assertIn('Better records make better books', offers)
        self.assertEqual(INVOICE_VISITS[:4], ['farrier', 'vet', 'dentist', 'chiro'])
        self.assertIn('From a farrier, vet, dentist, chiro, physio or saddler visit to a paid invoice', offers)
        self.assertIn(f'data-rotate="{"|".join(INVOICE_VISITS)}">farrier</span> visit to a paid invoice', offers)
        self.assertNotIn('data-hero-demo', html)
        self.assertEqual(html.count('data-rotate-toggle aria-pressed="false" hidden'), 2)
        self.assertEqual(offers.count('<article class="of-tile'), 2)
        self.assertEqual(offers.count('data-of-flow'), 1)
        self.assertIn(escape(OFFERS['heading']), offers)
        for key in ('crm', 'finances'):
            self.assertIn(escape(OFFERS[key]['title']), offers)
            self.assertIn(escape(OFFERS[key]['line']), offers)
            for label, *_ in OFFERS[key]['nodes']:
                self.assertIn(escape(label), offers)
        # The bridge joins the CRM's Invoices to the paid invoices in Finances, at the same height.
        self.assertIn('class="of-node is-out"', offers)
        self.assertIn('Invoices paid', offers)
        self.assertIn('class="of-bridge" aria-hidden="true"', offers)
        # The three results, in words, in the order the flow reaches them.
        for title, line in OFFERS['results']:
            self.assertIn(escape(title), offers)
            self.assertIn(escape(line), offers)
        self.assertIn('Service add-on', offers)
        # No logo over the panels: the header already shows EquiTab (your request of 17 December 2026).
        self.assertNotIn('of-brand', offers)
        self.assertNotIn('equitab-logo', offers)
        self.assertNotIn('c-gate-logo', html)
        # The diagrams are for the eye only: the title and the line say what each offer is.
        self.assertEqual(offers.count('class="of-panel" aria-hidden="true"'), 2)
        self.assertIn('href="/features/"', offers)
        self.assertIn('href="/contact/?topic=finances"', offers)
        # The header is white on every page now: there is no dark hero for it to sit on.
        self.assertNotIn('data-over-hero', html)

    def test_the_about_page_counts_our_own_yard_live(self):
        from datetime import timedelta

        from django.core.cache import cache
        from django.utils import timezone

        from core.models import Horse, Location, Owner, Placement, RateType

        from .stats import CACHE_KEY, about_stats

        # Two sites with horses on them now, one site with none; one barn; three horses, one of them gone.
        owner = Owner.objects.create(name='Jo')
        rate = RateType.objects.create(name='Grass livery', daily_rate=5)
        start = timezone.localdate() - timedelta(days=10)
        for name, site, kind in (('Top Field', 'Hill Farm', 'field'), ('Main Barn', 'Brook Lodge', 'barn')):
            place = Location.objects.create(name=name, site=site, location_type=kind)
            horse = Horse.objects.create(name=f'Horse at {name}')
            Placement.objects.create(horse=horse, owner=owner, location=place, rate_type=rate, start_date=start)
        Location.objects.create(name='Spare Field', site='Meadow End', location_type='field')
        Horse.objects.create(name='Gone Home', is_active=False)
        cache.delete(CACHE_KEY)
        stats = dict((words, number) for number, words in about_stats())
        self.assertEqual(stats['sites'], 2)       # Meadow End has no horses: it is not counted.
        self.assertEqual(stats['barn'], 1)        # One barn: "barn", not "barns".
        self.assertEqual(stats['fields'], 2)      # Every field, also the spare one with no horses.
        self.assertEqual(stats['horses on EquiTab'], 3)  # Every horse ever, also the one that left.
        self.assertEqual(stats['owner'], 1)
        # No health records and no invoices yet: a 0 does not show that EquiTab is in use, so it is not shown.
        self.assertNotIn('health records', stats)
        self.assertNotIn('invoices generated', stats)
        html = self.client.get(reverse('marketing:about')).content.decode()
        self.assertIn('Live from our own yard on EquiTab', html)
        # Where the numbers come from, and how old they can be (the cache is one hour).
        self.assertIn('Counted from our live database. Updated every hour.', html)
        self.assertIn('data-count="3">3</span><span', html)
        for words in ('sites', 'barn', 'fields', 'horses on EquiTab', 'owner'):
            self.assertIn(f'>{words}</span>', html)
        cache.delete(CACHE_KEY)

    def test_the_heading_names_each_kind_of_yard(self):
        from .content import HERO_YARDS

        html = self.client.get('/').content.decode()
        # A screen reader hears the whole list once; the changing word is hidden from it.
        self.assertIn('<span class="sr-only">Yard management software for livery yards, racing yards, polo yards and '
                      'studs</span>', html)
        self.assertIn(f'data-rotate="{"|".join(HERO_YARDS)}">livery yards</span>', html)
        # It goes round and round, so it needs a pause button (WCAG 2.2.2). The script shows it.
        self.assertRegex(html, r'<button type="button" data-rotate-toggle aria-pressed="false" hidden')
        self.assertIn('Pause the changing words', html)

    def test_each_page_opens_for_a_visitor(self):
        for name in PAGES:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_the_pages_carry_sign_in_at_the_top_and_no_app_scripts(self):
        for url in ['/'] + [reverse(name) for name in PAGES]:
            html = self.client.get(url).content.decode()
            header = html.split('<header', 1)[1].split('</header>', 1)[0]
            self.assertIn(f'href="{reverse("login")}"', header, url)
            self.assertIn('>Sign in</a>', header, url)
            self.assertNotIn('app.bundle.js', html, url)
            self.assertNotIn('htmx', html, url)
            self.assertNotIn('alpine', html.lower(), url)
            self.assertIn('js/marketing.js', html, url)
            self.assertIn('css/marketing.css', html, url)
            self.assertNotIn('css/styles.css', html, url)
            self.assertEqual(html.count('<h1'), 1, url)
            self.assertIn('property="og:title"', html, url)
            self.assertIn(f'rel="canonical" href="http://testserver{url}"', html, url)

    def test_get_in_touch_shows_at_every_width_and_sign_in_moves_to_the_phone_menu(self):
        """A phone has room for one button beside the menu: "Get in touch" (the Contact page)."""
        html = self.client.get(reverse('marketing:pricing')).content.decode()
        header = html.split('<header', 1)[1].split('</header>', 1)[0]
        bar, menu = header.split('id="site-menu"', 1)
        touch = re.findall(rf'<a href="{reverse("marketing:contact")}" class="([^"]*)" >Get in touch</a>', bar)
        self.assertEqual(len(touch), 1)
        self.assertNotIn('hidden', touch[0].split())
        self.assertIn('h-11', touch[0].split())                             # 44 px, for a finger
        self.assertIn('bg-forest', touch[0].split())
        # No "Ask for a demo" and no "Contact" link: the button is the way to the Contact page.
        self.assertNotIn('Ask for a demo', header)
        self.assertNotIn('>Contact</a>', header)
        sign_in = re.search(rf'<a href="{reverse("login")}" class="([^"]*)">Sign in</a>', bar).group(1).split()
        self.assertIn('hidden', sign_in)                                    # not on a phone ...
        self.assertIn('sm:inline-flex', sign_in)                            # ... from 640 px
        in_menu = re.search(rf'<a href="{reverse("login")}" class="([^"]*)">Sign in</a>', menu).group(1).split()
        self.assertIn('sm:hidden', in_menu)                                 # the phone menu has it instead

    def test_a_signed_in_user_on_a_marketing_page_is_offered_the_app(self):
        self.client.force_login(make_user_with_access('yard2', dashboard='full'))
        html = self.client.get(reverse('marketing:pricing')).content.decode()
        header = html.split('</header>', 1)[0]
        open_app = re.search(r'<a href="/" class="([^"]*)">Open EquiTab</a>', header).group(1).split()
        self.assertNotIn('hidden', open_app)                                # on a phone too
        self.assertNotIn('>Sign in</a>', header)

    def test_the_sign_in_page_links_back_home(self):
        html = self.client.get(reverse('login')).content.decode()
        # The app's sign-in page is not changed by the EquiTab rebrand (17 December 2026).
        self.assertIn('Back to EquiTab home', html)

    def test_the_pages_only_answer_get(self):
        self.assertEqual(self.client.post(reverse('marketing:pricing')).status_code, 405)


@override_settings(MARKETING_SITE_ENABLED=False)
class SiteOffTests(TestCase):
    """Off (the default): everything is as it was before the site.

    The switch is set off here, so these pass when it is on in the environment.
    """

    def test_a_visitor_at_the_root_goes_to_sign_in(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_the_pages_are_not_found(self):
        for name in PAGES + OLD_PAGES:
            self.assertEqual(self.client.get(reverse(name)).status_code, 404, name)

    def test_the_sign_in_page_has_no_home_link(self):
        self.assertNotIn('Back to EquiTab home', self.client.get(reverse('login')).content.decode())
        self.assertNotIn('Back to EquiTab home', self.client.get(reverse('privacy_policy')).content.decode())


GOOD_POST = {
    'topic': 'demo', 'name': 'Sam Rider', 'email': 'sam@example.com', 'phone': '',
    'horses': '22', 'message': 'Line one\nLine <two>',
}


@override_settings(
    MARKETING_SITE_ENABLED=True, MARKETING_CONTACT_EMAIL='team@example.com',
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', MARKETING_CONTACT_LIMIT_PER_HOUR=3,
)
class ContactFormTests(TestCase):

    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def test_a_message_is_saved_and_emailed_to_the_team(self):
        from django.core import mail

        from .models import ContactMessage

        response = self.client.post(reverse('marketing:contact'), GOOD_POST)
        self.assertRedirects(response, reverse('marketing:contact') + '?sent=1')
        message = ContactMessage.objects.get()
        self.assertEqual((message.name, message.horses, message.topic), ('Sam Rider', 22, 'demo'))
        self.assertIsNotNone(message.emailed_at)
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ['team@example.com'])
        self.assertEqual(email.reply_to, ['sam@example.com'])
        html = email.alternatives[0][0]
        self.assertIn('Line one<br>Line &lt;two&gt;', html)
        self.assertIn("Thanks, we've got your message", self.client.get(response['Location']).content.decode())

    def test_without_a_team_address_the_message_is_still_saved(self):
        from django.core import mail

        from .models import ContactMessage

        with self.settings(MARKETING_CONTACT_EMAIL=''):
            self.client.post(reverse('marketing:contact'), GOOD_POST)
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertIsNone(ContactMessage.objects.get().emailed_at)
        self.assertEqual(mail.outbox, [])

    def test_the_page_promises_a_reply_within_1_working_day(self):
        self.assertIn('We reply within 1 working day', self.client.get(reverse('marketing:contact')).content.decode())
        sent = self.client.get(reverse('marketing:contact') + '?sent=1').content.decode()
        self.assertIn('We reply by email within 1 working day.', sent)

    def test_how_they_found_cgate_is_saved_and_emailed(self):
        from django.core import mail

        from .models import ContactMessage

        self.client.post(reverse('marketing:contact'), {**GOOD_POST, 'found_via': 'ai'})
        self.assertEqual(ContactMessage.objects.get().found_via, 'ai')
        self.assertIn('<strong>Found us through:</strong> An AI assistant, like ChatGPT, Copilot or Gemini',
                      mail.outbox[0].alternatives[0][0])

    def test_how_they_found_cgate_is_optional_and_from_the_list(self):
        from django.core import mail

        from .models import ContactMessage

        html = self.client.get(reverse('marketing:contact')).content.decode()
        self.assertIn('How did you find EquiTab? (optional)', html)
        self.assertIn('<option value="" selected>Choose one</option>', html)
        self.client.post(reverse('marketing:contact'), GOOD_POST)
        self.assertEqual(ContactMessage.objects.get().found_via, '')
        self.assertNotIn('Found us through', mail.outbox[0].alternatives[0][0])
        response = self.client.post(reverse('marketing:contact'), {**GOOD_POST, 'found_via': 'a friend'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_a_failed_email_keeps_the_message(self):
        from unittest import mock

        from .models import ContactMessage

        with mock.patch('notifications.mail._Message.send', side_effect=OSError('smtp down')), \
                self.assertLogs('marketing.views', 'ERROR'):
            response = self.client.post(reverse('marketing:contact'), GOOD_POST)
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(ContactMessage.objects.get().emailed_at)

    def test_only_name_and_email_are_needed(self):
        from .models import ContactMessage

        response = self.client.post(reverse('marketing:contact'), {})
        self.assertEqual(response.status_code, 400)
        html = response.content.decode()
        self.assertIn('Enter your name.', html)
        self.assertIn('aria-invalid="true"', html)
        self.assertEqual(ContactMessage.objects.count(), 0)
        # A short form: no topic question, no yard name and no box to tick.
        form = self.client.get(reverse('marketing:contact')).content.decode()
        for gone in ('What can we help with?', 'Yard name', 'type="checkbox"'):
            self.assertNotIn(gone, form)
        self.assertIn('We use your details only to reply to you.', form)
        # With no topic, a message is a demo request.
        self.client.post(reverse('marketing:contact'), {'name': 'Sam', 'email': 'sam@example.com'})
        self.assertEqual(ContactMessage.objects.get().topic, 'demo')

    def test_a_bot_that_fills_the_hidden_field_is_thanked_and_ignored(self):
        from django.core import mail

        from .models import ContactMessage

        response = self.client.post(reverse('marketing:contact'), {**GOOD_POST, 'website': 'http://spam'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertEqual(mail.outbox, [])

    def test_too_many_messages_from_one_address_are_refused(self):
        from .models import ContactMessage

        for _ in range(3):
            self.client.post(reverse('marketing:contact'), GOOD_POST)
        response = self.client.post(reverse('marketing:contact'), GOOD_POST)
        self.assertEqual(response.status_code, 429)
        self.assertEqual(ContactMessage.objects.count(), 3)
        self.assertNotIn('data-error-summary', response.content.decode())   # no field is wrong

    def test_errors_are_listed_at_the_top_with_a_link_to_each_field(self):
        html = self.client.post(reverse('marketing:contact'), {'email': 'nope'}).content.decode()
        opening = re.search(r'<div [^>]*data-error-summary[^>]*>', html).group(0)
        self.assertIn('tabindex="-1"', opening)                             # js/marketing.js focuses it
        summary = html.split(opening, 1)[1].split('</div>', 1)[0]
        self.assertIn('Check these answers', summary)
        self.assertEqual(re.findall(r'<a href="#([^"]+)"[^>]*>([^<]+)</a>', summary), [
            ('id_name', 'Enter your name.'),
            ('id_email', 'Enter an email address like name@example.com.'),
        ])
        # It comes first in the form, and the message by each field stays.
        self.assertLess(html.index(opening), html.index('id="id_name"'))
        self.assertIn('id="id_name-error"', html)

    def test_a_page_without_errors_has_no_summary(self):
        self.assertNotIn('data-error-summary', self.client.get(reverse('marketing:contact')).content.decode())

    def test_a_field_with_an_error_has_a_red_edge(self):
        from .forms import INPUT, INPUT_INVALID

        html = self.client.post(reverse('marketing:contact'), {'topic': 'demo', 'email': 'nope'}).content.decode()
        name = re.search(r'<input [^>]*id="id_name"[^>]*>', html).group(0)
        phone = re.search(r'<input [^>]*id="id_phone"[^>]*>', html).group(0)
        self.assertIn('aria-invalid="true"', name)
        self.assertIn(f'class="{INPUT_INVALID}"', name)
        self.assertIn('border-error-red', INPUT_INVALID.split())
        self.assertNotIn('aria-invalid', phone)
        self.assertIn(f'class="{INPUT}"', phone)
        # A field's edge is 3:1 or more on white: sage (5.1:1), not sand (1.3:1).
        self.assertIn('border-sage', INPUT.split())
        self.assertNotIn('border-sand', INPUT)

    def test_the_stylesheet_has_the_field_classes(self):
        """forms.py sets these classes; marketing.input.css reads it, or Tailwind would not build them."""
        from pathlib import Path

        from django.contrib.staticfiles import finders

        css = Path(finders.find('css/marketing.css')).read_text()
        for selector in ('.border-sage', '.border-error-red', '.focus\\:border-forest', '.focus\\:ring-forest'):
            self.assertIn(selector, css)

    def test_a_link_can_choose_the_topic(self):
        html = self.client.get(reverse('marketing:contact') + '?topic=pricing').content.decode()
        self.assertRegex(html, r'<input type="hidden" name="topic" value="pricing"')


@override_settings(MARKETING_SITE_ENABLED=True)
class PricingTests(TestCase):
    """Basic and Pro, a price for each horse, and the Accountancy add-on (decision of 16 December 2026)."""

    def test_each_plan_has_a_price_for_each_horse(self):
        from decimal import Decimal

        from .content import ACCOUNTANCY, PLANS, accountancy_price, quote

        self.assertEqual([(plan['key'], plan['per_horse']) for plan in PLANS],
                         [('basic', Decimal('1.25')), ('pro', Decimal('1.75'))])
        self.assertEqual([plan['example_label'] for plan in PLANS], ['£25', '£35'])  # 20 horses
        self.assertEqual([(row['label'], row['price_label']) for row in ACCOUNTANCY['size_rows']],
                         [('Up to 20 horses', '£350'), ('21 to 50 horses', '£500'), ('More than 50 horses', '£650')])
        for horses, price in ((1, 350), (20, 350), (21, 500), (50, 500), (51, 650), (5000, 650)):
            self.assertEqual(accountancy_price(horses), price, horses)
        # No minimum: 3 horses on Basic is £3.75.
        self.assertEqual(quote('basic', 3)['total_label'], '£3.75')
        self.assertEqual(quote('pro', 22)['total_label'], '£38.50')
        self.assertEqual(quote('accountancy', 30)['total_label'], '£500')

    def test_bad_input_is_made_safe(self):
        from .content import quote, quote_from_spec

        self.assertEqual(quote('pro', 'lots')['total_label'], '')
        self.assertEqual(quote('pro', -4)['horses'], 1)
        self.assertEqual(quote('pro', 10**9)['horses'], 100_000)
        self.assertIsNone(quote('gold', 20))
        self.assertEqual(quote_from_spec('plan=pro')['name'], 'Pro')
        self.assertEqual(quote_from_spec('plan=basic&horses=10')['total_label'], '£12.50')
        # An older link (a tier, or horses only) gives no quote.
        self.assertIsNone(quote_from_spec('band=medium'))
        self.assertIsNone(quote_from_spec('horses=22'))
        self.assertIsNone(quote_from_spec('plan=core'))

    def test_the_page_shows_three_columns_then_the_compare_table(self):
        from .content import COMPARE, INCLUDED, SETUP

        html = self.client.get(reverse('marketing:pricing')).content.decode()
        for name in ('Basic', 'Pro', 'Accountancy add-on'):
            self.assertIn(f'>{name}</h3>', html)
        for price in ('£1.25', '£1.75', '£350'):
            self.assertIn(f'>{price}</span>', html)
        self.assertIn('20 horses: £25 a month', html)
        self.assertIn('20 horses: £35 a month', html)
        for size in ('Up to 20 horses', '21 to 50 horses', 'More than 50 horses', '£500', '£650'):
            self.assertIn(size, html)
        self.assertEqual(html.count('Start a free trial'), 2)
        self.assertIn('href="/contact/?plan=basic&amp;topic=offer"', html)
        self.assertIn('href="/contact/?plan=pro&amp;topic=offer"', html)
        self.assertIn('href="/contact/?plan=accountancy&amp;topic=finances"', html)
        # The Accountancy add-on is EquiTab's work: its card has EquiTab's Cream and logo (docs/EQUITAB_BRAND.md).
        card = html[html.index('aria-labelledby="plan-accountancy"'):]
        card = card[:card.index('</article>')]
        self.assertIn('bg-equitab-cream', html[html.index('aria-labelledby="plan-accountancy"') - 120:])
        self.assertIn('brand/equitab/equitab-logo-horizontal.svg" alt="EquiTab"', card)
        self.assertIn('Finance: billing, books and tax', card)
        self.assertIn('Compare Basic and Pro', html)
        for name, _basic, _pro, _soon in COMPARE:
            self.assertIn(escape(name), html)
        for item in INCLUDED:
            self.assertIn(escape(item), html)
        # Getting set up: the yard app's four points, then Finance's four (content.SETUP).
        self.assertIn('>Getting set up</h2>', html)
        yard = html.index('id="setup-yard"')
        finance = html.index('id="setup-finance"')
        self.assertLess(yard, finance)
        self.assertLess(finance, html.index('Compare Basic and Pro'))
        for part, start, end in (('yard', yard, finance), ('finance', finance, html.index('compare-title'))):
            self.assertEqual(len(SETUP[part]['points']), 4)
            for title, text in SETUP[part]['points']:
                self.assertIn(escape(title), html[start:end])
                self.assertIn(escape(text), html[start:end])
        for worry in ('Can we try it first?', 'How does billing work?', 'How do you count horses?',
                      'What is the difference between Basic and Pro?', 'What is the Accountancy add-on?',
                      'Do you charge for each member of staff?'):
            self.assertIn(worry, html)
        # No tiers by yard size, no slider and no sign-up offer.
        for old in ('type="range"', 'mk-band', 'Small yard', '£39', '£149', '£279', 'sign-up offer', '% off'):
            self.assertNotIn(old, html)

    def test_a_plans_button_carries_it_to_the_contact_page(self):
        html = self.client.get(reverse('marketing:contact') + '?plan=pro&topic=offer').content.decode()
        self.assertIn('Your plan', html)
        self.assertIn('>Pro</p>', html)
        self.assertIn('£1.75 per horse a month, plus VAT', html)
        self.assertRegex(html, r'<input type="hidden" name="topic" value="offer"')
        with_horses = self.client.get(reverse('marketing:contact') + '?plan=basic&horses=22').content.decode()
        self.assertIn('22 horses: £27.50 a month', with_horses)
        self.assertRegex(with_horses, r'name="horses" value="22"')
        # An older link with a tier gives no plan.
        old = self.client.get(reverse('marketing:contact') + '?band=medium&topic=offer').content.decode()
        self.assertNotIn('Your plan', old)


@override_settings(
    MARKETING_SITE_ENABLED=True, MARKETING_CONTACT_EMAIL='team@example.com',
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
)
class QuoteMessageTests(TestCase):

    def test_the_quote_is_worked_out_again_and_saved_with_the_message(self):
        from django.core import mail
        from django.core.cache import cache

        from .models import ContactMessage

        cache.clear()
        post = {**GOOD_POST, 'topic': 'offer', 'quote_spec': 'plan=pro', 'horses': '20'}
        self.client.post(reverse('marketing:contact'), post)
        message = ContactMessage.objects.get()
        self.assertEqual(message.quote, 'Pro: 20 horses, £35 a month + VAT (£1.75 per horse a month)')
        self.assertIn('£35 a month + VAT', mail.outbox[0].alternatives[0][0])


@override_settings(MARKETING_SITE_ENABLED=True)
class AreaTests(TestCase):
    """The features are grouped as the app is: Yard, Manage and Office (decision of 7 December 2026)."""

    def test_the_areas_follow_the_app_side_bar(self):
        from .content import AREAS, areas

        self.assertEqual([area['name'] for area in AREAS], ['Yard', 'Manage', 'Office'])
        by_key = {area['key']: area for area in areas()}
        # Barns and stables, and Owner updates, are groups of their own (13 December 2026).
        self.assertEqual([g['key'] for g in by_key['yard']['groups']], ['horses', 'health', 'stables', 'feed', 'maps'])
        self.assertEqual([item['key'] for item in by_key['manage']['coming']], ['training', 'breeding'])
        self.assertEqual([g['key'] for g in by_key['office']['groups']],
                         ['owners', 'updates', 'staff', 'invoicing', 'charges', 'xero'])

    def test_four_office_groups_show_their_picture_and_the_sums_add_up(self):
        # The partner's pictures, for the Owners, Invoices, Extras and Xero groups (your request of
        # 16 December 2026; content.FEATURE_VISUALS), on the back of their tiles. The example's sums are right.
        from decimal import Decimal

        from .content import FEATURE_DETAILS, FEATURE_VISUALS, GROUPS

        def pounds(text):
            return Decimal(text.replace('£', '').replace(',', ''))

        self.assertTrue(set(FEATURE_VISUALS) <= {group['key'] for group in GROUPS})
        split, bill = FEATURE_VISUALS['owners'], FEATURE_VISUALS['invoicing']
        self.assertEqual(sum(share for _n, share, _p in split['rows']), 100)
        self.assertEqual(sum(pounds(part) for _n, _s, part in split['rows']), pounds(split['total']))
        self.assertEqual(sum(pounds(amount) for _w, _d, amount in bill['rows']), pounds(bill['total']))
        self.assertEqual(FEATURE_VISUALS['xero']['total'], bill['total'])
        html = self.client.get(reverse('marketing:features')).content.decode()
        tile_of = {name: tile for tile, names in FEATURE_DETAILS.items() for name in names}
        for key, visual in FEATURE_VISUALS.items():
            back = html[html.index(f'id="tl-back-{tile_of[key]}"'):]
            back = back[:back.index('</li>\n')]
            self.assertIn(f'class="fv is-{visual["kind"]}" aria-hidden="true"', back)
            self.assertIn(escape(visual['title']), back)
        # Not on the other tiles. The owner portal has its own tile (your request of 16 December 2026).
        self.assertEqual(html.count('class="fv is-'), len(FEATURE_VISUALS))

    def test_the_features_page_shows_yard_and_office_with_no_plan_tags(self):
        # Yard and Office are on the Features page; Home shows the phone in their place (11 December 2026).
        html = self.client.get(reverse('marketing:features')).content.decode()
        for key in ('feed', 'rota', 'extras'):
            self.assertIn(f'id="{key}"', html)
        self.assertIn(escape("The week's rota"), html)
        # Barns and stables, and Owner updates (13 December 2026), each with its points, on the back of a tile.
        from .content import GROUPS
        by_key = {group['key']: group for group in GROUPS}
        for key in ('stables', 'updates'):
            for point in by_key[key]['points']:
                self.assertIn(escape(point), html)
        self.assertIn('Fields and the map', html)
        # Every yard gets every feature: no plan tags.
        for page in (html, self.client.get('/').content.decode()):
            self.assertNotIn('<span class="mk-tag">Pro</span>', page)

class TrialAndNoticeTests(TestCase):
    @override_settings(MARKETING_SITE_ENABLED=True)
    def test_home_and_faq_state_trial_and_notice(self):
        home = self.client.get('/').content.decode()
        self.assertIn('Free 2-month trial', home)
        # The notice came off the hero's small print (17 December 2026); Pricing still states it.
        self.assertNotIn("1 month's notice", home)
        pricing = self.client.get('/pricing/').content.decode()
        self.assertIn('A free 2-month trial', pricing)
        self.assertIn('1 month&#x27;s notice', pricing)


FILMS = override_settings(MARKETING_VIDEO_URL='https://videos.example.com/cgate/')


@override_settings(MARKETING_SITE_ENABLED=True, MARKETING_VIDEO_URL='')
class FeaturePageTests(TestCase):
    """The Features page, made of tiles (your request of 15 December 2026), and the films, which the search pages
    show (decision D10)."""

    def html(self, path='/features/'):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return response.content.decode()

    def test_the_page_has_each_part_its_tiles_and_its_groups(self):
        from .content import FEATURE_TILES, FEATURES_PAGE

        html = self.html()
        self.assertIn('<h1 id="page-title"', html)
        self.assertIn(escape(FEATURES_PAGE['heading']), html)
        self.assertIn(f'<title>{FEATURES_PAGE["title"]}</title>', html)
        for part in FEATURES_PAGE['parts']:
            self.assertIn(f'<section id="{part["key"]}"', html)
            self.assertIn(f'href="#{part["key"]}"', html)
            for key in part['tiles']:
                self.assertIn(f'<h3 class="tl-title">{escape(FEATURE_TILES[key]["title"])}</h3>', html)
        # No "Everything in ..." cards under the tiles (16 December 2026): each tile folds over to show them.
        self.assertNotIn('Everything in', html)
        self.assertNotIn('fe-card', html)
        self.assertIn('Become a design partner', html)
        self.assertIn('href="/contact/?topic=partner"', html)
        # The page uses Home's tile styles and loads the demos' screens when it is quiet.
        self.assertIn('css/home.css', html)
        self.assertRegex(html, r'data-tl-css="/static/css/demos\.css\?v=\w+"')

    def test_each_tile_folds_over_to_show_what_is_in_it(self):
        # Your request of 16 December 2026: each tile's back has its feature groups, every point once, and their
        # help guides, in place of the cards that were under the tiles.
        from .content import COMING, DOOR_TAG, FEATURE_DETAILS, FEATURES_PAGE, GROUPS

        html = self.html()
        tiles = [key for part in FEATURES_PAGE['parts'] for key in part['tiles']]
        for key in tiles:
            self.assertIn(f'<li id="{key}" class="tl-tile', html)
            self.assertIn(f'aria-controls="tl-back-{key}"', html)
            self.assertIn(f'<div class="tl-back" id="tl-back-{key}" data-tl-back', html)
        # Every feature group is on the back of one tile, and only one.
        shown = [name for names in FEATURE_DETAILS.values() for name in names]
        self.assertEqual(sorted(shown), sorted(group['key'] for group in GROUPS))
        self.assertTrue(set(FEATURE_DETAILS) <= set(tiles))

        def back(key):
            start = html.index(f'id="tl-back-{key}"')
            return html[start:html.index('</li>\n', start)]

        by_key = {group['key']: group for group in GROUPS}
        for tile, names in FEATURE_DETAILS.items():
            for name in names:
                for point in by_key[name]['points']:
                    self.assertIn(escape(point), back(tile))
        # A tile with two groups names each; the guides show once each.
        self.assertIn('<h4 class="tl-back-h">Fields and the map</h4>', back('locations'))
        self.assertEqual(back('locations').count('Read the guide:'), 1)
        self.assertIn('Read the guide: Xero', back('finances'))
        for point in DOOR_TAG['points']:
            self.assertIn(escape(point), back('doortags'))
        self.assertIn('Read the guide: Notifications', back('notifications'))
        for item in COMING:
            self.assertIn(escape(item['points'][0]), back(item['key']))
            # Not out: no demo to open.
            self.assertNotIn('data-tl-back-open', back(item['key']))
        self.assertIn('data-tl-back-open', back('horses'))
        # No gap under the parts' bar: the tiles' box has no padding of its own.
        from django.conf import settings

        css = (settings.BASE_DIR / 'static/css/home.input.css').read_text()
        self.assertIn('.tl.fe { padding: 0; }', css)

    def test_the_accounts_demo_has_one_cost_who_does_what_and_the_year(self):
        # Your request of 16 December 2026: the clear pictures of the partner's finance page, beside the year.
        from marketing import content

        html = self.client.get('/features/').content.decode()
        for words in ('One cost', 'Who does what', 'Your year', 'Cost in', 'In your books', 'Example figures',
                      'Paid by Direct Debit', 'Split between 3 owners', 'Your part',
                      'Everything else, done by our team', 'Money in and out', 'Done for you'):
            self.assertIn(words, html)
        # The figures are the example yard's, and they add up: her 50% of the vet visit, and her bill.
        a = content.sd_accounts()
        self.assertEqual(a['cost']['part'], '£93.00')
        amounts = [float(line['amount'].strip('£')) for line in a['lines']]
        self.assertEqual(f'£{sum(amounts):.2f}', a['total'])
        self.assertEqual(f'£{sum(amounts) - 93:.2f}', a['start'])
        self.assertEqual(f'£{sum(amounts) - 93 + 186:.2f}', a['before'])
        demo = next(demo for demo in content.SCROLL_DEMOS if demo['key'] == 'accounts')
        names = {name for step in demo['steps'] for name in step.get('on', [])}
        self.assertTrue({'f-cost', 'f-split', 'f-paid', 'f-books', 'at-team', 't-yours', 't-ours', 'at-year',
                         'm12', 'done'} <= names)
        for step in demo['steps']:
            self.assertIn(step.get('cam', 'start'), demo['parts'])

    def test_yard_and_office_have_six_tiles_with_the_portal_and_accounts(self):
        # Your request of 16 December 2026: six tiles in Yard and in Office; Never miss a thing in Yard; Owners
        # and Owner updates in one tile; the Payment portal and Accounts and tax (with a border) in Office.
        from .content import FEATURES_PAGE, FINANCES, PORTAL

        parts = {part['key']: part['tiles'] for part in FEATURES_PAGE['parts']}
        self.assertEqual(list(parts), ['yard', 'office', 'coming'])
        self.assertEqual(len(parts['yard']), 6)
        self.assertEqual(len(parts['office']), 6)
        self.assertIn('notifications', parts['yard'])
        self.assertNotIn('updates', parts['office'])
        html = self.html()
        self.assertNotIn('href="#everyone"', html)
        self.assertIn('aria-label="See Owners and owner updates working"', html)
        self.assertIn('data-part="Owner updates"', html)
        self.assertIn('<li id="accounts" class="tl-tile has-card is-featured is-equitab"', html)
        # Accounts and tax, Invoices and Xero and the Payment portal are Finance: Deep Teal, and no EquiTab
        # chip, because the whole site is EquiTab (docs/EQUITAB_BRAND.md).
        for key in ('accounts', 'finances', 'portal'):
            tile = html[html.index(f'<li id="{key}"'):html.index('</li>', html.index(f'<li id="{key}"'))]
            self.assertIn('is-equitab', tile)
            self.assertNotIn('tl-eq', tile)
            self.assertNotIn('eq-chip', tile)
        self.assertNotIn('Service add-on', html[html.index('<li id="accounts"'):])
        # The portal's demo: the bill, a new cost and its share, every cost, and paying by Apple Pay or
        # Direct Debit. Its back says how owners pay.
        for words in ('Hello Helen', 'New cost: Vet visit, annual check', 'Every cost, December',
                      'Pay with Apple Pay', 'Set up Direct Debit', 'Helen Marsh paid INV00074 by Apple Pay.'):
            self.assertIn(escape(words), html)
        for point in PORTAL['points']:
            self.assertIn(escape(point), html)
        # Accounts and tax: what our team does and when, on its back and in its year.
        for name, _often, _months in FINANCES['jobs']:
            self.assertIn(escape(name), html)
        self.assertIn('href="/contact/?topic=finances"', html)

    def test_an_unknown_area_is_not_found(self):
        self.assertEqual(self.client.get('/features/stud/').status_code, 404)

    @override_settings(MARKETING_SITE_ENABLED=False)
    def test_with_the_site_off_the_pages_are_not_found(self):
        self.assertEqual(self.client.get('/features/yard/').status_code, 404)

    def test_every_film_has_a_poster_and_its_steps(self):
        from django.contrib.staticfiles import finders

        from .content import AREAS, VIDEOS
        from .videos import chapters

        self.assertEqual({video['area'] for video in VIDEOS}, {area['key'] for area in AREAS})
        for video in VIDEOS:
            self.assertTrue(finders.find(f'marketing/videos/{video["key"]}.jpg'), video['key'])
            steps, length = chapters(video['key'])
            self.assertGreaterEqual(len(steps), 3, video['key'])
            self.assertGreater(length, steps[-1][0], video['key'])
            self.assertEqual([start for start, _ in steps], sorted(start for start, _ in steps), video['key'])

    def test_without_the_films_on_line_each_shows_its_poster(self):
        html = self.html('/how-to-choose-livery-yard-software/')
        self.assertNotIn('<video', html)
        self.assertIn('/static/marketing/videos/horses.jpg', html)
        self.assertNotIn('data-start', html)
        self.assertNotIn('VideoObject', html)

    @FILMS
    def test_with_the_films_on_line_each_plays_with_its_steps(self):
        html = self.html('/xero-for-livery-yards/')
        self.assertIn('<source src="https://videos.example.com/cgate/office.mp4" type="video/mp4">', html)
        self.assertIn('<source src="https://videos.example.com/cgate/office.webm" type="video/webm; codecs=&quot;vp9&quot;">',
                      html)
        self.assertRegex(html, r'<video [^>]*muted[^>]*playsinline[^>]*preload="none"[^>]*poster="/static/marketing/videos/office.jpg"')
        from .videos import chapters

        steps, _length = chapters('office')
        first_step = round(steps[0][0], 2)  # From the captions file: it moves with each new render.
        self.assertIn(f'data-start="{first_step:g}"', html)
        self.assertNotIn('horses.jpg', html)  # Yard's films are on the Yard page only.

    @FILMS
    def test_a_film_whose_features_are_not_out_shows_a_still(self):
        # Training and Breeding are not out: the Features page shows their stills on "Coming soon" tiles, with no
        # demo, no film and no video search data.
        html = self.html()
        self.assertIn('Coming very soon', html)
        self.assertIn('/static/marketing/videos/training.jpg', html)
        self.assertIn('/static/marketing/videos/breeding.jpg', html)
        self.assertNotIn('aria-label="See Training working"', html)
        self.assertNotIn('<video', html)
        self.assertNotIn('VideoObject', html)

    @FILMS
    def test_with_the_films_on_line_search_engines_see_each_film(self):
        import json

        found = re.search(r'<script type="application/ld\+json">(.*?)</script>', self.html('/polo-yard-software/'), re.S)
        films = [item for item in json.loads(found.group(1)) if item.get('@type') == 'VideoObject']
        self.assertEqual(films[0]['name'], 'Locations in EquiTab')
        self.assertEqual(films[0]['contentUrl'], 'https://videos.example.com/cgate/locations.mp4')
        self.assertTrue(films[0]['thumbnailUrl'].endswith('/static/marketing/videos/locations.jpg'))
        self.assertRegex(films[0]['duration'], r'^PT\d+S$')

    @FILMS
    def test_each_film_step_shows_its_time_and_jumps_there(self):
        from .videos import chapters

        html = self.html('/polo-yard-software/')
        start, label = chapters('locations')[0][0]
        self.assertIn(f'data-start="{round(start, 2)}"', html)
        self.assertRegex(html, rf'>{int(start) // 60}:{int(start) % 60:02d}</span>{re.escape(escape(label))}')
        self.assertNotIn('Shows:', html)

    def test_home_links_to_the_page_and_its_parts(self):
        html = self.client.get('/').content.decode()
        self.assertIn('href="/features/"', html)
        for part in ('yard', 'office', 'coming'):
            self.assertIn(f'href="/features/#{part}"', html)

    @FILMS
    def test_with_the_films_on_line_an_open_demo_links_to_its_full_film(self):
        # The films left the Features page (decision D-S2): a demo cut from a full film links to it.
        html = self.html()
        self.assertIn('data-film="https://videos.example.com/cgate/locations.mp4"', html)
        self.assertIn('data-film="https://videos.example.com/cgate/office.mp4"', html)
        self.assertNotIn('data-film="https://videos.example.com/cgate/None.mp4"', html)
        self.assertIn('Watch the full video', html)
        # A demo with no film (Feed and hay) has no link.
        self.assertRegex(html, r'<template data-tl-demo data-part="Feed and hay">')

    def test_without_the_films_on_line_no_demo_links_to_a_film(self):
        self.assertNotIn('data-film=', self.html())

    def test_the_length_of_a_film_for_search_engines(self):
        from .videos import iso_length

        self.assertEqual(iso_length(46.9), 'PT47S')
        self.assertEqual(iso_length(75), 'PT1M15S')
        self.assertEqual(iso_length(0.2), 'PT1S')


@override_settings(MARKETING_SITE_ENABLED=True)
class NotFoundTests(TestCase):
    """S9: "not found" in the site's style for a visitor, the app's page for a user."""

    def test_a_visitor_gets_the_site_page(self):
        response = self.client.get('/no-such-page/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, 'marketing/404.html')
        html = response.content.decode()
        self.assertIn("We can't find that page", html)
        self.assertIn('href="/features/#yard"', html)
        self.assertIn(f'href="{reverse("login")}"', html)

    def test_a_signed_in_user_gets_the_app_page(self):
        self.client.force_login(make_user_with_access('yard', dashboard='full'))
        response = self.client.get('/no-such-page/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateNotUsed(response, 'marketing/404.html')

    @override_settings(MARKETING_SITE_ENABLED=False)
    def test_with_the_site_off_it_is_the_app_page(self):
        response = self.client.get('/no-such-page/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateNotUsed(response, 'marketing/404.html')


@override_settings(MARKETING_SITE_ENABLED=True, MARKETING_VIDEO_URL='')
class HomeQuickVideoTests(TestCase):
    """"See it working" on Home: the feature tiles (your request of 15 December 2026). Each tile opens its
    demo, the full screen of the app (templates/marketing/see_it/, content.SCROLL_DEMOS)."""

    def section(self):
        html = self.client.get('/').content.decode()
        start = html.index('<section id="tiles"')
        return html[start:html.index('</section>', start)]

    def test_the_tiles_replace_the_three_acts(self):
        home = self.client.get('/').content.decode()
        for old in ('data-fl', 'role="tab"', 'data-sd-tabs', 'One record for the yard'):
            self.assertNotIn(old, home, old)
        from django.conf import settings
        script = (settings.BASE_DIR / 'static' / 'js' / 'marketing.js').read_text()
        self.assertIn("document.querySelector('[data-tl]')", script)
        self.assertNotIn("document.querySelector('[data-fl]')", script)

    def test_every_demo_step_points_at_the_screen(self):
        from .content import SCROLL_DEMOS

        # Every demo is on the Features page; Home has the main ones.
        html = self.client.get('/features/').content.decode()
        # Each demo's steps go to the page as JSON, in its tile; every place the pointer goes is on its screen.
        for demo in SCROLL_DEMOS:
            for step in demo.get('steps', []):
                if step.get('move'):
                    self.assertIn(f'data-sd-at="{step["move"]}"', html, (demo['key'], step['move']))

    def test_never_miss_a_thing_shows_only_what_is_built(self):
        html = self.client.get('/features/').content.decode()  # Not on Home.
        # The day's summary by email and on the phone, then Needs action and Record vaccination.
        self.assertIn('Work to do today: 1 overdue', html)
        self.assertIn('Record vaccination', html)
        self.assertIn('Vaccination recorded for Holly, Indie and Gale.', html)
        # Not built: WhatsApp, and a reply that marks the work as done.
        for word in ('WhatsApp', 'Reply YES', 'Send reminder'):
            self.assertNotIn(word, html, word)

    def test_the_owner_updates_demo_adds_a_word_photos_and_a_voice_note(self):
        html = self.section()
        for words in ('Copper Comet · weekly update', 'A word from the yard', 'Photos to send', 'Voice note',
                      '▶ Voice note · 0:24', 'Update sent to Olivia Reed and James Whitlock'):
            self.assertIn(escape(words), html)
        # Olivia Reed's picture is her racing colours, with ids of its own in the list and in her panel.
        self.assertIn('id="sdu-list-round"', html)
        self.assertIn('id="sdu-panel-round"', html)

    def shows(self, html, words):
        # A template's own words keep their apostrophes; words from content.py are escaped.
        self.assertTrue(words in html or escape(words) in html, words)

    def test_the_feed_demo_recharges_the_owners_through_the_office(self):
        html = self.section()
        for words in ('Feed out at Top Field', 'Recharge this cost to horse owners in this location',
                      "The Office checks each owner's share before it is billed.", '£17.50</b> per horse',
                      '4 of 4 horses selected', 'Record Feed Out', 'Feed out recorded for Top Field.',
                      'Recharge sent to the Office to approve: 4 requests. See them in My charge requests.',
                      'Recharged', 'Yard only'):
            self.shows(html, words)
        # Not claimed: feed from a phone message (the messaging bot is not confirmed in production).
        for words in ('fed 1', 'Telegram', 'WhatsApp'):
            self.assertNotIn(words, html, words)
        # The new feed out stays in Feed History to the end of the demo, after the app's messages close.
        from django.conf import settings

        css = (settings.BASE_DIR / 'static' / 'css' / 'demos.input.css').read_text()
        self.assertIn('.at-feed .sdfd-new { display: grid;', css)
        self.assertNotIn('.toast .sdfd-new', css)

    def test_the_extras_demo_is_asked_for_on_the_phone_and_approved_in_the_office(self):
        html = self.section()
        for words in ('Request charge for Willow', 'The Office checks the charge before it is billed.',
                      'Transport to the vet · £45.00', 'Send to the Office',
                      'Charge of £45.00 for Willow sent to the Office to approve. See it in My charge requests.',
                      'No charge requests wait', 'Asked by Ella Hughes, today', 'Price list', 'Approve: Willow',
                      'Who pays', 'Bill the owner', 'The yard pays (no charge to the owner)', 'Bill to (owner)',
                      'Approved: £45.00 for Willow is on the next invoice.'):
            self.shows(html, words)

    def test_the_rota_demo_goes_from_the_rota_to_payroll(self):
        from django.utils import timezone

        from . import demo

        html = self.client.get('/features/').content.decode()  # Not on Home.
        for words in ('Choose who is on each day. Holiday and days off come from the hours.', 'Save the rota',
                      'Rota saved. 1 change.', 'Start from the rota', 'From the rota.', 'Save the week',
                      'Not entered', 'The rate, NI number and bank details stay in Xero.',
                      'to payroll', 'Sent to payroll', 'A change to its hours now needs a reason.'):
            self.shows(html, words)
        # All day is a usual day of 8 hours, and a morning is half of it; Friday's holiday takes 8 off Ella's week.
        rota = demo.rota(timezone.localdate())
        self.assertEqual([(p['total'], p['final']) for p in rota['people']], [(36, 28), (28, 28), (24, 24)])
        self.assertEqual((rota['total'], rota['final']), (88, 80))
        # Only a month that is over can go to payroll: the demo marks the month before.
        self.assertIn(f'{rota["last_month"]:%B %Y} sent to payroll.', html)
        self.assertIn(f'Send {rota["last_month"]:%B} to payroll', html)

    def test_the_door_tags_demo_types_a_line_for_the_tag_only(self):
        html = self.client.get('/features/').content.decode()  # Not on Home.
        for words in ('Door tag', 'For Copper Comet. The text comes from the horse record. Text that you change '
                      'here is for the tag only.', 'Typed for the tag', 'Record: Olivia Reed and James Whitlock.',
                      'Use the record', 'Save and open PDF', "The primary owner's (Olivia Reed)", 'C6, 162 x 114 mm',
                      'Most door holders take C6.', 'O. Reed and J. Whitlock', 'COPPER COMET'):
            self.shows(html, words)
        # Three copies of the app's tag preview, and none takes its id from the editor.
        self.assertNotIn('id="tag-preview"', html)
        self.assertEqual(html.count('background: #2346B8'), 3)

    def test_the_new_demos_use_the_apps_own_words(self):
        from django.conf import settings

        # Each message and label is read from the app, so that a change in the app shows here.
        app = settings.BASE_DIR
        for path, words in (
            ('billing/views.py', 'Feed out recorded for'),
            ('billing/views.py', 'Recharge sent to the Office to approve'),
            ('templates/billing/partials/feed_out_form.html', 'Recharge this cost to horse owners in this location'),
            ('billing/views.py', "return 'Send to the Office'"),
            ('billing/views.py', 'is on the next invoice.'),
            ('templates/billing/charge_approvals.html', 'No charge requests wait'),
            ('billing/forms.py', 'The yard pays (no charge to the owner)'),
            ('staff/rota_views.py', 'Rota saved.'),
            ('templates/staff/hours_week.html', 'Start from the rota'),
            ('templates/staff/hours_month.html', 'Send {{ first|date:"F" }} to payroll'),
            ('templates/staff/hours_month.html', 'The rate, NI number and bank details stay in Xero.'),
            ('staff/hours_views.py', 'sent to payroll. A change to its hours now needs a reason.'),
            ('templates/racing/_door_tag_line.html', 'Typed for the tag'),
            ('templates/racing/door_tag_form.html', 'Save and open PDF'),
            ('templates/horses/horse_detail.html', 'Door tag'),
        ):
            self.assertIn(words, (app / path).read_text(), (path, words))

    def test_every_name_is_invented(self):
        html = self.section()
        for real in ('Macpherson', 'Hine', 'Darpoe', 'Charlie Palmer', 'Llewellen', 'Tamara', 'Colgate', 'Ham Road',
                     'Lightenings', 'Connor', 'Ginger', 'Sandhills', 'Hawkhill', 'Grain store', 'polofix', 'ifac',
                     'Charlies', 'Avicii', 'Stables top yard', 'Bottom Barn', 'Somerford', 'Maite', 'Osbourne'):
            self.assertNotIn(real, html, real)

    def test_only_home_loads_the_demo_styles(self):
        import gzip

        from django.conf import settings

        # The demos' styles are in their own file, so the other pages do not download them, and the
        # shared marketing.css stays under its limit (core/tests/test_phone_speed.py).
        self.assertIn('css/home.css', self.client.get('/').content.decode())
        for name in ('marketing:pricing', 'marketing:about', 'marketing:contact'):
            self.assertNotIn('css/home.css', self.client.get(reverse(name)).content.decode(), name)
        static = settings.BASE_DIR / 'static' / 'css'
        self.assertNotIn('.fl-steps', (static / 'marketing.input.css').read_text())
        self.assertLess(len(gzip.compress((static / 'home.css').read_bytes(), 9)), 20_000)
        # The screens of the demos that the tiles open have their own file (css/demos.css). Home names it for
        # the script, which loads it when the page is quiet or before a demo opens: it is not in the page's head.
        home = self.client.get('/').content.decode()
        self.assertRegex(home, r'data-tl-css="/static/css/demos\.css\?v=\w+"')
        self.assertNotIn('<link rel="stylesheet" href="/static/css/demos.css', home)
        self.assertIn('.sdu-page', (static / 'demos.input.css').read_text())
        self.assertNotIn('.sdu-page', (static / 'home.input.css').read_text())
        self.assertLess(len(gzip.compress((static / 'demos.css').read_bytes(), 9)), 20_000)
        script = (settings.BASE_DIR / 'static' / 'js' / 'marketing.js').read_text()
        self.assertIn("box.getAttribute('data-tl-css')", script)

    @FILMS
    def test_with_the_films_on_line_home_shows_the_demos_not_films(self):
        # Home and the Features page show the demos; the search pages show the films.
        self.assertNotIn('<video', self.client.get('/').content.decode())
        self.assertNotIn('<video', self.client.get('/features/').content.decode())
        self.assertIn('<video', self.client.get('/polo-yard-software/').content.decode())

    def test_each_home_film_keeps_steps_that_its_full_films_have(self):
        from .content import HOME_FILMS
        from .videos import chapters

        for film in HOME_FILMS:
            self.assertGreater(film['speed'], 1, film['key'])
            length = 0
            for key, labels in film['parts']:
                found, end = chapters(key)
                starts = [start for start, _text in found] + [end]
                texts = [text for _start, text in found]
                for label in labels:
                    self.assertIn(label, texts, (film['key'], key))
                    length += starts[texts.index(label) + 1] - starts[texts.index(label)]
            # About 10 to 16 seconds once faster (quick.py).
            self.assertLess(length / film['speed'], 17.5, film['key'])

    @FILMS
    def test_on_a_phone_the_steps_fold(self):
        # Decision of 10 December 2026: a page with films fits a phone. The steps are open in the markup (a wide
        # screen, no script); js/marketing.js folds them on a phone, under "Steps in this video (n)".
        html = self.client.get('/polo-yard-software/').content.decode()
        self.assertIn('<details class="group/steps mt-3 sm:mt-5" open data-steps>', html)
        self.assertRegex(html, r'sm:hidden[^"]*">Steps in this video \(\d+\)')

    def test_home_shows_the_main_features_then_see_more(self):
        # Your request of 15 December 2026: only the main features, then "See more".
        html = self.section()
        titles = re.findall(r'<h3 class="tl-title">([^<]+)</h3>', html)
        self.assertEqual(titles, ['Horses', 'Stables and fields', 'Owners', 'Charge tracking', 'Finance and invoices',
                                  'See more'])
        # Owners and Charge tracking open a demo in parts, each with its chip.
        for part in ('Owners', 'Owner updates', 'Farrier and vet', 'Feed and hay', 'Extras from the yard'):
            self.assertIn(f'<template data-tl-demo data-part="{part}"', html)
        self.assertIn('Owners, shares and weekly owner updates.', html)
        self.assertIn('Farrier, vet, feed, hay and extras, all billed.', html)
        # "See more" names the other features and what is coming, and opens the Features page.
        for name in ('Staff and the rota', 'Door tags, for racing yards', 'Never miss a thing', 'Training', 'Breeding'):
            self.assertIn(name, html)
        self.assertRegex(html, r'<a class="tl-more-go" href="/features/">See all features')

@override_settings(MARKETING_SITE_ENABLED=True, MARKETING_VIDEO_URL='')
class TopicPageTests(TestCase):
    """Pages made for one search each (docs/MARKETING_SITE_PLAN.md, 3.4)."""

    def test_each_page_answers_its_search(self):
        from .content import TOPIC_PAGES

        for slug, page in TOPIC_PAGES.items():
            html = self.client.get(f'/{slug}/').content.decode()
            self.assertIn(f'<title>{escape(page["title"])}</title>', html, slug)
            self.assertIn(escape(page['heading']), html, slug)
            for title, _text in page['steps']:
                self.assertIn(escape(title), html, slug)
            for question, _answer in page['faq']:
                self.assertIn(escape(question), html, slug)
            for key in page['videos']:
                self.assertIn(f'id="film-{key}"', html, slug)
            # The price box shows only on a page with points (the Office pages).
            self.assertEqual('Compare Basic and Pro</a>' in html, bool(page.get('points')),
                             slug)
            # Each page shows the date its facts were last checked.
            updated = page['updated']
            self.assertIn(f'Last updated <time datetime="{updated:%Y-%m-%d}">{updated.day} {updated:%B %Y}</time>', html,
                          slug)

    def test_the_buyers_guide_has_its_checks_and_says_when_cgate_is_not_right(self):
        from .content import TOPIC_PAGES

        page = TOPIC_PAGES['how-to-choose-livery-yard-software']
        html = self.client.get('/how-to-choose-livery-yard-software/').content.decode()
        self.assertIn('>10 checks</h2>', html)
        for title, _look_for, in_cgate in page['checklist']:
            self.assertIn(escape(title), html)
            self.assertIn(escape(in_cgate), html)
        self.assertIn('When EquiTab is not the right choice', html)
        self.assertIn('EquiTab links to Xero only.', html)
        self.assertIn('EquiTab does not do bookings.', html)
        self.assertIn('Basic is £1.25 and Pro is £1.75 for each horse a month, plus VAT.', html)
        self.assertIn('href="/features/#yard"', html)  # "Everything in Yard"

    def test_the_spreadsheet_guide_compares_task_by_task(self):
        from .content import TOPIC_PAGES

        html = self.client.get('/livery-yard-spreadsheet/').content.decode()
        self.assertIn('Which one fits your yard', html)
        self.assertIn('Moving from a spreadsheet', html)
        self.assertIn('>In EquiTab</th>', html)
        for task, sheet, cgate in TOPIC_PAGES['livery-yard-spreadsheet']['compare']:
            self.assertIn(f'sm:py-3">{escape(task)}</th>', html)
            self.assertIn(escape(sheet), html)
            self.assertIn(escape(cgate), html)
        self.assertNotIn('Who does what', html)
        self.assertNotIn('When EquiTab is not the right choice', html)

    def test_the_racing_page_shows_barns_and_owners(self):
        # Your request of 13 December 2026: a racing yard's focus is its barns and its owners. Training stays
        # "Coming very soon", with the design partner link.
        from .content import TOPIC_PAGES

        page = TOPIC_PAGES['racing-yard-software']
        html = self.client.get('/racing-yard-software/').content.decode()
        self.assertIn('Your barns and your owners', html)
        for title, points in page['roles']:
            self.assertIn(escape(title), html)
            for point in points:
                self.assertIn(escape(point), html)
        # The picture: a barn's stables, a race update in the app's own words, and a bill split by share.
        example = page['example']
        for row in example['rows']:
            for _number, name, _due in row:
                if name:
                    self.assertIn(f'>{escape(name)}</span>', html)
        self.assertIn('7 of 8 stables occupied · Centre aisle', html)
        self.assertIn(escape(example['update']['summary']), html)
        self.assertIn('Race news', html)
        for owner, share, amount in example['bill']['rows']:
            self.assertIn(escape(owner), html)
            self.assertIn(amount, html)
        self.assertIn(escape(example['caption']), html)
        self.assertIn('The names and amounts are invented.', html)
        # The bill adds up: the two shares make the livery.
        self.assertEqual(example['bill']['top'][1], '£1,860.00')
        self.assertEqual(1116 + 744, 1860)
        # Training is coming, not out.
        self.assertIn('Coming very soon', html)
        self.assertIn('href="/contact/?topic=partner"', html)
        self.assertNotIn('lot board is not started', html)
        # The other search pages link to it (Read next), and so does the footer of every page.
        self.assertIn('href="/racing-yard-software/"', self.client.get('/xero-for-livery-yards/').content.decode())
        self.assertIn('href="/racing-yard-software/"', self.client.get('/pricing/').content.decode())

    def test_the_polo_page_shows_ponies_fields_and_patrons(self):
        # Your request of 13 December 2026: a search page for polo yards. Chukka planning is part of Training,
        # which is coming very soon.
        from .content import TOPIC_PAGES

        page = TOPIC_PAGES['polo-yard-software']
        html = self.client.get('/polo-yard-software/').content.decode()
        self.assertIn('Your ponies and your patrons', html)
        for title, points in page['roles']:
            self.assertIn(escape(title), html)
            for point in points:
                self.assertIn(escape(point), html)
        example = page['example']
        self.assertIn('7 of 8 stables occupied · Centre aisle', html)
        self.assertIn('Quick update', html)
        self.assertIn(escape(example['update']['word']), html)
        self.assertNotIn('Race news', html)
        # The bill adds up: three ponies at 30 days of £45.00.
        self.assertEqual(example['bill']['top'][1], '£4,050.00')
        self.assertEqual([amount for _pony, _days, amount in example['bill']['rows']], ['£1,350.00'] * 3)
        for pony, days, amount in example['bill']['rows']:
            self.assertIn(escape(pony), html)
        self.assertIn(escape(example['caption']), html)
        self.assertIn('Does EquiTab plan chukkas and lots?', html)
        self.assertIn('Coming very soon', html)
        self.assertNotIn('What your owners see', html)  # that one is the racing example
        # Linked from the other search pages and the footer.
        self.assertIn('href="/polo-yard-software/"', self.client.get('/racing-yard-software/').content.decode())

    def test_the_owner_updates_page_says_a_person_sends_each_one(self):
        # 13 December 2026 ("continue improving the website"): a search page for owner updates.
        from .content import TOPIC_PAGES

        page = TOPIC_PAGES['horse-owner-updates']
        html = self.client.get('/horse-owner-updates/').content.decode()
        self.assertIn(escape('What the yard does, and what the owner gets'), html)
        for title, points in page['roles']:
            for point in points:
                self.assertIn(escape(point), html)
        self.assertIn('Nothing is sent until you send it', html)
        self.assertIn('No. EquiTab drafts them. A person reads each one and sends it.', html)
        self.assertIn('What your owners see', html)  # the email and the owner's page
        # The Office page lists it under Read next.
        office = self.client.get(reverse('marketing:features')).content.decode()
        self.assertIn('href="/horse-owner-updates/"', office)

    def test_the_co_owner_page_compares_a_spreadsheet_with_cgate(self):
        # 13 December 2026 ("continue improving the website"): a search page for billing co-owners. It does not
        # claim a change of owners part way through a month (not built).
        from .content import TOPIC_PAGES

        page = TOPIC_PAGES['horse-co-ownership-billing']
        html = self.client.get('/horse-co-ownership-billing/').content.decode()
        self.assertIn('A spreadsheet, or EquiTab', html)
        for task, sheet, cgate in page['compare']:
            self.assertIn(escape(task), html)
            self.assertIn(escape(cgate), html)
        self.assertIn(escape("The main contact's invoice takes what is left"), html)
        self.assertNotIn('part way through a month', html)
        office = self.client.get(reverse('marketing:features')).content.decode()
        self.assertIn('href="/horse-co-ownership-billing/"', office)

    def test_your_data_says_how_records_are_kept_safe(self):
        # Your request of 13 December 2026: a page on how EquiTab keeps a yard's data safe. Only what the app does
        # today: no hosting region, no certifications, no security.txt (not live).
        from .content import YOUR_DATA

        html = self.client.get('/your-data/').content.decode()
        self.assertIn(f'<title>{escape(YOUR_DATA["title"])}</title>', html)
        for _icon, title, points in YOUR_DATA['sections']:
            self.assertIn(escape(title), html)
            for point in points:
                self.assertIn(escape(point), html)
        for question, _answer in YOUR_DATA['faq']:
            self.assertIn(escape(question), html)
        self.assertIn('"@type": "FAQPage"', html)
        self.assertIn('href="/privacy/"', html)
        for claim in ('ISO 27001', 'SOC 2', 'Cyber Essentials', 'security.txt', 'UK servers', 'in the UK'):
            self.assertNotIn(claim, html)
        # Every page links to it from the footer, and Pricing from its note.
        for path in ('/', '/pricing/', '/about/'):
            self.assertIn('href="/your-data/"', self.client.get(path).content.decode(), path)
        self.assertIn('How we keep your data safe', self.client.get('/pricing/').content.decode())

    def test_the_racing_page_shows_a_door_tag_in_the_owners_colours(self):
        # Door tags (docs/DOOR_TAGS_PLAN.md): the example is drawn by the app's own tag code.
        from django.utils import timezone

        from .content import DOOR_TAG

        html = self.client.get('/racing-yard-software/').content.decode()
        self.assertIn(escape(DOOR_TAG['title']), html)
        for point in DOOR_TAG['points']:
            self.assertIn(escape(point), html)
        self.assertIn('data-testid="tag-preview"', html)
        self.assertIn('COPPER COMET', html)
        self.assertIn('BOX 1', html)
        self.assertIn('Kilbrook Star (IRE) – Silver Lark (GB)', html)
        self.assertIn('Olivia Reed and James Whitlock', html)
        self.assertIn('background: #2346B8', html)  # The header: royal blue, the main colour of the silks.
        self.assertIn(f'bay filly · {timezone.localdate().year - 2023}yo', html)
        self.assertIn(escape('Can EquiTab print the name tags for our stable doors?'), html)
        self.assertIn(escape(DOOR_TAG['caption']), html)
        # Only the racing page has it.
        for path in ('/polo-yard-software/', '/horse-owner-updates/'):
            self.assertNotIn('data-testid="tag-preview"', self.client.get(path).content.decode(), path)

    def test_the_example_door_tag_is_a_year_older_on_1_january(self):
        from datetime import date

        from . import demo

        self.assertEqual(demo.door_tag(date(2026, 12, 31))['content'].born, '2023 · bay filly · 3yo')
        self.assertEqual(demo.door_tag(date(2027, 1, 1))['content'].born, '2023 · bay filly · 4yo')

    def test_the_racing_and_office_pages_show_what_owners_see(self):
        # Your request of 13 December 2026: the owner's view, the update email and the owner's own page.
        from .content import OWNER_VIEW

        # Not on Features since 16 December 2026 (your request): the Payment portal tile is there.
        self.assertNotIn('What your owners see', self.client.get(reverse('marketing:features')).content.decode())
        for path in ('/racing-yard-software/',):
            html = self.client.get(path).content.decode()
            self.assertIn('What your owners see', html, path)
            for point in OWNER_VIEW['points']:
                self.assertIn(escape(point), html, path)
            for update in OWNER_VIEW['updates']:
                self.assertIn(escape(update['title']), html, path)
                self.assertIn(escape(update['word']), html, path)
            # The email's own words, as the app sends them.
            self.assertIn('Dear Olivia Reed,', html, path)
            self.assertIn('See the photos and every update for Copper Comet', html, path)
            self.assertIn('Reply to this email to answer the yard.', html, path)
            self.assertIn(escape(OWNER_VIEW['caption']), html, path)
        # Not on Home (the owner updates page has it too).
        self.assertNotIn('What your owners see', self.client.get('/').content.decode())

    def test_the_xero_page_says_xero_only(self):
        html = self.client.get('/xero-for-livery-yards/').content.decode()
        self.assertIn('Not today. EquiTab works with Xero only.', html)

    def test_the_xero_page_says_cgate_is_the_yard_side_not_the_accounts(self):
        html = self.client.get('/xero-for-livery-yards/').content.decode()
        self.assertIn('EquiTab is not accounting software.', html)
        self.assertIn('Who does what', html)
        self.assertIn(escape("EquiTab: the yard's side"), html)
        self.assertIn('Xero: your accounts', html)
        self.assertIn('Is EquiTab accounting software?', html)

    def test_the_pages_link_to_each_other_and_from_office(self):
        xero = self.client.get('/xero-for-livery-yards/').content.decode()
        self.assertIn('href="/livery-yard-invoicing/"', xero)
        # The Features page's "Read next" names every search page, in the page itself (the footer links every
        # guide on every page).
        from .content import TOPIC_PAGES

        features = self.client.get(reverse('marketing:features')).content.decode()
        main = features[features.index('<main'):features.index('</main>')]
        for slug in TOPIC_PAGES:
            self.assertIn(f'href="/{slug}/"', main)

    @override_settings(MARKETING_SITE_ENABLED=False)
    def test_with_the_site_off_they_are_not_found(self):
        self.assertEqual(self.client.get('/xero-for-livery-yards/').status_code, 404)


@override_settings(MARKETING_SITE_ENABLED=True, MARKETING_VIDEO_URL='')
class FeatureTileTests(TestCase):
    """Feature tiles (your request of 15 December 2026): a tile for each part, each with a short line on
    what it gives the yard; a tile with a demo opens the full screen of the app."""

    def test_each_tile_has_its_title_line_and_demo(self):
        from django.conf import settings

        from .content import FEATURE_TILES, FEATURES_PAGE, TILES

        home = self.client.get('/').content.decode()
        features = self.client.get('/features/').content.decode()
        on_page = [(home, tile) for tile in TILES['tiles']]
        on_page += [(features, {**FEATURE_TILES[key], 'key': key}) for part in FEATURES_PAGE['parts'] for key in part['tiles']]
        for html, tile in on_page:
            self.assertIn(f'<h3 class="tl-title">{escape(tile["title"])}</h3>', html)
            self.assertIn(escape(tile['line']), html)
            # Short words: a line of 8 words or fewer.
            self.assertLessEqual(len(tile['line'].split()), 8, tile['key'])
            opens = f'aria-label="See {escape(tile["title"])} working"' in html
            self.assertEqual(opens, bool(tile.get('parts')) and not tile.get('soon'), tile['key'])
        self.assertLessEqual(len(TILES['more']['line'].split()), 8)
        # Each demo opens the full screen of the app, with its steps: on Home, a part each (8); on the Features
        # page, one each (11).
        self.assertEqual(home.count('<template data-tl-demo '), 8)
        # 16 December 2026: the Payment portal and Accounts and tax add a demo each.
        self.assertEqual(features.count('<template data-tl-demo '), 13)
        for key in ('portal', 'accounts'):
            self.assertTrue((settings.BASE_DIR / 'static' / 'marketing' / 'see_it' / f'still-{key}.webp').exists(), key)
            self.assertTrue((settings.BASE_DIR / 'static' / 'marketing' / 'tiles' / f'{key}.webp').exists(), key)
        for still in ('horses', 'locations', 'health', 'office', 'charges'):
            self.assertIn(f'src="/static/marketing/videos/{still}.jpg"', features)
        # The 4 tiles of 15 December 2026 each have a still of their own demo's first screen.
        for key in ('feed', 'extras', 'rota', 'doortags'):
            self.assertIn(f'src="/static/marketing/see_it/still-{key}.webp"', features)
            self.assertTrue((settings.BASE_DIR / 'static' / 'marketing' / 'see_it' / f'still-{key}.webp').exists(), key)
        for html in (home, features):
            self.assertIn('data-tl-over hidden', html)
            self.assertIn('aria-label="Close the demo"', html)
            self.assertIn('data-tl-parts hidden', html)
            self.assertIn('Watch the full video', html)
            self.assertNotIn('Demo to build', html)

    def test_an_open_demo_plays_on_its_own_and_the_scroll_moves_it(self):
        # Your request of 15 December 2026: a demo plays when its tile is clicked, with no need to scroll. The
        # scroll speeds it up or takes it back, and a note says so; the timeline and a pause button control it.
        from django.conf import settings

        for path in ('/', '/features/'):
            html = self.client.get(path).content.decode()
            self.assertIn('aria-describedby="tl-over-hint"', html, path)
            self.assertIn('<button type="button" class="tl-play" data-tl-play aria-label="Pause the demo">', html, path)
            self.assertRegex(html, r'<input type="range" class="tl-time" min="0" max="1000" step="1" value="0" '
                                   r'aria-label="Where the demo is" data-tl-time>')
            self.assertIn('Scroll to speed up or go back', html, path)
            self.assertIn('Swipe to speed up or go back', html, path)
            self.assertNotIn('Scroll to see each step', html, path)
        static = settings.BASE_DIR / 'static'
        script = (static / 'js' / 'marketing.js').read_text()
        for part in ('frame = window.requestAnimationFrame(tick)', 'function lengthOf(times)', "e.key === 'ArrowRight'",
                     "'Play the demo again'", 'held = true;'):
            self.assertIn(part, script, part)
        # With less motion asked for, the scroll still moves the demo: the track stays.
        css = (static / 'css' / 'home.input.css').read_text()
        self.assertNotIn('.tl-over-track { height: auto; }', css)
        self.assertIn('@media (hover: none) and (pointer: coarse) { .tl-hint-wheel { display: none; }', css)


@override_settings(MARKETING_SITE_ENABLED=True, MARKETING_VIDEO_URL='', MARKETING_CONTACT_LIMIT_PER_HOUR=50)
class LiveAndNewsletterTests(TestCase):
    """Home: live numbers from every site on EquiTab, and the newsletter form (your request of 18 December 2026)."""

    def setUp(self):
        from django.core.cache import cache

        from .stats import LIVE_CACHE_KEY

        cache.delete(LIVE_CACHE_KEY)
        self.addCleanup(cache.delete, LIVE_CACHE_KEY)

    def test_home_shows_the_live_numbers_of_every_site(self):
        from core.models import Horse

        Horse.objects.create(name='Bramble')
        Horse.objects.create(name='Maple')
        html = self.client.get('/').content.decode()
        self.assertIn('Live across EquiTab', html)
        self.assertIn('Counted from every yard on EquiTab. Updated every hour.', html)
        self.assertIn('data-count="2">2</span><span class="mt-1 block text-xs leading-snug text-charcoal-light '
                      'sm:text-sm">horses on EquiTab</span>', html)
        # No yard is named: the numbers are every yard together.
        section = html[html.index('id="news"'):html.index('id="features"')]
        self.assertNotIn('our own yard', section)
        self.assertIn('EquiTab is growing quickly.', html)
        # The section sits between the tiles and "In the yard, on your phone".
        self.assertLess(html.index('id="tiles"'), html.index('id="news"'))
        self.assertLess(html.index('id="news"'), html.index('id="features"'))

    def test_with_no_numbers_only_the_form_shows(self):
        html = self.client.get('/').content.decode()
        self.assertNotIn('Live across EquiTab', html)
        self.assertIn('action="/newsletter/"', html)

    def test_the_new_points_on_the_phone_section(self):
        html = self.client.get('/').content.decode()
        for title in ('Add notes to a horse', 'Get notifications in real time', 'Split charges, quicker',
                      'Log receipts on the move'):
            self.assertIn(title, html)

    def test_a_signup_is_kept_once(self):
        from .models import NewsletterSignup

        for email in ('Jo@Example.com', 'jo@example.com'):
            response = self.client.post('/newsletter/', {'email': email})
            self.assertRedirects(response, '/?news=thanks#news', fetch_redirect_response=False)
        self.assertEqual(list(NewsletterSignup.objects.values_list('email', flat=True)), ['jo@example.com'])
        html = self.client.get('/?news=thanks').content.decode()
        self.assertIn('Thank you. You are on the list.', html)

    def test_a_wrong_address_is_not_kept(self):
        from .models import NewsletterSignup

        response = self.client.post('/newsletter/', {'email': 'not an email'})
        self.assertRedirects(response, '/?news=invalid#news', fetch_redirect_response=False)
        self.assertFalse(NewsletterSignup.objects.exists())
        html = self.client.get('/?news=invalid').content.decode()
        self.assertIn('aria-invalid="true"', html)

    def test_a_bot_is_thanked_and_nothing_is_kept(self):
        from .models import NewsletterSignup

        response = self.client.post('/newsletter/', {'email': 'bot@example.com', 'website': 'http://spam'})
        self.assertRedirects(response, '/?news=thanks#news', fetch_redirect_response=False)
        self.assertFalse(NewsletterSignup.objects.exists())

    def test_only_a_post_signs_up(self):
        self.assertEqual(self.client.get('/newsletter/').status_code, 405)
