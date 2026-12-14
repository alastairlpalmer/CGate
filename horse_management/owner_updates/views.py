"""Owner updates: the Ready to send screen, the edit pop-up, quick updates,
race entries, and each owner's page from a link (docs/OWNER_UPDATES.md)."""

from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.db.models import Max, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import Horse, HorsePhoto, Owner, OwnershipShare, Placement, PRIMARY_SHARE_ORDER
from core.permissions import LEVEL_FULL, LEVEL_VIEW, feature_required, has_feature_access
from core.views._popup import is_popup_request, popup_saved_response

from . import sending
from .attention import stale_horses
from .drafting import draft_for_race, draft_weekly, horses_on_the_yard
from .forms import OwnerUpdateForm, QuickUpdateForm, RaceEntryForm
from .models import OwnerLink, OwnerUpdate, RaceEntry


def updates_on(level=LEVEL_FULL):
    """The Owners feature at ``level``, and 404 while the switch is off."""
    def decorator(view):
        @wraps(view)
        @feature_required('owners', level)
        def wrapped(request, *args, **kwargs):
            if not settings.OWNER_UPDATES_ENABLED:
                raise Http404
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


def _owners_by_horse(horse_ids):
    """``{horse pk: [owner, ...]}``, primary contact first, in two queries.
    A horse with no shares has the owner of its open stay."""
    owners = {}
    shares = (OwnershipShare.objects.filter(horse_id__in=horse_ids).select_related('owner')
              .order_by('horse_id', *PRIMARY_SHARE_ORDER))
    for share in shares:
        owners.setdefault(share.horse_id, []).append(share.owner)
    rest = [pk for pk in horse_ids if pk not in owners]
    if rest:
        for stay in Placement.objects.filter(horse_id__in=rest, end_date__isnull=True, owner__isnull=False) \
                .select_related('owner'):
            owners.setdefault(stay.horse_id, [stay.owner])
    return owners


@updates_on(LEVEL_VIEW)
def inbox(request):
    """Ready to send: the drafts, the ones that need a personal word first."""
    drafts = list(
        OwnerUpdate.objects.drafts().select_related('horse', 'race_entry')
        .prefetch_related('photos').order_by('horse__name', 'created_at')
    )
    owners = _owners_by_horse({u.horse_id for u in drafts})
    cards = []
    for update in drafts:
        horse_owners = owners.get(update.horse_id, [])
        no_email = [o for o in horse_owners if not sending.email_address(o)]
        cards.append({
            'update': update,
            'owners': horse_owners,
            'no_email': no_email,
            'share_text': sending.share_text(update) if no_email else '',
        })
    held = [c for c in cards if not c['update'].can_send]
    ready = [c for c in cards if c['update'].can_send]
    return render(request, 'owner_updates/inbox.html', {
        'held': held,
        'ready': ready,
        'queued': OwnerUpdate.objects.filter(status=OwnerUpdate.Status.QUEUED).select_related('horse'),
        'recent': OwnerUpdate.objects.sent().select_related('horse').order_by('-sent_at')[:15],
        'stale': stale_horses()[:20],
        'can_send': has_feature_access(request.user, 'owners', LEVEL_FULL),
        'quiet_hours': sending.quiet_hours_label(),
        'in_quiet_hours': sending.in_quiet_hours(),
        'stale_days': settings.OWNER_UPDATES_STALE_DAYS,
        'nav': 'owner_updates',
    })


@require_POST
@updates_on()
def draft_now(request):
    made = draft_weekly(user=request.user)
    if made:
        messages.success(request, f'{made} weekly update{"s" if made != 1 else ""} drafted. Add your word, then send.')
    else:
        messages.info(request, 'Every horse on the yard already has its update for this week.')
    return redirect('owner_updates:inbox')


@updates_on()
def edit(request, pk):
    """The pop-up where the yard adds its word, plans and photos."""
    update = get_object_or_404(OwnerUpdate.objects.select_related('horse'), pk=pk)
    if update.status not in (OwnerUpdate.Status.DRAFT, OwnerUpdate.Status.QUEUED):
        messages.info(request, 'This update was sent already.')
        return popup_saved_response() if is_popup_request(request) else redirect('owner_updates:inbox')
    in_popup = is_popup_request(request)
    if request.method == 'POST':
        form = OwnerUpdateForm(request.POST, request.FILES, instance=update, user=request.user)
        if form.is_valid():
            update = form.save()
            if request.POST.get('then') == 'send' and update.can_send:
                result = sending.send([update], request.user)
                messages.success(request, result.message())
            else:
                messages.success(request, f'Update for {update.horse.name} saved.')
            if in_popup:
                return popup_saved_response()
            return redirect('owner_updates:inbox')
    else:
        form = OwnerUpdateForm(instance=update, user=request.user)
    template = 'owner_updates/partials/edit_form.html' if in_popup else 'owner_updates/edit.html'
    return render(request, template, {'form': form, 'update': update, 'in_popup': in_popup,
                                      'nav': 'owner_updates'})


