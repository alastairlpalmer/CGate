"""Owner updates: the Updates view of the Owners page (each owner and their
horses, with one owner's workspace in the right-hand pane; Quick update;
Races), the edit pop-up, each owner's updates in their panel and
page (a note to them, draft now, send theirs), and each owner's page from
a link (docs/OWNER_UPDATES.md)."""

from datetime import timedelta
from functools import wraps
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib import messages
from django.db.models import Max, Q
from django.http import FileResponse, Http404
from django.utils.http import url_has_allowed_host_and_scheme
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import Horse, HorsePhoto, Owner, OwnershipShare, Placement, PRIMARY_SHARE_ORDER
from core.permissions import LEVEL_FULL, LEVEL_VIEW, feature_required, has_feature_access
from core.views._next import safe_next
from core.views._popup import is_popup_request, popup_saved_response

from . import sending, workspace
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


# One rule for who gets a horse's update, shared with the owner-first view.
_owners_by_horse = workspace.owners_by_horse


def heading(update):
    """What the edit pop-up and page call the update."""
    if update.is_note:
        return f'Note to {update.owner.name}'
    if not update.horse_id:
        return 'Yard news'
    return f'Update for {update.horse.name}'


# The order of the list: yard news, notes, then the horses A to Z.
def _list_order(update):
    return ({'news': 0, 'note': 1}.get(update.kind, 2),
            (update.horse.name if update.horse_id else update.owner.name if update.owner_id else '').lower(),
            update.created_at)


def update_cards(drafts):
    """Each draft with who gets it, who has no email, and the text to
    share from a phone for them."""
    owners = _owners_by_horse({u.horse_id for u in drafts if u.horse_id})
    everyone = sending.everyone_on_the_yard() if any(u.is_news for u in drafts) else None
    cards = []
    for update in drafts:
        if update.is_note:
            to = [update.owner]
        elif update.horse_id:
            to = owners.get(update.horse_id, [])
        else:
            to = everyone
        no_email = [o for o in to if not sending.email_address(o)]
        cards.append({
            'update': update,
            'owners': to,
            'everyone': update.is_news,
            'no_email': no_email,
            'share_text': sending.share_text(update) if no_email else '',
        })
    return cards


def updates_waiting():
    """The drafts and the updates waiting for the morning: the number on
    the Updates switch of the Owners page."""
    return OwnerUpdate.objects.filter(
        status__in=[OwnerUpdate.Status.DRAFT, OwnerUpdate.Status.QUEUED]).count()


def updates_view(tab, **context):
    """The context every Updates view shares: the Owners page's switch
    (owners/_owners_switch.html) and the menu's Owners link."""
    return {'nav': 'owners', 'owners_view': 'updates', 'tab': tab,
            'updates_waiting': updates_waiting(), **context}


@updates_on(LEVEL_VIEW)
def inbox(request):
    """Updates, owner first: each owner with their horses beneath and what
    each horse's update needs. Pick an owner to work on their updates in
    the right-hand pane (owner_work). Yard news goes to every owner, so it
    is at the top, on its own."""
    show = request.GET.get('show', '')
    if show not in workspace.FILTER_KEYS:
        show = 'todo'
    rows = workspace.owner_rows()
    counts = workspace.filter_counts(rows)
    news = sorted(OwnerUpdate.objects.drafts().filter(kind=OwnerUpdate.Kind.NEWS), key=lambda u: u.created_at)
    ready_total = sum(1 for u in OwnerUpdate.objects.drafts().select_related('horse') if u.can_send)
    return render(request, 'owner_updates/inbox.html', updates_view(
        'inbox',
        rows=[row for row in rows if row.shows_in(show)],
        show=show,
        filters=[{'key': key, 'label': label, 'count': counts[key], 'on': key == show,
                  'url': reverse('owner_updates:inbox') + ('' if key == 'todo' else f'?show={key}')}
                 for key, label in workspace.FILTERS],
        news_cards=update_cards(news),
        ready_total=ready_total,
        queued=OwnerUpdate.objects.filter(status=OwnerUpdate.Status.QUEUED).count(),
        recent=OwnerUpdate.objects.sent().select_related('horse', 'owner').order_by('-sent_at')[:15],
        can_send=has_feature_access(request.user, 'owners', LEVEL_FULL),
        quiet_hours=sending.quiet_hours_label(),
        in_quiet_hours=sending.in_quiet_hours(),
        stale_days=settings.OWNER_UPDATES_STALE_DAYS,
    ))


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
    update = get_object_or_404(OwnerUpdate.objects.select_related('horse', 'owner'), pk=pk)
    if update.status not in (OwnerUpdate.Status.DRAFT, OwnerUpdate.Status.QUEUED):
        messages.info(request, 'This update was sent already.')
        return popup_saved_response() if is_popup_request(request) else redirect('owner_updates:inbox')
    return _edit(request, update, reverse('owner_updates:edit', args=[update.pk]))


