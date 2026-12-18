"""The public marketing pages, for visitors who are not signed in.

``MARKETING_SITE_ENABLED`` turns the site on. While it is off, ``/``
works as it did before (the dashboard, or the sign-in page for a
visitor) and the other marketing pages are "not found". This lets the
site be built in steps and turned on when the words are ready.
"""

import logging
from urllib.parse import urlencode

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.cache import patch_vary_headers
from django.utils.html import escape
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST, require_safe

from . import content, demo, help_centre, search, stats, videos
from .forms import ContactForm, NewsletterForm
from .models import ContactMessage

logger = logging.getLogger(__name__)


def site_enabled():
    return bool(getattr(settings, 'MARKETING_SITE_ENABLED', False))


def _wants_the_app(request):
    """True when ``/`` must be the dashboard (or its sign-in redirect).

    Only a plain page load by a visitor gets the Home page. A request
    from inside the app (htmx, a background poll), a form post, or the
    installed phone app (its start address is ``/?source=app``) keeps
    the old behaviour: a signed-out user goes to the sign-in page.
    """
    return (
        request.user.is_authenticated
        or not site_enabled()
        or request.method not in ('GET', 'HEAD')
        or request.headers.get('HX-Request')
        or request.headers.get('X-Background')
        or request.GET.get('source') == 'app'
    )


def _demos(today):
    """The data of the feature tiles' demos (templates/marketing/see_it/), on
    Home and the Features page. Every name is invented; the dates move with today."""
    return {
        'sd_horses': content.SD_HORSES, 'sd_locations': content.SD_LOCATIONS, 'sd_office': content.SD_OFFICE,
        'sd_health': content.SD_HEALTH, 'sd_notes': content.SD_NOTES, 'updates_silks': demo.owner_silks(),
        'sd_today': today, 'sd_feed': demo.feed(today), 'sd_rota': demo.rota(today), 'sd_tags': demo.door_tags(today),
        'sd_portal': content.SD_PORTAL, 'sd_accounts': content.sd_accounts(),
    }


def root(request):
    """``/``: the dashboard for a signed-in user, Home for a visitor."""
    if _wants_the_app(request):
        from core.views import dashboard

        response = dashboard(request)
    else:
        # The tiles' dates move with today (marketing/demo.py).
        today = timezone.localdate()
        response = render(request, 'marketing/home.html', {
            'page': 'home', 'mobile': content.MOBILE,
            # The main feature tiles: each opens its full-screen demo (videos.tiles), then "See more".
            'tiles': videos.tiles(content.TILES['tiles']), 'tiles_words': content.TILES, **_demos(today),
            'l2h_fields': content.L2H_FIELDS, 'l2h_horses': content.L2H_HORSES, 'offers': content.offer_panels(),
            'invoice_visits': content.INVOICE_VISITS, 'invoice_visits_said': content.INVOICE_VISITS_SAID,
            'hero_yards': content.HERO_YARDS, 'hero_yards_said': content.HERO_YARDS_SAID,
            'from_price': content.FROM_PRICE, 'crm_roles': content.crm_roles(),
            'crm_phone': content.CRM_PHONE,
            'finances': content.finance_year(),
            'trial': content.TRIAL, 'notice': content.NOTICE,
            # Live numbers from every yard on EquiTab, and the newsletter form (18 December 2026; _live.html).
            'live': content.LIVE, 'live_stats': stats.live_stats(),
            'news_state': request.GET.get('news', ''),
        })
        search.mark_indexable(response)
    # The same address gives two pages, chosen by the session cookie.
    patch_vary_headers(response, ('Cookie',))
    return response


def not_found(request, exception):
    """The "not found" page (handler404). A visitor who is not signed in
    gets it in the site's style, with links to the public pages. Inside
    the app, it is the app's page, as before."""
    from django.views.defaults import page_not_found

    if _wants_the_app(request):
        return page_not_found(request, exception)
    return render(request, 'marketing/404.html', {'areas': content.AREAS}, status=404)


@require_GET
def topic(request, slug):
    """A page made for one search: /xero-for-livery-yards/, /livery-yard-invoicing/ (content.TOPIC_PAGES)."""
    page = content.topic_page(slug) if site_enabled() else None
    if page is None:
        raise Http404
    page['videos'] = [videos.film(video) for video in page['videos']]
    return render(request, 'marketing/topic.html', {
        'page': 'features', 'topic': page, 'price_line': content.PRICE_LINE,
        # The example door tag (racing), drawn by the app's own tag code.
        'door_tag': demo.door_tag(timezone.localdate()) if page.get('door_tag') else None,
        # The share picture (tools/og_image/): a still from its first film.
        'og_image': f'marketing/og/{slug}.jpg', 'og_image_alt': page['og_image_alt'],
    })


