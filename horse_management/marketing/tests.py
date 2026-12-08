"""The public marketing pages and the choice at ``/``."""

import re

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from core.roles_testutils import make_user_with_access

PAGES = ('marketing:pricing', 'marketing:contact')
OLD_PAGES = ('marketing:features', 'marketing:about')


@override_settings(MARKETING_SITE_ENABLED=True)
class SiteOnTests(TestCase):

    def test_a_visitor_at_the_root_gets_the_home_page(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'marketing/home.html')
        self.assertIn('Cookie', response['Vary'])

    def test_the_privacy_page_links_a_visitor_back_to_home(self):
        # The footer of every public page links to it (Privacy, Cookies).
        self.assertIn('<a href="/" class="text-sm font-medium text-forest hover:text-sage underline tap-pad">Back to Cgate home</a>',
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

    def test_the_old_features_and_about_pages_go_to_their_home_sections(self):
        self.assertRedirects(self.client.get(reverse('marketing:features')), '/#features',
                             status_code=301, fetch_redirect_response=False)
        self.assertRedirects(self.client.get(reverse('marketing:about')), '/#about',
                             status_code=301, fetch_redirect_response=False)

    def test_home_holds_the_features_and_about_sections(self):
        from .content import GROUPS

        html = self.client.get('/').content.decode()
        for key in ['features', 'about', 'yard', 'office'] + [group['key'] for group in GROUPS]:
            self.assertIn(f'id="{key}"', html)
        self.assertIn(escape("A map of your fields and stables, with who's in each."), html)
        # Training and Breeding are not out: a still under a sand tint, "Coming very soon", with their page.
        self.assertIn('Coming very soon', html)
        self.assertIn('/static/marketing/videos/training.jpg', html)
        self.assertIn('Become a build partner', html)
        self.assertIn('href="/features/manage/"', html)
        # The hero: the yard in the app (each horse with its owner), a charge added to Pip, then one
        # invoice out of it, to the owner and to Xero, in words for a screen reader too.
        self.assertIn("An example yard in Cgate: 24 horses, 3 health jobs due", html)
        self.assertIn("Pip's page is opened, and the farrier visit is added as a charge of £95.00 for Sarah Jones.", html)
        self.assertIn('Add a charge for Pip', html)
        # It walks through the app for about 13 seconds, so it has a pause button (WCAG 2.2.2). The script
        # shows it; without the script the picture is one still.
        self.assertRegex(html, r'<button type="button" hidden data-hd-toggle')
        self.assertIn('Pause the demo', html)
        self.assertIn('Less admin, better records, and every extra billed to the right owner.', html)
        self.assertIn('Make invoices', html)
        self.assertIn('Invoice INV00216', html)
        # No template texture, labels or scroll effects (docs/DESIGN_REVIEW.md).
        for old in ('pattern id=', 'mk-reveal', 'mk-fade-in', 'Livery yard management</p>'):
            self.assertNotIn(old, html)
        self.assertIn('Emailed to Sarah Jones', html)
        self.assertNotIn('QuickBooks', html)  # Not built: the site must not say it.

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

    def test_ask_for_a_demo_shows_at_every_width_and_sign_in_moves_to_the_phone_menu(self):
        """A phone has room for one button beside the menu: "Ask for a demo"."""
        html = self.client.get(reverse('marketing:pricing')).content.decode()
        header = html.split('<header', 1)[1].split('</header>', 1)[0]
        bar, menu = header.split('id="site-menu"', 1)
        demo = re.findall(rf'<a href="{reverse("marketing:contact")}" class="([^"]*)">Ask for a demo</a>', bar)
        self.assertEqual(len(demo), 1)
        self.assertNotIn('hidden', demo[0].split())
        self.assertIn('h-11', demo[0].split())                              # 44 px, for a finger
        sign_in = re.search(rf'<a href="{reverse("login")}" class="([^"]*)">Sign in</a>', bar).group(1).split()
        self.assertIn('hidden', sign_in)                                    # not on a phone ...
        self.assertIn('sm:inline-flex', sign_in)                            # ... from 640 px
        in_menu = re.search(rf'<a href="{reverse("login")}" class="([^"]*)">Sign in</a>', menu).group(1).split()
        self.assertIn('sm:hidden', in_menu)                                 # the phone menu has it instead
        self.assertNotIn('Ask for a demo', menu)

    def test_a_signed_in_user_on_a_marketing_page_is_offered_the_app(self):
        self.client.force_login(make_user_with_access('yard2', dashboard='full'))
        html = self.client.get(reverse('marketing:pricing')).content.decode()
        header = html.split('</header>', 1)[0]
        open_app = re.search(r'<a href="/" class="([^"]*)">Open Cgate</a>', header).group(1).split()
        self.assertNotIn('hidden', open_app)                                # on a phone too
        self.assertNotIn('>Sign in</a>', header)

    def test_the_sign_in_page_links_back_home(self):
        html = self.client.get(reverse('login')).content.decode()
        self.assertIn('Back to Cgate home', html)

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
        self.assertNotIn('Back to Cgate home', self.client.get(reverse('login')).content.decode())
        self.assertNotIn('Back to Cgate home', self.client.get(reverse('privacy_policy')).content.decode())


GOOD_POST = {
    'topic': 'demo', 'name': 'Sam Rider', 'email': 'sam@example.com', 'phone': '',
    'yard_name': 'Hill Farm', 'horses': '22', 'message': 'Line one\nLine <two>', 'consent': 'on',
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
        self.assertEqual((message.name, message.horses, message.yard_name), ('Sam Rider', 22, 'Hill Farm'))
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
        self.assertIn('How did you find Cgate? (optional)', html)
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

    def test_consent_and_name_and_email_are_needed(self):
        from .models import ContactMessage

        response = self.client.post(reverse('marketing:contact'), {'topic': 'demo'})
        self.assertEqual(response.status_code, 400)
        html = response.content.decode()
        self.assertIn('Tick this box', html)
        self.assertIn('aria-invalid="true"', html)
        self.assertEqual(ContactMessage.objects.count(), 0)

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
        html = self.client.post(reverse('marketing:contact'), {'topic': 'demo', 'email': 'nope'}).content.decode()
        opening = re.search(r'<div [^>]*data-error-summary[^>]*>', html).group(0)
        self.assertIn('tabindex="-1"', opening)                             # js/marketing.js focuses it
        summary = html.split(opening, 1)[1].split('</div>', 1)[0]
        self.assertIn('Check these answers', summary)
        self.assertEqual(re.findall(r'<a href="#([^"]+)"[^>]*>([^<]+)</a>', summary), [
            ('id_name', 'Enter your name.'),
            ('id_email', 'Enter an email address like name@example.com.'),
            ('id_consent', 'Tick this box, so we can reply to you.'),
        ])
        # It comes first in the form, and the message by each field stays.
        self.assertLess(html.index(opening), html.index('id="id_topic_0"'))
        self.assertIn('id="id_name-error"', html)
        self.assertIn('id="id_consent-error"', html)

    def test_a_missing_topic_links_to_the_first_choice(self):
        post = {key: value for key, value in GOOD_POST.items() if key != 'topic'}
        html = self.client.post(reverse('marketing:contact'), post).content.decode()
        self.assertIn('href="#id_topic_0"', html)
        self.assertIn('id="id_topic-error"', html)
        self.assertIn('aria-describedby="id_topic-error"', html)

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
        self.assertRegex(html, r'value="pricing"[^>]*checked')


@override_settings(MARKETING_SITE_ENABLED=True)
class PricingTests(TestCase):

    def test_core_and_pro_have_one_price_per_horse(self):
        from decimal import Decimal

        from .content import quote

        self.assertEqual(quote(1, 'core')['per_horse'], Decimal('5'))
        self.assertEqual(quote(1, 'pro')['per_horse'], Decimal('7'))     # Core + maps (+1) + invoicing (+1)

    def test_the_quote_adds_the_add_ons_per_horse(self):
        from decimal import Decimal

        from .content import quote

        q = quote(22, 'pro')
        self.assertEqual(q['monthly'], Decimal('154'))
        self.assertEqual(q['percent'], 25)
        self.assertEqual(q['offer_label'], '£115.50')
        q = quote(10, 'core', ['training', 'breeding'])                  # 5 + 1.50 + 0.50
        self.assertEqual(q['monthly'], Decimal('70'))
        self.assertEqual(q['partner'], ['Training', 'Breeding'])
        self.assertEqual(q['percent'], 25)
        self.assertEqual(q['offer_label'], '£37.50')                     # 25% off the plan; the add-ons are free

    def test_an_add_on_never_makes_the_offer_cheaper(self):
        """Decision D1 (docs/MARKETING_SITE_PLAN.md): the build-partner offer gave
        50% off, so a yard paid less by ticking a module it did not need."""
        from .content import ADDONS, quote

        for plan in ('core', 'pro'):
            for horses in (1, 7, 22, 250):
                alone = quote(horses, plan)
                for keys in ([a['key'] for a in ADDONS[:1]], [a['key'] for a in ADDONS]):
                    with_addons = quote(horses, plan, keys)
                    self.assertEqual(with_addons['offer_monthly'], alone['offer_monthly'], (plan, horses, keys))
                    self.assertGreater(with_addons['monthly'], alone['monthly'], (plan, horses, keys))

    def test_bad_input_is_made_safe(self):
        from .content import EXAMPLE_HORSES, quote, quote_from_spec

        self.assertEqual(quote('lots')['horses'], EXAMPLE_HORSES)
        self.assertEqual(quote(-4)['horses'], 1)
        self.assertEqual(quote(150)['horses'], 150)                      # no size limit
        self.assertEqual(quote(10**9)['horses'], 100_000)
        self.assertEqual(quote(5, 'gold')['plan']['key'], 'pro')
        self.assertEqual(quote_from_spec('horses=5&plan=core&addons=nope,training')['addon_keys'], ['training'])
        self.assertIsNone(quote_from_spec('plan=core'))

    def test_the_page_opens_on_pro_with_the_default_quote(self):
        html = self.client.get(reverse('marketing:pricing')).content.decode()
        self.assertIn('data-out="monthly">£140</span>', html)      # 20 x 7
        self.assertIn('a month + VAT', html)
        self.assertIn("No card needed. We'll reply within 1 working day.", html)
        for worry in ('Can we try it first?', 'Do we have to type in all our data?', 'What support do we get?',
                      'How does billing work?', 'What if we want to leave?'):
            self.assertIn(worry, html)
        # Core and Pro side by side: each feature group, and what every plan has.
        self.assertIn('Core and Pro, side by side', html)
        self.assertIn('Fields and stables', html)
        self.assertIn('Set up with you', html)
        self.assertIn('In build', html)
        self.assertRegex(html, r'value="pro"[^>]*checked')
        self.assertNotRegex(html, r'value="training"[^>]*checked')
        self.assertNotIn('C-vet', html)

    def test_a_large_yard_gets_a_price_with_no_cut_off(self):
        html = self.client.get(reverse('marketing:pricing') + '?horses=150').content.decode()
        self.assertIn('data-out="monthly">£1,050</span>', html)    # 150 x 7
        self.assertNotIn('More than 60', html)

    def test_a_link_can_open_the_calculator_with_choices(self):
        html = self.client.get(reverse('marketing:pricing') + '?plan=core&horses=12&addon=training').content.decode()
        self.assertIn('data-out="monthly">£78</span>', html)       # 12 x 6.50
        self.assertRegex(html, r'value="core"[^>]*checked')
        self.assertRegex(html, r'value="training"[^>]*checked')
        self.assertIn('Free while we build them', html)
        self.assertIn("costs nothing until it's out", html)
        self.assertNotIn('50% off', html)

    def test_claim_this_offer_carries_the_quote_to_the_contact_page(self):
        url = reverse('marketing:contact') + '?plan=core&horses=22&addon=breeding&topic=offer'
        html = self.client.get(url).content.decode()
        self.assertIn('Your quote', html)
        self.assertIn('£121', html)                                # 22 x 5.50
        self.assertIn('Core + Breeding', html)
        self.assertIn('25% off your first 6 months: £82.50 a month', html)     # 22 x 5 x 0.75
        self.assertIn("Breeding: free until it's out, and for 6 months after.", html)
        self.assertRegex(html, r'name="horses" value="22"')
        self.assertRegex(html, r'value="offer"[^>]*checked')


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
        post = {**GOOD_POST, 'topic': 'offer', 'quote_spec': 'horses=22&plan=pro&addons='}
        self.client.post(reverse('marketing:contact'), post)
        message = ContactMessage.objects.get()
        self.assertIn('22 horses', message.quote)
        self.assertIn('Pro · £154 a month + VAT', message.quote)
        self.assertIn('25% off for 6 months (£115.50 a month)', message.quote)
        self.assertIn('£154 a month + VAT', mail.outbox[0].alternatives[0][0])


class DemoDatesTests(TestCase):
    """The hero's invoice is for last month, with its real days (docs/MARKETING_SITE_PLAN.md, F9)."""

    def test_the_invoice_is_for_last_month_with_its_real_days(self):
        from datetime import date

        from .demo import home

        invoice = home(date(2027, 3, 10))['hero_invoice']                    # last month: February, 28 days
        self.assertEqual((invoice['number'], invoice['owner'], invoice['horse'], invoice['month']),
                         ('INV00216', 'Sarah Jones', 'Pip', 'February'))
        self.assertEqual(invoice['lines'], [('Full livery, 28 days', '£560.00'), ('Farrier: shod all round', '£95.00'),
                                            ('Wormer', '£12.50')])
        self.assertEqual(invoice['total'], '£667.50')                        # 28 x 20 + 95 + 12.50
        july = home(date(2027, 8, 3))['hero_invoice']                        # last month: July, 31 days
        self.assertEqual((july['month'], july['total']), ('July', '£727.50'))
        january = home(date(2027, 1, 1))['hero_invoice']                     # across the new year
        self.assertEqual((january['month'], january['lines'][0][0]), ('December', 'Full livery, 31 days'))



@override_settings(MARKETING_SITE_ENABLED=True)
class AreaTests(TestCase):
    """The features are grouped as the app is: Yard, Manage and Office (decision of 7 December 2026)."""

    def test_the_areas_follow_the_app_side_bar(self):
        from .content import AREAS, CORE_GROUPS, PRO_GROUPS, areas

        self.assertEqual([area['name'] for area in AREAS], ['Yard', 'Manage', 'Office'])
        by_key = {area['key']: area for area in areas()}
        self.assertEqual([g['key'] for g in by_key['yard']['groups']], ['horses', 'health', 'feed', 'maps'])
        self.assertEqual([a['key'] for a in by_key['manage']['addons']], ['training', 'breeding'])
        self.assertEqual([g['key'] for g in by_key['office']['groups']], ['owners', 'staff', 'invoicing', 'charges', 'xero'])
        # Staff is in Core; charge approvals go with invoicing in Pro.
        self.assertIn('staff', [g['key'] for g in CORE_GROUPS])
        self.assertIn('charges', [g['key'] for g in PRO_GROUPS])

    def test_home_shows_yard_and_office_and_tags_pro_only(self):
        html = self.client.get('/').content.decode()
        for key in ('yard', 'office', 'staff', 'charges', 'feed'):
            self.assertIn(f'id="{key}"', html)
        self.assertIn(escape("Logins, the week's rota, hours and holiday."), html)
        # Pro is tagged; Core is the default and has no tag.
        self.assertRegex(html, r'Extras, checked by the office<span class="mk-tag">Pro</span>')
        self.assertRegex(html, r'>Staff</dt>')
        self.assertNotIn('>Core</span>', html)

    def test_pricing_compares_core_and_pro_by_area(self):
        from .content import plan_table

        html = self.client.get(reverse('marketing:pricing')).content.decode()
        self.assertEqual([area['name'] for area in plan_table()], ['Yard', 'Office'])
        self.assertRegex(html, r'scope="rowgroup"[^>]*>Yard</th>')
        self.assertRegex(html, r'scope="rowgroup"[^>]*>Office</th>')
        # A Pro group: no tick for Core.
        row = re.search(r'<tr id="xero".*?</tr>', html, re.S).group(0)
        self.assertEqual(row.count('>Yes</span>'), 1)
        self.assertIn('>No</span>', row)


class TrialAndNoticeTests(TestCase):
    @override_settings(MARKETING_SITE_ENABLED=True)
    def test_home_and_faq_state_trial_and_notice(self):
        home = self.client.get('/').content.decode()
        self.assertIn('Free 30-day trial', home)
        self.assertIn("1 month's notice", home)  # the hero's small print
        pricing = self.client.get('/pricing/').content.decode()
        self.assertIn('a free 30-day trial', pricing)
        self.assertIn('1 month&#x27;s notice', pricing)


FILMS = override_settings(MARKETING_VIDEO_URL='https://videos.example.com/cgate/')


@override_settings(MARKETING_SITE_ENABLED=True, MARKETING_VIDEO_URL='')
class FeaturePageTests(TestCase):
    """A page for each area of the app, with its films (decision D10)."""

    def html(self, area):
        response = self.client.get(reverse('marketing:feature', args=[area]))
        self.assertEqual(response.status_code, 200, area)
        return response.content.decode()

    def test_each_area_has_a_page_with_its_groups(self):
        from .content import AREA_PAGES, area_page

        for key in ('yard', 'manage', 'office'):
            html = self.html(key)
            self.assertIn('<h1 id="page-title"', html)
            self.assertIn(escape(AREA_PAGES[key]['heading']), html)
            # The tabs mark this area only.
            for other in AREA_PAGES:
                marked = rf'href="/features/{other}/"[^>]*aria-current="page"'
                (self.assertRegex if other == key else self.assertNotRegex)(html, marked)
            for group in area_page(key)['groups']:
                self.assertIn(f'id="{group["key"]}"', html)
        self.assertIn('Become a build partner', self.html('manage'))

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
        html = self.html('yard')
        self.assertNotIn('<video', html)
        self.assertIn('/static/marketing/videos/horses.jpg', html)
        self.assertIn('Record a vaccination in two taps', html)
        self.assertNotIn('data-start', html)
        self.assertNotIn('VideoObject', html)

    @FILMS
    def test_with_the_films_on_line_each_plays_with_its_steps(self):
        html = self.html('office')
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
        # Training and Breeding are not out: the Manage page shows the still under a sand tint, with
        # "Coming very soon", and no film, steps or video search data.
        html = self.html('manage')
        self.assertIn('Coming very soon', html)
        self.assertIn('/static/marketing/videos/training.jpg', html)
        self.assertNotIn('<video', html)
        self.assertNotIn('data-start', html)
        self.assertNotIn('VideoObject', html)
        self.assertIn('in this picture are invented', html)

    @FILMS
    def test_with_the_films_on_line_search_engines_see_each_film(self):
        import json

        found = re.search(r'<script type="application/ld\+json">(.*?)</script>', self.html('yard'), re.S)
        films = json.loads(found.group(1))
        self.assertEqual([film['name'] for film in films],
                         ['Locations in Cgate', 'Horses in Cgate', 'Health in Cgate', 'A horse comes back in Cgate'])
        self.assertEqual(films[0]['@type'], 'VideoObject')
        self.assertEqual(films[0]['contentUrl'], 'https://videos.example.com/cgate/locations.mp4')
        self.assertTrue(films[0]['thumbnailUrl'].endswith('/static/marketing/videos/locations.jpg'))
        self.assertRegex(films[0]['duration'], r'^PT\d+S$')

    @FILMS
    def test_each_film_step_shows_its_time_and_jumps_there(self):
        from .videos import chapters

        html = self.html('yard')
        start, label = chapters('locations')[0][0]
        self.assertIn(f'data-start="{round(start, 2)}"', html)
        self.assertRegex(html, rf'>{int(start) // 60}:{int(start) % 60:02d}</span>{re.escape(escape(label))}')
        self.assertNotIn('Shows:', html)

    def test_home_links_to_each_page(self):
        html = self.client.get('/').content.decode()
        for key in ('yard', 'manage', 'office'):
            self.assertIn(f'href="/features/{key}/"', html)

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
        self.assertIn('href="/features/yard/"', html)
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
    """"See it working" on Home: the quick versions of the real videos, Locations first."""

    def test_the_tabs_follow_home_videos_with_locations_first(self):
        from .content import HOME_VIDEOS, VIDEOS

        html = self.client.get('/').content.decode()
        self.assertEqual(HOME_VIDEOS[0], 'locations')
        # Every film has a tab, but a film whose features are not out yet ("soon").
        self.assertEqual(sorted(HOME_VIDEOS), sorted(video['key'] for video in VIDEOS if not video.get('soon')))
        self.assertNotIn('quick-tab-training', html)
        tabs = re.findall(r'role="tab" id="quick-tab-([a-z]+)"', html)
        self.assertEqual(tabs, HOME_VIDEOS)
        self.assertIn('href="/features/yard/#film-locations"', html)
        self.assertNotIn('data-showcase', html)  # The hand-built demo is gone.

    def test_without_the_films_on_line_each_tab_shows_its_poster(self):
        html = self.client.get('/').content.decode()
        self.assertNotIn('<video', html)
        self.assertIn('/static/marketing/videos/locations.jpg', html)

    @FILMS
    def test_with_the_films_on_line_each_tab_plays_its_quick_version(self):
        html = self.client.get('/').content.decode()
        self.assertIn('<source src="https://videos.example.com/cgate/quick/locations.mp4" type="video/mp4">', html)
        from .content import HOME_VIDEOS

        self.assertEqual(html.count('<video'), len(HOME_VIDEOS))  # One for each tab: not Training, not out yet.

    def test_each_quick_version_keeps_steps_that_its_video_has(self):
        from .content import VIDEOS
        from .videos import chapters

        for video in VIDEOS:
            speed, labels = video['quick']
            steps, _length = chapters(video['key'])
            self.assertGreater(speed, 1, video['key'])
            for label in labels:
                self.assertIn(label, [text for _start, text in steps], video['key'])

    def test_locations_leads_the_yard_page(self):
        html = self.client.get(reverse('marketing:feature', args=['yard'])).content.decode()
        films = re.findall(r'<article id="film-([a-z]+)"', html)
        self.assertEqual(films[0], 'locations')
        self.assertIn('<h3 id="film-locations-title"', html)
        self.assertRegex(html, r'id="film-locations-title"[^>]*>Locations</h3>')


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
            # The Pro plan box shows only on a page with points (the Office pages).
            self.assertEqual('£7 per horse, per month' in html, bool(page.get('points')), slug)
            self.assertIn('Last updated <time datetime="2026-12-08">8 December 2026</time>', html, slug)

    def test_the_buyers_guide_has_its_checks_and_says_when_cgate_is_not_right(self):
        from .content import TOPIC_PAGES

        page = TOPIC_PAGES['how-to-choose-livery-yard-software']
        html = self.client.get('/how-to-choose-livery-yard-software/').content.decode()
        self.assertIn('>10 checks</h2>', html)
        for title, _look_for, in_cgate in page['checklist']:
            self.assertIn(escape(title), html)
            self.assertIn(escape(in_cgate), html)
        self.assertIn('When Cgate is not the right choice', html)
        self.assertIn('Cgate links to Xero only.', html)
        self.assertIn('Cgate does not do bookings.', html)
        self.assertIn('30 horses on Pro is £210 a month, plus VAT.', html)
        self.assertIn('href="/features/yard/"', html)  # "Everything in Yard"

    def test_the_spreadsheet_guide_compares_task_by_task(self):
        from .content import TOPIC_PAGES

        html = self.client.get('/livery-yard-spreadsheet/').content.decode()
        self.assertIn('Which one fits your yard', html)
        self.assertIn('Moving from a spreadsheet', html)
        self.assertIn('>In Cgate</th>', html)
        for task, sheet, cgate in TOPIC_PAGES['livery-yard-spreadsheet']['compare']:
            self.assertIn(f'sm:py-3">{escape(task)}</th>', html)
            self.assertIn(escape(sheet), html)
            self.assertIn(escape(cgate), html)
        self.assertNotIn('Who does what', html)
        self.assertNotIn('When Cgate is not the right choice', html)

    def test_the_xero_page_says_xero_only(self):
        html = self.client.get('/xero-for-livery-yards/').content.decode()
        self.assertIn('Not today. Cgate works with Xero only.', html)

    def test_the_xero_page_says_cgate_is_the_yard_side_not_the_accounts(self):
        html = self.client.get('/xero-for-livery-yards/').content.decode()
        self.assertIn('Cgate is not accounting software.', html)
        self.assertIn('Who does what', html)
        self.assertIn(escape("Cgate: the yard's side"), html)
        self.assertIn('Xero: your accounts', html)
        self.assertIn('Is Cgate accounting software?', html)

    def test_the_pages_link_to_each_other_and_from_office(self):
        xero = self.client.get('/xero-for-livery-yards/').content.decode()
        self.assertIn('href="/livery-yard-invoicing/"', xero)
        office = self.client.get(reverse('marketing:feature', args=['office'])).content.decode()
        self.assertIn('href="/xero-for-livery-yards/"', office)
        self.assertIn('href="/livery-yard-invoicing/"', office)
        # The Yard page's own links (the footer links every guide on every page).
        yard = self.client.get(reverse('marketing:feature', args=['yard'])).content.decode()
        main = yard[yard.index('<main'):yard.index('</main>')]
        self.assertNotIn('href="/xero-for-livery-yards/"', main)

    @override_settings(MARKETING_SITE_ENABLED=False)
    def test_with_the_site_off_they_are_not_found(self):
        self.assertEqual(self.client.get('/xero-for-livery-yards/').status_code, 404)