def _edit(request, update, post_url, back=None):
    """The edit pop-up or page of ``update`` (saved or new), posting to
    ``post_url``. After a save the page goes to ``back``, or the list."""
    in_popup = is_popup_request(request)
    if request.method == 'POST':
        form = OwnerUpdateForm(request.POST, request.FILES, instance=update, user=request.user)
        if form.is_valid():
            update = form.save()
            if request.POST.get('then') == 'send' and update.can_send:
                result = sending.send([update], request.user)
                messages.success(request, result.message())
            else:
                messages.success(request, f'{heading(update)} saved.')
            if in_popup:
                return popup_saved_response()
            return redirect(back or 'owner_updates:inbox')
    else:
        form = OwnerUpdateForm(instance=update, user=request.user)
    template = 'owner_updates/partials/edit_form.html' if in_popup else 'owner_updates/edit.html'
    return render(request, template, {
        'form': form, 'update': update, 'in_popup': in_popup, 'post_url': post_url,
        'heading': heading(update), 'cancel_url': back or reverse('owner_updates:inbox'), 'nav': 'owners',
    })


@require_POST
@updates_on()
def send_one(request, pk):
    update = get_object_or_404(OwnerUpdate, pk=pk)
    if update.needs_word:
        messages.error(request, f'Add a word from the yard first: {"; ".join(update.held_for)}.')
    else:
        messages.success(request, sending.send([update], request.user).message())
    return _back(request)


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
    messages.success(request, f'{heading(update)} skipped.')
    return _back(request)


@require_POST
@updates_on()
def shared(request, pk):
    """The yard sent it from the phone's share sheet."""
    update = get_object_or_404(OwnerUpdate, pk=pk, status=OwnerUpdate.Status.DRAFT)
    sending.mark_shared(update, request.user)
    messages.success(request, f'{heading(update)} marked as shared.')
    return _back(request)


@updates_on()
def quick(request):
    """A quick update from a phone: one message, photos and a voice note,
    for one horse or many."""
    horses = horses_on_the_yard()
    initial = {}
    if request.GET.get('horse', '').isdigit():
        initial['horses'] = [int(request.GET['horse'])]
    if request.GET.get('about') == QuickUpdateForm.EVERYONE:
        initial['about'] = QuickUpdateForm.EVERYONE
    if request.method == 'POST':
        form = QuickUpdateForm(request.POST, request.FILES, horses=horses)
        if form.is_valid():
            updates = form.make(request.user)
            if request.POST.get('then') == 'draft':
                n = len(updates)
                if updates[0].is_news:
                    messages.success(request, 'Yard news saved as a draft. It is at the top of Updates.')
                else:
                    messages.success(request, f'{n} update{"s" if n != 1 else ""} saved as a draft. '
                                              'Each owner has theirs under their name in Updates.')
            else:
                messages.success(request, sending.send(updates, request.user).message())
            return redirect('owner_updates:inbox')
    else:
        form = QuickUpdateForm(horses=horses, initial=initial)
    return render(request, 'owner_updates/quick.html', updates_view('quick', form=form))


# ── Races ────────────────────────────────────────────────────────────────────

@updates_on(LEVEL_VIEW)
def races(request):
    today = timezone.localdate()
    entries = RaceEntry.objects.select_related('horse')
    return render(request, 'owner_updates/races.html', updates_view(
        'races',
        race_groups=[
            ('Coming up', entries.filter(race_date__gte=today).order_by('race_date', 'horse__name'), 'coming'),
            ('Past races', entries.filter(race_date__lt=today).order_by('-race_date', 'horse__name')[:30], 'past'),
        ],
        can_edit=has_feature_access(request.user, 'owners', LEVEL_FULL),
    ))