@require_POST
@updates_on()
def send_one(request, pk):
    update = get_object_or_404(OwnerUpdate, pk=pk)
    if update.needs_word:
        messages.error(request, f'Add a word from the yard first: {"; ".join(update.held_for)}.')
    else:
        messages.success(request, sending.send([update], request.user).message())
    return redirect('owner_updates:inbox')


@require_POST
@updates_on()
def send_all(request):
    """Send every draft that can go. The ones that need a word stay."""
    ready = [u for u in OwnerUpdate.objects.drafts().select_related('horse') if u.can_send]
    result = sending.send(ready, request.user)
    messages.success(request, result.message())
    held = OwnerUpdate.objects.drafts().count()
    if held:
        messages.info(request, f'{held} update{"s" if held != 1 else ""} still need{"s" if held == 1 else ""} your word.')
    return redirect('owner_updates:inbox')


@require_POST
@updates_on()
def skip(request, pk):
    update = get_object_or_404(OwnerUpdate, pk=pk, status__in=[OwnerUpdate.Status.DRAFT, OwnerUpdate.Status.QUEUED])
    update.status = OwnerUpdate.Status.SKIPPED
    update.save(update_fields=['status', 'updated_at'])
    messages.success(request, f'Update for {update.horse.name} skipped.')
    return redirect('owner_updates:inbox')


@require_POST
@updates_on()
def shared(request, pk):
    """The yard sent it from the phone's share sheet."""
    update = get_object_or_404(OwnerUpdate, pk=pk, status=OwnerUpdate.Status.DRAFT)
    sending.mark_shared(update, request.user)
    messages.success(request, f'Update for {update.horse.name} marked as shared.')
    return redirect('owner_updates:inbox')


@updates_on()
def quick(request):
    """A quick update from a phone: one message, photos and a voice note,
    for one horse or many."""
    horses = horses_on_the_yard()
    initial = {}
    if request.GET.get('horse', '').isdigit():
        initial['horses'] = [int(request.GET['horse'])]
    if request.method == 'POST':
        form = QuickUpdateForm(request.POST, request.FILES, horses=horses)
        if form.is_valid():
            updates = form.make(request.user)
            if request.POST.get('then') == 'draft':
                n = len(updates)
                messages.success(request, f'{n} update{"s" if n != 1 else ""} saved to Ready to send.')
            else:
                messages.success(request, sending.send(updates, request.user).message())
            return redirect('owner_updates:inbox')
    else:
        form = QuickUpdateForm(horses=horses, initial=initial)
    return render(request, 'owner_updates/quick.html', {'form': form, 'nav': 'owner_updates'})


# ── Races ────────────────────────────────────────────────────────────────────

@updates_on(LEVEL_VIEW)
def races(request):
    today = timezone.localdate()
    entries = RaceEntry.objects.select_related('horse')
    return render(request, 'owner_updates/races.html', {
        'race_groups': [
            ('Coming up', entries.filter(race_date__gte=today).order_by('race_date', 'horse__name'), 'coming'),
            ('Past races', entries.filter(race_date__lt=today).order_by('-race_date', 'horse__name')[:30], 'past'),
        ],
        'can_edit': has_feature_access(request.user, 'owners', LEVEL_FULL),
        'nav': 'owner_updates',
    })


@updates_on()
def race_form(request, pk=None):
    """Add or change a race entry. A new entry, or a new status, starts a
    draft update on Ready to send."""
    entry = get_object_or_404(RaceEntry, pk=pk) if pk else None
    before = entry.status if entry else None
    in_popup = is_popup_request(request)
    initial = {}
    if entry is None and request.GET.get('horse', '').isdigit():
        initial['horse'] = int(request.GET['horse'])
    if request.method == 'POST':
        form = RaceEntryForm(request.POST, instance=entry)
        if form.is_valid():
            entry = form.save(commit=False)
            if entry.created_by_id is None:
                entry.created_by = request.user
            entry.save()
            if entry.status != before or (entry.status == RaceEntry.Status.RAN and form.has_changed()):
                draft_for_race(entry, request.user)
                messages.success(request, f'{entry} saved. A draft update is on Ready to send.')
            else:
                messages.success(request, f'{entry} saved.')
            if in_popup:
                return popup_saved_response()
            return redirect('owner_updates:races')
    else:
        form = RaceEntryForm(instance=entry, initial=initial)
    template = 'owner_updates/partials/race_form.html' if in_popup else 'owner_updates/race_page.html'
    return render(request, template, {'form': form, 'entry': entry, 'in_popup': in_popup,
                                      'nav': 'owner_updates'})