def _tile_back(key):
    """The back of a tile on the Features page: its feature groups (content.
    FEATURE_DETAILS), each with its points and its example sheet, if it has one
    (content.FEATURE_VISUALS), and their help guides, once each.
    Door tags, Never miss a thing, Payment portal, Accounts and tax, Training
    and Breeding have no group: they show their own points or line."""
    groups = {group['key']: group for group in content.GROUPS}
    if key in content.FEATURE_DETAILS:
        shown = [{**groups[name], 'visual': content.FEATURE_VISUALS.get(name)}
                 for name in content.FEATURE_DETAILS[key]]
        slugs = dict.fromkeys(content.GROUP_GUIDES.get(group['key'], '') for group in shown)
        return {'groups': shown, 'guides': [guide for guide in map(help_centre.guide, slugs) if guide]}
    if key == 'doortags':
        return {'groups': [{'title': content.DOOR_TAG['title'], 'points': content.DOOR_TAG['points']}], 'guides': []}
    if key == 'portal':
        return {'groups': [{'title': content.FEATURE_TILES['portal']['title'], **content.PORTAL}], 'guides': []}
    if key == 'accounts':
        jobs = [f'{name}: {often.lower()}' for name, often, _months in content.FINANCES['jobs']]
        return {'groups': [{'title': content.FEATURE_TILES['accounts']['title'], 'line': content.ACCOUNTS['line'],
                            'points': jobs}], 'guides': [],
                'link': {'href': f"{reverse('marketing:contact')}?topic=finances", 'title': content.ACCOUNTS['link']}}
    if key == 'notifications':
        demo = next(demo for demo in content.SCROLL_DEMOS if demo['key'] == key)
        return {'groups': [{'title': demo['title'], 'line': demo['line'], 'points': []}],
                'guides': [guide for guide in [help_centre.guide('notifications')] if guide]}
    coming = next(item for item in content.COMING if item['key'] == key)
    return {'groups': [{'title': coming['name'], 'line': coming['line'], 'points': coming['points']}], 'guides': [],
            'note': f'{coming["status"]}. In Pro, when it\'s out.'}


@require_GET
def features(request):
    """/features/: every part of EquiTab as a tile that opens its demo, in the
    tile design of Home (your request of 15 December 2026), in four parts:
    Yard, Office, For everyone and Coming soon. Each tile folds over to show
    what is in it, with its help guides (your request of 16 December 2026)."""
    if not site_enabled():
        raise Http404
    page = content.FEATURES_PAGE
    parts = [{**part, 'tiles': [{**tile, 'back': _tile_back(tile['key'])} for tile in videos.tiles(
        [{**content.FEATURE_TILES[key], 'key': key} for key in part['tiles']])]} for part in page['parts']]
    # The search pages, linked from the foot of the page ("Read next").
    topics = [{'slug': slug, 'heading': topic['heading']} for slug, topic in content.TOPIC_PAGES.items()]
    response = render(request, 'marketing/features.html', {
        'page': 'features', 'features': page, 'parts': parts,
        'partner': content.PARTNER, 'topics': topics, **_demos(timezone.localdate()),
        'og_image': page['og_image'], 'og_image_alt': page['og_image_alt'],
    })
    return response


@require_GET
def feature(request, area):
    """The old feature pages (/features/yard/, /features/manage/,
    /features/office/): each goes to its part of /features/, for good."""
    if not site_enabled() or area not in content.FEATURE_ANCHORS:
        raise Http404
    return redirect(f"{reverse('marketing:features')}#{content.FEATURE_ANCHORS[area]}", permanent=True)


@require_GET
def pricing(request):
    """The Pricing page: Basic, Pro and the Accountancy add-on, then a table that compares Basic and Pro."""
    if not site_enabled():
        raise Http404
    return render(request, 'marketing/pricing.html', {
        'page': 'pricing', 'plans': content.PLANS, 'accountancy': content.ACCOUNTANCY,
        'compare': content.COMPARE, 'included': content.INCLUDED, 'setup': content.SETUP,
        'example_horses': content.EXAMPLE_HORSES,
        'faq': content.PRICING_FAQ, 'from_price': content.FROM_PRICE,
        'og_image': 'marketing/og/pricing.jpg',
        'og_image_alt': f'EquiTab pricing: Basic and Pro, from {content.FROM_PRICE} a month, and the Accountancy '
                        'add-on.',
    })