@updates_on()
def race_form(request, pk=None):
    """Add or change a race entry. A new entry, or a new status, starts a
    draft update on Updates."""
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
                messages.success(request, f'{entry} saved. A draft update is on Updates, under its owners.')
            else:
                messages.success(request, f'{entry} saved.')
            if in_popup:
                return popup_saved_response()
            return redirect('owner_updates:races')
    else:
        form = RaceEntryForm(instance=entry, initial=initial)
    template = 'owner_updates/partials/race_form.html' if in_popup else 'owner_updates/race_page.html'
    return render(request, template, updates_view('races', form=form, entry=entry, in_popup=in_popup))


# ── One owner's updates: their panel and page ───────────────────────────────

def _back(request, fallback=None):
    """Back to the page the button was on: ``next``, else the page that
    sent the form (the Owners list, with its panel, or the owner's page),
    else ``fallback`` or the list of updates."""
    target = safe_next(request)
    if not target:
        referer = request.META.get('HTTP_REFERER', '')
        if referer and url_has_allowed_host_and_scheme(
                referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
            parts = urlsplit(referer)
            target = parts.path + (f'?{parts.query}' if parts.query else '')
    return redirect(target or fallback or 'owner_updates:inbox')


def owner_horses_on_the_yard(owner):
    """The owner's horses on the yard: the ones their updates are about."""
    return horses_on_the_yard().filter(
        Q(pk__in=OwnershipShare.objects.filter(owner=owner).values('horse'))
        | Q(pk__in=Placement.objects.filter(owner=owner, end_date__isnull=True).values('horse'))
    )


def _theirs(updates, owner):
    """The updates of ``updates`` that go to ``owner``. A horse's update
    goes to every owner of the horse (sending.owners_of)."""
    owners = _owners_by_horse({u.horse_id for u in updates if u.horse_id})
    return [u for u in updates
            if (u.is_note and u.owner_id == owner.pk)
            or (u.horse_id and owner in owners.get(u.horse_id, []))]


def owner_updates_context(owner):
    """What an owner's panel and page show of their updates: the drafts
    that go to them (a note to them, their horses' updates), the yard news
    that goes to everyone, and the last updates they got."""
    if not settings.OWNER_UPDATES_ENABLED:
        return {}
    horse_ids = set(owner_horses_on_the_yard(owner).values_list('pk', flat=True))
    waiting = list(
        OwnerUpdate.objects.filter(status__in=[OwnerUpdate.Status.DRAFT, OwnerUpdate.Status.QUEUED])
        .filter(Q(owner=owner) | Q(horse_id__in=horse_ids))
        .select_related('horse', 'owner')
    )
    waiting = sorted(_theirs(waiting, owner), key=_list_order)
    news = list(OwnerUpdate.objects.drafts().filter(kind=OwnerUpdate.Kind.NEWS)) if horse_ids else []
    recent = sent_to_owner(owner, limit=5)
    return {
        'owner_updates': {
            'waiting': waiting,
            'ready': [u for u in waiting if u.can_send],
            'news': news,
            'recent': recent,
            'has_horses': bool(horse_ids),
            'note': next((u for u in waiting if u.is_note and u.status == OwnerUpdate.Status.DRAFT), None),
        },
    }


def sent_to_owner(owner, limit=50):
    """The updates sent to ``owner``, newest first: from ``sent_to``, in
    Python, as privacy._sent_to does (a JSON "contains" does not work on
    SQLite)."""
    from .privacy import _sent_to
    found = {u.pk: u for u, _entry in _sent_to(owner)}
    return sorted(found.values(), key=lambda u: u.sent_at, reverse=True)[:limit]


@updates_on()
def owner_note(request, owner_pk):
    """A note to one owner, from their panel or page. It goes with their
    next email, or now with Save and send. One note waits at a time: the
    button opens it again to add to it."""
    owner = get_object_or_404(Owner, pk=owner_pk)
    note = (OwnerUpdate.objects.drafts().filter(kind=OwnerUpdate.Kind.NOTE, owner=owner).first()
            or OwnerUpdate(kind=OwnerUpdate.Kind.NOTE, owner=owner))
    return _edit(request, note, reverse('owner_updates:owner_note', args=[owner.pk]),
                 back=reverse('owner_detail', args=[owner.pk]))


@require_POST
@updates_on()
def owner_draft(request, owner_pk):
    """Draft this week's update for each of the owner's horses now."""
    owner = get_object_or_404(Owner, pk=owner_pk)
    made = draft_weekly(user=request.user, horses=owner_horses_on_the_yard(owner))
    if made:
        messages.success(request, f'{made} weekly update{"s" if made != 1 else ""} drafted for '
                                  f'{owner.name}\'s horses. Add your word, then send.')
    else:
        messages.info(request, f'Each of {owner.name}\'s horses on the yard has its update for this week.')
    return _back(request, reverse('owner_detail', args=[owner.pk]))


@require_POST
@updates_on()
def owner_send(request, owner_pk):
    """Send the drafts that go to this owner and are ready: a note to them
    and their horses' updates. A horse's update goes to its co-owners too.
    Yard news goes from the Updates list, to everyone at once.

    From the workspace in the Updates pane, the pane shows the owner again,
    and the list moves on to the next owner (js/owner_updates_page.js)."""
    owner = get_object_or_404(Owner, pk=owner_pk)
    ready = workspace.owner_row(owner).ready
    if ready:
        messages.success(request, f'{owner.name}: ' + sending.send(ready, request.user).message())
    else:
        messages.info(request, f'Nothing for {owner.name} is ready to send.')
    if _in_pane(request):
        response = render(request, 'owner_updates/partials/workspace.html',
                          _workspace(request, owner, oob_toasts=True))
        return _changed(response, sent=owner.pk if ready else None)
    return _back(request, reverse('owner_detail', args=[owner.pk]))


# ── The workspace: one owner, in the right-hand pane of Updates ─────────────

PANE = 'update-preview-body'


def _in_pane(request):
    htmx = getattr(request, 'htmx', None)
    return bool(htmx) and htmx.target == PANE


def _changed(response, sent=None):
    """Tell the page the list of owners is out of date. ``sent``: the
    owner whose email went, so the page moves on to the next owner."""
    import json
    events = {'updates:changed': True}
    if sent is not None:
        events['updates:sent'] = {'owner': sent}
    response['HX-Trigger'] = json.dumps(events)
    return response


def _with_share_text(updates, address):
    """An owner with no email that works gets the update from the yard's
    phone: the text to share, on each update."""
    for update in updates:
        update.share = sending.share_text(update) if not address and update.can_send else ''
    return updates


def _workspace(request, owner, **extra):
    """What the workspace shows (owner_updates/partials/_workspace_body.html)."""
    context = _block_context(request, owner)
    return {
        **context,
        # The whole workspace: its parts carry no oob of their own.
        'block_oob': False,
        'recent': sent_to_owner(owner, limit=5),
        'news_waiting': (OwnerUpdate.objects.drafts().filter(kind=OwnerUpdate.Kind.NEWS).count()
                         if context['row'].horses else 0),
        'in_quiet_hours': sending.in_quiet_hours(),
        'nav': 'owners',
        **extra,
    }


@updates_on(LEVEL_VIEW)
def owner_work(request, owner_pk):
    """One owner's workspace: a note to them, each of their horses with its
    update (add your word, plans and photos, in place), and their email to
    send or preview. The right-hand pane of Updates; its own page without
    the pane (no JavaScript, or a link from elsewhere)."""
    owner = get_object_or_404(Owner, pk=owner_pk)
    context = _workspace(request, owner)
    if _in_pane(request):
        return render(request, 'owner_updates/partials/workspace.html', context)
    return render(request, 'owner_updates/workspace_page.html', updates_view('inbox', **context))


def _for_owner(request, horse):
    """The owner whose workspace sent the request (``for``), else the
    horse's first owner."""
    pk = request.POST.get('for') or request.GET.get('for') or ''
    owners = _owners_by_horse([horse.pk]).get(horse.pk, []) if horse else []
    if pk.isdigit():
        found = next((o for o in owners if o.pk == int(pk)), None)
        if found is not None:
            return found
    return owners[0] if owners else None


def _block_context(request, owner, **extra):
    """What a part of the workspace needs when it is sent on its own: the
    owner's row, for the Send form that goes with it (oob)."""
    row = workspace.owner_row(owner)
    address = sending.email_address(owner)
    for line in row.horses:
        _with_share_text(line.updates, address)
    if row.note is not None:
        _with_share_text([row.note], address)
    return {
        'owner': owner, 'row': row, 'address': address,
        'can_send': has_feature_access(request.user, 'owners', LEVEL_FULL),
        'stale_days': settings.OWNER_UPDATES_STALE_DAYS,
        # A change: the toasts and the number on Send go with the answer.
        'block_oob': request.method == 'POST',
        **extra,
    }


def _horse_block(request, owner, horse, editing=None, form=None, saved=None):
    context = _block_context(request, owner, editing=editing, saved=saved)
    line = next((line for line in context['row'].horses if line.horse.pk == horse.pk), None)
    if line is None:    # no longer theirs, or not on the yard: no update to show
        line = workspace.HorseLine(horse=horse, updates=[], state=workspace.SENT, last_sent=None, co_owners=[])
    if editing is not None and form is None:
        form = OwnerUpdateForm(instance=editing, user=request.user)
    return render(request, 'owner_updates/partials/_horse_block.html', {**context, 'line': line, 'form': form})


def _note_block(request, owner, editing=False, form=None, saved=False):
    context = _block_context(request, owner, editing=editing, saved=saved)
    note = context['row'].note
    if editing and form is None:
        form = OwnerUpdateForm(instance=note or OwnerUpdate(kind=OwnerUpdate.Kind.NOTE, owner=owner),
                               user=request.user)
    return render(request, 'owner_updates/partials/_note_block.html', {**context, 'note': note, 'form': form})


def _not_htmx(request, owner):
    """A part of the workspace asked for with no htmx (no JavaScript): the
    owner's workspace page instead."""
    if getattr(request, 'htmx', None):
        return None
    return redirect('owner_updates:owner_work', owner_pk=owner.pk)


@updates_on()
def update_card(request, pk):
    """One horse's update in the workspace, in place: GET with ``edit=1``
    for the form, POST to save it (or ``do=skip``, ``do=shared``). Answers
    with the horse's part of the workspace, as it is now."""
    update = get_object_or_404(OwnerUpdate.objects.select_related('horse', 'owner'), pk=pk)
    if update.is_note:
        return owner_note_card(request, update.owner_id)
    if not update.horse_id:
        raise Http404   # yard news is not in one owner's workspace
    owner = _for_owner(request, update.horse)
    if owner is None:
        raise Http404
    open_ = update.status in (OwnerUpdate.Status.DRAFT, OwnerUpdate.Status.QUEUED)
    if request.method != 'POST':
        if (away := _not_htmx(request, owner)) is not None:
            return away
        editing = update if request.GET.get('edit') == '1' and open_ else None
        return _horse_block(request, owner, update.horse, editing=editing)
    if not open_:
        messages.info(request, 'This update was sent already.')
        return _changed(_horse_block(request, owner, update.horse))
    do = request.POST.get('do', 'save')
    if do == 'skip':
        update.status = OwnerUpdate.Status.SKIPPED
        update.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'{heading(update)} skipped.')
        return _changed(_horse_block(request, owner, update.horse))
    if do == 'shared' and update.status == OwnerUpdate.Status.DRAFT:
        sending.mark_shared(update, request.user)
        messages.success(request, f'{heading(update)} marked as shared.')
        return _changed(_horse_block(request, owner, update.horse))
    form = OwnerUpdateForm(request.POST, request.FILES, instance=update, user=request.user)
    if not form.is_valid():
        return _horse_block(request, owner, update.horse, editing=update, form=form)
    form.save()
    return _changed(_horse_block(request, owner, update.horse, saved=update.pk))


