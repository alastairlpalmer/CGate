"""The QR code on a door tag: ``/t/<key>/`` (docs/DOOR_TAG_QR_PLAN.md, section 4).

No sign-in is needed: the key in the address finds the horse and its
yard (core/tag_links.py).

- A person of the horse's yard, with access to horses, goes to the
  horse's page, with the Quick log card on top (``?scan=1``). If they
  work in another of their yards now, the app changes to this yard.
- Every other person sees the page for visitors: the facts on the tag
  and a button to call the yard, in EquiTab's colours. A farrier's or a
  vet's login sees it too.
- A wrong or old key gives "This code no longer works".
"""

from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.http import require_GET

from core import ratelimit, tag_links
from core.audit import client_ip
from core.auth_backends import signed_in_by_farrier_qr

# The link to EquiTab's Home page (marketing.views.root), under "This
# yard runs on EquiTab".
EQUITAB_LINK_PARAMS = {'utm_source': 'door-tag', 'utm_medium': 'qr', 'utm_campaign': 'guest-page'}


def equitab_url():
    return settings.SITE_URL.rstrip('/') + '/?' + urlencode(EQUITAB_LINK_PARAMS)


def _private(response):
    # The key is in the address: keep it out of other sites' logs, of
    # caches and of search engines.
    response['Referrer-Policy'] = 'no-referrer'
    response['Cache-Control'] = 'private, no-store'
    response['X-Robots-Tag'] = 'noindex, nofollow'
    return response


def _too_many():
    return _private(HttpResponse(
        'Too many scans from this address. Wait 15 minutes, then try again.',
        status=429, content_type='text/plain; charset=utf-8'))


def _portal_login(user):
    """A farrier's login (``is_provider_only``) or a vet's login (the C-vet
    Vet role: Full on C-vet and no dashboard, as cvet's own rule). They
    get the page for visitors."""
    from ..permissions import LEVEL_FULL, LEVEL_HIDDEN, access_map, is_provider_only

    levels = access_map(user)
    vet_only = levels.get('cvet') == LEVEL_FULL and levels.get('dashboard') == LEVEL_HIDDEN
    return is_provider_only(user) or vet_only


def _member_access(request, organisation_id):
    """The person's membership of the yard if they may open the horse's
    page there, else None. A farrier's or a vet's login: None."""
    from organisations.context import organisation_context
    from organisations.models import Membership

    from ..permissions import LEVEL_VIEW, has_feature_access, remember_role

    user = request.user
    if not user.is_authenticated or signed_in_by_farrier_qr(request):
        return None  # a farrier's QR code session stays in its own yard
    # In the horse's yard: row-level security shows a yard's roles only
    # while that yard is current (PostgreSQL).
    with organisation_context(organisation_id):
        membership = (
            Membership.objects.select_related('role', 'organisation')
            .filter(user_id=user.pk, organisation_id=organisation_id).first()
        )
        if membership is None or not membership.organisation.is_open:
            return None
        remember_role(user, membership.role, organisation_id)
        if _portal_login(user):
            return None
        if not has_feature_access(user, 'horses', LEVEL_VIEW):
            return None
    return membership


def _horse_page(request, link, membership):
    """To the horse's page in the app, in the horse's yard."""
    from organisations import support
    from organisations.context import current_organisation_id
    from organisations.middleware import choose_yard

    if current_organisation_id() != link.organisation_id:
        support.end(request, why='Support changed to their own yard (a door tag QR code).')
        choose_yard(request, link.organisation_id)
        messages.info(request, f"You are now working in {membership.organisation.name}.")
    return redirect(reverse('horse_detail', args=[link.horse_id]) + '?scan=1')


@require_GET
def horse_scan(request, key):
    ip = client_ip(request) or ''
    window = settings.TAG_SCAN_LIMIT_WINDOW
    link = tag_links.find(key)
    if link is None:
        if not ratelimit.allow('tag-scan-wrong', ip, settings.TAG_SCAN_WRONG_LIMIT_PER_IP, window):
            return _too_many()
        return _private(render(request, 'tag_scan/gone.html', {'equitab_url': equitab_url()}, status=404))

    membership = _member_access(request, link.organisation_id)
    if membership is not None:
        return _horse_page(request, link, membership)

    if not ratelimit.allow('tag-scan-guest', ip, settings.TAG_SCAN_GUEST_LIMIT_PER_IP, window):
        return _too_many()
    from organisations.middleware import use_yard_of

    use_yard_of(request, link)
    return _private(render(request, 'tag_scan/guest.html', guest_context(request, link)))


def guest_context(request, link):
    """What the page for visitors shows. Never the owners' names."""
    from racing.access import racing_on
    from racing.door_tags import TagView
    from racing.models import DoorTagSettings

    from ..models import BusinessSettings

    horse = link.horse
    business = BusinessSettings.get_settings()
    defaults = DoorTagSettings.load()
    # Racing off for the yard: its door tag settings are hidden, so the
    # page shows only the yard.
    full = defaults.guest_page and racing_on(link.organisation_id) and horse.is_active
    context = {
        'horse': horse,
        'key': link.key,
        'business': business,
        'phone_link': ''.join(ch for ch in business.phone if ch.isdigit() or ch == '+'),
        'full': full,
        'gone': not horse.is_active,
        'sign_in_url': reverse('login') + '?' + urlencode({'next': request.path}),
        'equitab_url': equitab_url(),
    }
    if full:
        view = TagView(horse)
        content = view.content()
        facts = [
            ('Breeding', content.breeding),
            ('Dam', content.dam_line),
            ('Born', content.born),
        ]
        if not content.silks:
            facts.append(('Colours', content.colours_words))
        context.update({
            'name': content.name or horse.name,
            'box': content.box,
            'silks': content.silks,
            'colours_words': content.colours_words,
            'strip': _strip(content.silks),
            'facts': [(title, text) for title, text in facts if text],
            'notes': content.notes,
            'photo': bool(defaults.guest_photo and horse.photo),
        })
    return context


def _strip(silks):
    """The colours of the silks, for the strip under the header."""
    if silks is None:
        return []
    return [silks.hex(key) for key in silks.colour_set()]


@require_GET
def horse_scan_photo(request, key):
    """The horse's profile photo, for the page for visitors, if the yard
    shows it. ``/media/horses/`` is for staff only, so it comes through
    the key."""
    from django.http import FileResponse
    from organisations.middleware import use_yard_of
    from racing.models import DoorTagSettings

    link = tag_links.find(key)
    if link is None:
        raise Http404
    ip = client_ip(request) or ''
    if not ratelimit.allow('tag-scan-guest', ip, settings.TAG_SCAN_GUEST_LIMIT_PER_IP,
                           settings.TAG_SCAN_LIMIT_WINDOW):
        return _too_many()
    use_yard_of(request, link)
    defaults = DoorTagSettings.load()
    horse = link.horse
    field = horse.photo_display or horse.photo_thumb or horse.photo
    if not (defaults.guest_page and defaults.guest_photo and horse.is_active and field):
        raise Http404
    response = FileResponse(field.open('rb'))
    response['X-Content-Type-Options'] = 'nosniff'
    return _private(response)