# ── Links ────────────────────────────────────────────────────────────────────

@require_POST
@updates_on()
def stop_links(request, owner_pk):
    """Stop every link of one owner (a sale, a lost phone)."""
    owner = get_object_or_404(Owner, pk=owner_pk)
    n = OwnerLink.objects.filter(owner=owner, revoked_at__isnull=True).update(revoked_at=timezone.now())
    messages.success(request, f'{n} link{"s" if n != 1 else ""} of {owner.name} stopped. '
                              'The next update they get comes with a new one.')
    return redirect('owner_detail', pk=owner.pk)


# ── The owner's page (no sign-in) ───────────────────────────────────────────

def _live_link(request, key):
    """The live link of ``key``, at any yard, or None. The rest of the
    request then works in the link's yard (wave 2, step 5)."""
    from organisations.context import all_organisations
    from organisations.middleware import use_yard_of

    if not settings.OWNER_UPDATES_ENABLED:
        raise Http404
    with all_organisations():
        link = OwnerLink.objects.select_related('horse', 'owner').filter(key=key).first()
    if link is None:
        return None
    use_yard_of(request, link)
    from organisations.models import is_open_yard

    if not link.is_live or not is_open_yard(link.organisation_id):
        return None  # a suspended or closed yard: its links stop
    # A sold share ends the link: the page is for the horse's owners now.
    if link.owner not in sending.owners_of(link.horse):
        return None
    return link


def _private(response):
    # The key is in the address: keep it out of other sites' logs and caches.
    response['Referrer-Policy'] = 'no-referrer'
    response['Cache-Control'] = 'private, no-store'
    response['X-Robots-Tag'] = 'noindex, nofollow'
    return response


def owner_page(request, key):
    """A horse's updates for one owner, from the link in the email."""
    link = _live_link(request, key)
    if link is None:
        return _private(render(request, 'owner_updates/owner_page_gone.html', status=404))
    OwnerLink.objects.filter(pk=link.pk).update(last_opened_at=timezone.now())
    updates = (link.horse.owner_updates.sent().select_related('race_entry')
               .prefetch_related('photos').order_by('-sent_at')[:20])
    from core.models import BusinessSettings
    return _private(render(request, 'owner_updates/owner_page.html', {
        'link': link, 'horse': link.horse, 'owner': link.owner, 'updates': updates,
        'business': BusinessSettings.get_settings(),
    }))


def _stream(field, content_type=None):
    response = FileResponse(field.open('rb'), content_type=content_type)
    response['X-Content-Type-Options'] = 'nosniff'
    return _private(response)


def owner_photo(request, key, photo_pk):
    """A photo of a sent update, for the owner's page. Only photos that
    went out with an update of this horse."""
    link = _live_link(request, key)
    if link is None:
        raise Http404
    photo = get_object_or_404(
        HorsePhoto, pk=photo_pk, horse=link.horse,
        owner_updates__status=OwnerUpdate.Status.SENT, owner_updates__horse=link.horse)
    field = photo.thumb if request.GET.get('size') == 'thumb' and photo.thumb else photo.image
    return _stream(field)


VOICE_TYPES = {'m4a': 'audio/mp4', 'mp4': 'audio/mp4', 'aac': 'audio/aac', 'mp3': 'audio/mpeg',
               'ogg': 'audio/ogg', 'oga': 'audio/ogg', 'opus': 'audio/ogg', 'webm': 'audio/webm',
               'wav': 'audio/wav'}


def owner_voice(request, key, update_pk):
    link = _live_link(request, key)
    if link is None:
        raise Http404
    update = get_object_or_404(OwnerUpdate, pk=update_pk, horse=link.horse, status=OwnerUpdate.Status.SENT)
    if not update.voice_note:
        raise Http404
    extension = update.voice_note.name.rsplit('.', 1)[-1].lower()
    return _stream(update.voice_note, VOICE_TYPES.get(extension, 'application/octet-stream'))


def horse_updates_url(horse):
    return reverse('owner_updates:quick') + f'?horse={horse.pk}'