@require_GET
def about(request):
    """The About page: how EquiTab started (content.ABOUT)."""
    if not site_enabled():
        raise Http404
    return render(request, 'marketing/about.html', {
        'page': 'about', 'about': content.ABOUT, 'coming_next': content.COMING_NEXT, 'stats': stats.about_stats(),
        'og_image': 'marketing/og/about.jpg',
        'og_image_alt': 'About EquiTab: a horse CRM, built by those doing it.',
    })


@require_GET
def your_data(request):
    """Your data: how EquiTab keeps a yard's records safe (content.YOUR_DATA, your request of 13 December 2026)."""
    if not site_enabled():
        raise Http404
    return render(request, 'marketing/your_data.html', {
        'page': 'your-data', 'data': content.YOUR_DATA,
        'og_image': 'marketing/og/your-data.jpg', 'og_image_alt': content.YOUR_DATA['og_image_alt'],
    })


@require_GET
def help_index(request):
    """/help-centre/: the guides that a visitor can read (content.HELP_CENTRE)."""
    if not site_enabled():
        raise Http404
    return render(request, 'marketing/help_centre.html', {
        'page': 'help', 'help': content.HELP_CENTRE, 'groups': help_centre.grouped(),
        'og_image': 'marketing/og/help-centre.jpg', 'og_image_alt': content.HELP_CENTRE['og_image_alt'],
    })


@require_GET
def help_guide(request, slug):
    """/help-centre/<slug>/: one guide, with the same words as in the app."""
    guide = help_centre.guide(slug) if site_enabled() else None
    if guide is None:
        raise Http404
    article = help_centre.article(guide)
    return render(request, 'marketing/help_guide.html', {
        'page': 'help', 'help': content.HELP_CENTRE, 'guide': guide, 'article': article,
        'faq': help_centre.faq(article), 'groups': help_centre.grouped(),
        'og_image': 'marketing/og/help-centre.jpg', 'og_image_alt': f'{guide.title}: an EquiTab help guide.',
    })


@require_http_methods(['GET', 'HEAD', 'POST'])
def contact(request):
    """The Contact page and its form.

    A message is saved first, then emailed to MARKETING_CONTACT_EMAIL. A
    bot (the hidden field filled) is thanked and nothing is saved. Too many
    sends from one address in an hour are refused.
    """
    from core import ratelimit
    from core.audit import client_ip

    if not site_enabled():
        raise Http404
    sent = request.GET.get('sent') == '1'
    initial = {}
    if request.GET.get('topic') in ContactMessage.Topic.values:
        initial['topic'] = request.GET['topic']
    if request.GET.get('plan'):
        # A plan's button on Pricing (plan=pro), with horses=22 if a link gives it.
        initial['quote_spec'] = urlencode({key: request.GET[key] for key in ('plan', 'horses') if request.GET.get(key)})
        chosen = content.quote_from_spec(initial['quote_spec'])
        if chosen and chosen['horses']:
            initial['horses'] = chosen['horses']
    form = ContactForm(initial=initial)
    status = 200
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_bot():
            return redirect(f"{request.path}?sent=1")
        ip = client_ip(request) or ''
        if not ratelimit.allow('marketing-contact', ip, settings.MARKETING_CONTACT_LIMIT_PER_HOUR, 3600):
            form.add_error(None, 'Too many messages from this address. Try again in an hour, or email us.')
            status = 429
        elif form.is_valid():
            message = form.save(commit=False)
            chosen = content.quote_from_spec(form.cleaned_data.get('quote_spec'))
            if chosen and message.horses:
                chosen = content.quote(chosen['key'], message.horses)
            if chosen:
                message.quote = content.quote_summary(chosen)[:500]
            message.save()
            _email_team(request, message)
            return redirect(f"{request.path}?sent=1")
        else:
            status = 400
    spec = form['quote_spec'].value()
    return render(request, 'marketing/contact.html', {
        'quote': content.quote_from_spec(spec),
        'page': 'contact', 'form': form, 'sent': sent, 'support': content.CONTACT_SUPPORT,
        'og_image': 'marketing/og/contact.jpg',
        'og_image_alt': 'EquiTab: get in touch. Ask for a demo or a free trial.',
    }, status=status)