@updates_on()
def owner_note_card(request, owner_pk):
    """The note to one owner in their workspace, in place: GET with
    ``edit=1`` for the form, POST to save it. One note waits at a time."""
    owner = get_object_or_404(Owner, pk=owner_pk)
    if request.method != 'POST':
        if (away := _not_htmx(request, owner)) is not None:
            return away
        return _note_block(request, owner, editing=request.GET.get('edit') == '1')
    note = (OwnerUpdate.objects.drafts().filter(kind=OwnerUpdate.Kind.NOTE, owner=owner).first()
            or OwnerUpdate(kind=OwnerUpdate.Kind.NOTE, owner=owner))
    if request.POST.get('do') == 'skip' and note.pk:
        note.status = OwnerUpdate.Status.SKIPPED
        note.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'The note to {owner.name} is taken out.')
        return _changed(_note_block(request, owner))
    form = OwnerUpdateForm(request.POST, request.FILES, instance=note, user=request.user)
    if not form.is_valid():
        return _note_block(request, owner, editing=True, form=form)
    form.save()
    return _changed(_note_block(request, owner, saved=True))


@require_POST
@updates_on()
def owner_start(request, owner_pk, horse_pk):
    """Start an update for one of the owner's horses that has none: this
    week's update, written from the records, or an empty one when this
    week's went already. The form opens at once."""
    owner = get_object_or_404(Owner, pk=owner_pk)
    horse = get_object_or_404(Horse, pk=horse_pk)
    if owner not in _owners_by_horse([horse.pk]).get(horse.pk, []):
        raise Http404
    waiting = horse.owner_updates.drafts().order_by('created_at').first()
    if waiting is None:
        draft_weekly(user=request.user, horses=Horse.objects.filter(pk=horse.pk))
        waiting = horse.owner_updates.drafts().order_by('created_at').first()
    if waiting is None:
        waiting = OwnerUpdate.objects.create(horse=horse, kind=OwnerUpdate.Kind.QUICK, created_by=request.user)
    if not getattr(request, 'htmx', None):
        return redirect('owner_updates:edit', pk=waiting.pk)
    return _changed(_horse_block(request, owner, horse, editing=waiting))


@require_POST
@updates_on()
def update_photo(request, pk):
    """One photo for a horse's update, sent the moment it is picked
    (js/owner_updates_page.js). It goes on the horse's photos, and is
    ticked on the update. Answers with its tile for the form."""
    from django.http import HttpResponse
    from .forms import MAX_PHOTOS, MultiplePhotoField, save_photos

    update = get_object_or_404(
        OwnerUpdate.objects.select_related('horse'), pk=pk,
        status__in=[OwnerUpdate.Status.DRAFT, OwnerUpdate.Status.QUEUED], horse__isnull=False)
    upload = request.FILES.get('photo')
    if upload is None:
        return HttpResponse('Choose a photo.', status=400, content_type='text/plain')
    if update.photos.count() >= MAX_PHOTOS:
        return HttpResponse(f'An update can have {MAX_PHOTOS} photos at most. Untick one, save, then add.',
                            status=400, content_type='text/plain')
    from django import forms as django_forms
    try:
        MultiplePhotoField().clean([upload])
    except django_forms.ValidationError as error:
        return HttpResponse(' '.join(error.messages), status=400, content_type='text/plain')
    photo = save_photos(update.horse, [upload], request.user)[0]
    update.photos.add(photo)
    return render(request, 'owner_updates/partials/_photo_tile.html', {'photo': photo, 'checked': True})