@csrf_exempt
@require_POST
def newsletter(request):
    """The newsletter form on Home. The address is kept, then the visitor goes back to the form.

    A bot (the hidden field filled) is thanked and nothing is kept. Too many
    sends from one address in an hour are refused. With no script, the
    answer is the Home page, at the form, with a line that says what happened.

    No CSRF check: Home sets no cookie for a visitor (marketing/test_cookies.py),
    so it has no token to send. The worst a forged post can do is add an
    address to the list, which only ever gets news.
    """
    from core import ratelimit
    from core.audit import client_ip

    if not site_enabled():
        raise Http404
    home = reverse('dashboard')  # '/': Home, for a visitor.
    form = NewsletterForm(request.POST)
    if form.is_bot():
        return redirect(f'{home}?news=thanks#news')
    ip = client_ip(request) or ''
    if not ratelimit.allow('marketing-newsletter', ip, settings.MARKETING_CONTACT_LIMIT_PER_HOUR, 3600):
        return redirect(f'{home}?news=busy#news')
    if not form.is_valid():
        return redirect(f'{home}?news=invalid#news')
    form.save()
    return redirect(f'{home}?news=thanks#news')


def _email_team(request, message):
    """Send the message to the team. A failure is logged; the message stays saved."""
    from notifications import mail

    to = [address for address in settings.MARKETING_CONTACT_EMAIL.split(',') if address.strip()]
    if not to:
        return
    rows = [
        ('Topic', message.get_topic_display()), ('Name', message.name), ('Email', message.email),
        ('Phone', message.phone), ('Yard', message.yard_name),
        ('Horses', '' if message.horses is None else str(message.horses)),
        ('Quote', message.quote), ('Found us through', message.get_found_via_display()),
    ]
    body = ''.join(f'<p><strong>{label}:</strong> {escape(value)}</p>' for label, value in rows if value)
    if message.message:
        body += '<p><strong>Message:</strong></p><p>' + escape(message.message).replace('\n', '<br>') + '</p>'
    try:
        email = mail.message(f'EquiTab website: {message.get_topic_display()} from {message.name}'[:200],
                             body, [address.strip() for address in to])
        email.reply_to = [message.email]
        email.send()
    except Exception:
        logger.exception('Contact message %s was saved but not emailed', message.pk)
        return
    message.emailed_at = timezone.now()
    message.save(update_fields=['emailed_at'])


@require_safe
def robots_txt(request):
    """``/robots.txt``: the public pages and the static files they use.

    Search crawlers follow the ``*`` rules. AI crawlers and AI tools
    (search.AI_CRAWLERS) are named in the same group, so each one sees
    that it may read the public pages. While the site is off, or on a host
    that is not the main address, nothing may be crawled.
    """
    if site_enabled() and search.on_main_host(request):
        lines = [
            'User-agent: *',
            *(f'User-agent: {name}' for name in search.AI_CRAWLERS),
            'Allow: /$',  # Home only: "/" alone would allow every path.
            *(f'Allow: {path}' for path in search.ROBOTS_ALLOW),
            'Allow: /sitemap.xml',  # A crawler may skip a sitemap that these rules block.
            # The sign-in page is linked from every page. Google must read
            # its noindex header, or it can list the bare address.
            'Allow: /accounts/login/',
            *([f'Allow: /{key}.txt'] if (key := settings.INDEXNOW_KEY.strip()) else []),  # IndexNow
            'Allow: /static/',
            'Disallow: /',
            '',
            f'Sitemap: {search.base_url(request)}/sitemap.xml',
        ]
    else:
        lines = ['User-agent: *', 'Disallow: /']
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain; charset=utf-8')


@require_safe
def indexnow_key(request, key):
    """``/<key>.txt``: the IndexNow key (INDEXNOW_KEY), on the main address only.

    Bing reads it to check that a list of changed pages comes from this
    site (docs/AI_SEARCH_PLAN.md). Any other name is not found.
    """
    expected = settings.INDEXNOW_KEY.strip()
    if not (expected and key == expected and site_enabled() and search.on_main_host(request)):
        raise Http404
    response = HttpResponse(expected, content_type='text/plain; charset=utf-8')
    response['X-Robots-Tag'] = 'noindex'
    return response


@require_safe
def sitemap_xml(request):
    """``/sitemap.xml``: the public pages, on the main address."""
    if not site_enabled():
        raise Http404
    urls = ''.join(
        f'  <url><loc>{escape(search.absolute_url(request, path))}</loc></url>\n' for path in search.PUBLIC_PATHS
    )
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n'
    )
    return HttpResponse(body, content_type='application/xml')