@updates_on(LEVEL_VIEW)
def owner_email(request, owner_pk):
    """The email the owner gets when Send is pressed now, as they will
    see it: for the Email tab of the workspace, in a frame. It makes no
    links (sending.email_items with preview), and the photos come from
    this site, not attached."""
    from core.models import BusinessSettings

    owner = get_object_or_404(Owner, pk=owner_pk)
    ready = workspace.owner_row(owner).ready
    business = BusinessSettings.get_settings()
    items = sending.email_items(owner, ready, preview=True) if ready else []
    response = render(request, 'notifications/email/owner_update.html', {
        'owner': owner, 'items': items, 'business': business, 'preview': True,
        'horse_names': sending._names(sorted({h.name for item in items for h in item['horses']})),
        'subject': sending._subject(items, business) if items else '',
    })
    # The pane shows it in a frame on this site; nothing else may frame it.
    response['X-Frame-Options'] = 'SAMEORIGIN'
    framed = {'frame-ancestors': ["'self'"]}
    response._csp_replace = framed
    response._csp_replace_ro = framed
    response['Cache-Control'] = 'private, no-store'
    return response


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
    updates = list(link.horse.owner_updates.sent().select_related('race_entry')
                   .prefetch_related('photos').order_by('-sent_at')[:20])
    # The notes to this owner and the yard news they got, on each of their
    # horses' pages.
    updates += [u for u in sent_to_owner(link.owner) if not u.horse_id][:20]
    updates = sorted(updates, key=lambda u: u.sent_at, reverse=True)[:20]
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
    update = get_object_or_404(OwnerUpdate, pk=update_pk, status=OwnerUpdate.Status.SENT)
    if update.horse_id != link.horse_id:
        # A note or yard news: only one that reached this owner.
        if update.horse_id or not any(e.get('owner') == link.owner_id for e in update.sent_to):
            raise Http404
    if not update.voice_note:
        raise Http404
    extension = update.voice_note.name.rsplit('.', 1)[-1].lower()
    return _stream(update.voice_note, VOICE_TYPES.get(extension, 'application/octet-stream'))


def horse_updates_url(horse):
    return reverse('owner_updates:quick') + f'?horse={horse.pk}'
