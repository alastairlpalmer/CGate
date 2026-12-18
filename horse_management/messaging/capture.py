"""A photo or a note from a message, saved to a horse.

This module knows nothing about Telegram. An adapter (messaging/telegram.py)
turns what its messaging app sends into three calls:

- ``new_photo``: a photo arrived;
- ``new_text``: a text arrived (a note, or a feed out: messaging/feed.py);
- ``press``: the person selected a button of an earlier reply.

Each call returns a ``Reply`` (or None: say nothing) that the adapter shows.
A second messaging app needs only a new adapter.

Rules (docs/MESSAGING_CAPTURE_PLAN.md):

- A message counts only from a linked account (``ChatLink``).
- The user's role decides: Full on Horses to add a photo or a note. The
  role is read again when the record is saved.
- The person always selects the horse from buttons. Nothing is guessed.
- Each saved record has an Undo button for 24 hours.
"""

import re
from dataclasses import dataclass, field
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.utils import timezone

from core import audit
from core.models import AuditEvent, Horse, HorseNote, HorsePhoto
from core.permissions import LEVEL_FULL, has_feature_access
from core.photos import check_upload
from core.ratelimit import allow
from organisations.context import all_organisations, organisation_context

from .models import Capture, ChatLink, LinkCode, hash_code

# A capture with no horse yet takes the next text as a search for this long.
OPEN_MINUTES = 30
# After a saved photo, the next photo offers the same horse for this long.
SAME_AGAIN_MINUTES = 10
UNDO_HOURS = 24
NOTE_MAX = 2000
# Buttons in one reply.
HORSE_BUTTONS = 8
RECENT_HORSES = 5

# The photo types a person can select. A vet visit photo is made by the
# vet visit form only (core.models.HorsePhoto.Category).
PHOTO_CATEGORIES = [
    HorsePhoto.Category.CONDITION,
    HorsePhoto.Category.INJURY,
    HorsePhoto.Category.MARKINGS,
    HorsePhoto.Category.ARRIVAL,
    HorsePhoto.Category.FOALING,
    HorsePhoto.Category.OTHER,
]

NOT_LINKED = (
    'This chat is not linked to a EquiTab user. In EquiTab, open your profile. '
    'On the Security tab, select "Set up Telegram".'
)
BAD_CODE = (
    'This link is not valid or is too old. In EquiTab, open your profile. '
    'On the Security tab, select "Set up Telegram" and get a new link.'
)
HELP = (
    'Send a photo of a horse, or type a note about a horse. '
    'Then select the horse. EquiTab saves it with your name.\n\n'
    'To record feed, start the message with "fed": fed 1 large bale top field\n\n'
    'Short commands:\n'
    'where <horse>\ndue\nfield <field>\nweight <horse> <kg>\nmove <horse> to <field>\nfed today'
)
GONE = 'This is no longer available.'
PAUSED = 'Your yard is paused in EquiTab. Nothing is saved. Ask your yard manager.'


@dataclass
class Reply:
    text: str
    # Rows of (label, data). ``data`` comes back in ``press``.
    buttons: list = field(default_factory=list)
    # Put the reply in place of the message whose button was pressed.
    replace: bool = False
    # Show the text as a short notice only. The earlier message stays.
    notice: bool = False


class FetchError(Exception):
    """The adapter could not get the file. The text is for the person."""


def can_add_photo(user):
    return user.is_active and has_feature_access(user, 'horses', LEVEL_FULL)


def can_add_note(user):
    # A note is a Diary note of the horse (core.HorseNote): the same
    # access as the Diary card of the horse page.
    return can_add_photo(user)


# ── Linking ──────────────────────────────────────────────────────────────

def find_link(platform, external_id):
    """The link of a messaging account, at any yard, or None.

    The base manager: the yard is not known until the link is found. The
    caller then works inside ``organisation_context(link.organisation_id)``.
    """
    with all_organisations():
        link = (
            ChatLink._base_manager.select_related('user')
            .filter(platform=platform, external_id=str(external_id)).first()
        )
    if link is not None and not link.user.is_active:
        return None
    return link


def link_account(platform, external_id, display_name, code):
    """Use a code from the account page to link a messaging account."""
    external_id = str(external_id)
    # A code is 144 random bits, so it cannot be guessed. The limit stops
    # one account from being used to try.
    if not allow('messaging-link', f'{platform}:{external_id}', limit=5, window_seconds=600):
        return Reply('Too many tries. Wait 10 minutes, then get a new link in EquiTab.')
    with transaction.atomic():
        with all_organisations():  # the code's yard is not known yet
            row = (
                LinkCode._base_manager.select_for_update(of=('self',)).select_related('user')
                .filter(
                    code_hash=hash_code(code), platform=platform,
                    used_at__isnull=True, expires_at__gt=timezone.now(),
                ).first()
            )
        if row is None or not row.user.is_active:
            return Reply(BAD_CODE)
        user = row.user
        with organisation_context(row.organisation_id):
            # One messaging account for each user, and one user for each
            # messaging account: the person has shown control of both.
            ChatLink._base_manager.filter(platform=platform, external_id=external_id).delete()
            ChatLink._base_manager.filter(platform=platform, user=user).delete()
            ChatLink.objects.create(
                user=user, platform=platform, external_id=external_id,
                display_name=display_name[:120], organisation_id=row.organisation_id,
            )
        row.used_at = timezone.now()
        row.save(update_fields=['used_at'])
    audit.record(
        AuditEvent.Action.USER_UPDATED, actor=user, target=user,
        detail=f'Linked a {row.get_platform_display()} account',
    )
    name = user.get_full_name() or user.username
    return Reply(f'Linked. You are {name} in EquiTab.\n\n{HELP}')


def unlink(link, by_user=None):
    user = link.user
    label = link.get_platform_display()
    link.delete()
    audit.record(
        AuditEvent.Action.USER_UPDATED, actor=by_user or user, target=user,
        detail=f'Removed the link to a {label} account',
    )
    return Reply('This chat is no longer linked to EquiTab. Photos and notes that are saved stay in EquiTab.')


# ── A new message ────────────────────────────────────────────────────────

def _new_capture(link, kind, message_ref, **values):
    """The capture for a new message, or None if the message came before."""
    try:
        with transaction.atomic():
            capture = Capture.objects.create(
                link=link, kind=kind, message_ref=str(message_ref)[:64],
                organisation_id=link.organisation_id, **values,
            )
    except IntegrityError:
        return None
    ChatLink.objects.filter(pk=link.pk).update(last_used_at=timezone.now())
    return capture


def new_photo(link, file_ref, caption, message_ref):
    if not can_add_photo(link.user):
        return Reply('Your role in EquiTab cannot add photos. Speak to an administrator of your yard.')
    capture = _new_capture(
        link, Capture.Kind.PHOTO, message_ref, file_ref=file_ref[:255], text=(caption or '').strip()[:200],
    )
    if capture is None:
        return None
    return _ask_horse(capture)


DOCUMENT_TYPES = ('pdf', 'doc', 'docx')


def new_document(link, file_ref, file_name, caption, message_ref):
    """A file that is not a photo: a document of a horse."""
    if not can_add_photo(link.user):
        return Reply('Your role in EquiTab cannot add documents. Speak to an administrator of your yard.')
    name = (file_name or '').replace('\\', '/').rsplit('/', 1)[-1][:120]
    if name.rsplit('.', 1)[-1].lower() not in DOCUMENT_TYPES or '.' not in name:
        return Reply('EquiTab takes a PDF or a Word file as a document. Send a photo as a photo.')
    capture = _new_capture(
        link, Capture.Kind.DOCUMENT, message_ref, file_ref=file_ref[:255],
        text=(caption or '').strip()[:200], data={'name': name},
    )
    if capture is None:
        return None
    return _ask_horse(capture)


def _waiting_for_horse(link):
    """The newest capture that still needs a horse, or None."""
    since = timezone.now() - timedelta(minutes=OPEN_MINUTES)
    return (
        Capture.objects.filter(link=link, state=Capture.State.NEEDS_HORSE, created_at__gte=since)
        .order_by('-created_at', '-pk').first()
    )


def new_text(link, text, message_ref):
    text = (text or '').strip()
    if not text:
        return Reply(HELP)
    if Capture.objects.filter(link=link, message_ref=str(message_ref)[:64]).exists():
        # The message came before (the messaging app sent it again).
        return None
    # "fed 1 large bale top field" is a feed out, not a note.
    # (messaging/commands.py: where, due, field, weight, move, and the feed).
    from . import commands
    reply = commands.new(link, text, message_ref)
    if reply is not None:
        return reply
    waiting = _waiting_for_horse(link)
    if waiting is not None:
        # The text is the name of the horse for the photo or note before it.
        return _ask_horse(waiting, query=text)
    if not can_add_note(link.user):
        return Reply('Your role in EquiTab cannot add notes or photos. Speak to an administrator of your yard.')
    if len(text) > NOTE_MAX:
        return Reply(f'This note is too long ({len(text)} characters). The limit is {NOTE_MAX}.')
    capture = _new_capture(link, Capture.Kind.NOTE, message_ref, text=text)
    if capture is None:
        return None
    return _ask_horse(capture)


def cancel_open(link):
    """Cancel each capture that is not completed. Returns how many."""
    return Capture.objects.filter(
        link=link,
        state__in=[Capture.State.NEEDS_HORSE, Capture.State.NEEDS_CATEGORY, Capture.State.NEEDS_DETAILS],
    ).update(state=Capture.State.CANCELLED)


# ── Which horse ──────────────────────────────────────────────────────────

def _horses():
    return Horse.objects.filter(is_active=True)


def _named_in(text):
    """The horses whose full name is in ``text``, as whole words."""
    if not text:
        return []
    found = []
    lowered = text.lower()
    for horse in _horses().only('name').order_by('name'):
        name = horse.name.strip().lower()
        if len(name) >= 3 and re.search(rf'(?<!\w){re.escape(name)}(?!\w)', lowered):
            found.append(horse)
    return found


def _recent(link):
    """The horses of this person's last saved captures, newest first."""
    ids = []
    rows = (
        Capture.objects.filter(link=link, state=Capture.State.SAVED, horse__isnull=False)
        .order_by('-saved_at').values_list('horse_id', flat=True)[:40]
    )
    for horse_id in rows:
        if horse_id not in ids:
            ids.append(horse_id)
    by_id = _horses().only('name').in_bulk(ids[:RECENT_HORSES])
    return [by_id[i] for i in ids[:RECENT_HORSES] if i in by_id]


def _same_again(capture):
    """The last photo this person saved, if it is recent: (horse, category)."""
    if capture.kind != Capture.Kind.PHOTO:
        return None
    since = timezone.now() - timedelta(minutes=SAME_AGAIN_MINUTES)
    last = (
        Capture.objects.filter(
            link=capture.link, kind=Capture.Kind.PHOTO, state=Capture.State.SAVED,
            saved_at__gte=since, horse__is_active=True,
        ).exclude(category='').select_related('horse').order_by('-saved_at').first()
    )
    return last


def _category_label(value):
    return dict(HorsePhoto.Category.choices).get(value, value)


def _ask_horse(capture, query=None):
    thing = {Capture.Kind.PHOTO: 'photo', Capture.Kind.DOCUMENT: 'document'}.get(capture.kind, 'note')
    rows = []
    if query is not None:
        horses = list(_horses().filter(name__icontains=query).only('name').order_by('name')[:HORSE_BUTTONS + 1])
        if not horses:
            return Reply(
                f'No horse has "{query[:60]}" in its name. Type part of the name again.',
                [[('Cancel', f'c:{capture.pk}:x')]],
            )
        text = f'Which horse is this {thing} for?'
        if len(horses) > HORSE_BUTTONS:
            horses = horses[:HORSE_BUTTONS]
            text += ' There are more horses with this name. Type more of the name to see fewer.'
    else:
        horses = _named_in(capture.text)
        for horse in _recent(capture.link):
            if horse not in horses:
                horses.append(horse)
        horses = horses[:HORSE_BUTTONS]
        same = _same_again(capture)
        if same is not None:
            rows.append([(
                f'Same again: {same.horse.name} · {_category_label(same.category)}', f'c:{capture.pk}:s',
            )])
        text = f'Which horse is this {thing} for? '
        text += 'Select a horse, or type part of its name.' if horses or rows else 'Type part of its name.'
    rows += [[(horse.name, f'c:{capture.pk}:h:{horse.pk}')] for horse in horses]
    rows.append([('Cancel', f'c:{capture.pk}:x')])
    return Reply(text, rows)


def _ask_category(capture):
    buttons = [(_category_label(value), f'c:{capture.pk}:k:{value}') for value in PHOTO_CATEGORIES]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([('Cancel', f'c:{capture.pk}:x')])
    return Reply(f'What type of photo of {capture.horse.name} is this?', rows, replace=True)


# ── A button ─────────────────────────────────────────────────────────────

# h horse, k photo type, s same again, x cancel, u undo; for a feed out
# (messaging/feed.py): l location, n unit, t feed type, e change the type, y save.
DATA = re.compile(r'^c:(\d+):([hksxulntey])(?::([a-z0-9_]+))?$')


def press(link, data, fetch):
    """The person selected a button. ``fetch(file_ref)`` gets a photo's
    file as ``(bytes, name)``, or raises ``FetchError``."""
    match = DATA.match(data or '')
    if match is None:
        return Reply(GONE, notice=True)
    pk, action, value = int(match.group(1)), match.group(2), match.group(3) or ''
    with transaction.atomic():
        # The lock: two fast taps on one button save one record.
        capture = (
            Capture.objects.select_for_update().filter(pk=pk, link=link).first()
        )
        if capture is None:
            return Reply(GONE, notice=True)
        capture.link = link
        if action == 'u':
            return _undo(capture)
        if not capture.is_open:
            return Reply('This is already done.', notice=True)
        if action == 'x':
            capture.state = Capture.State.CANCELLED
            capture.save(update_fields=['state'])
            return Reply('Cancelled. Nothing is saved.', replace=True)
        if capture.kind == Capture.Kind.FEED:
            from . import feed
            return feed.press(capture, action, value)
        if capture.kind in (Capture.Kind.WEIGHT, Capture.Kind.MOVE):
            from . import commands
            return commands.press(capture, action, value)
        if action == 'h' and capture.state == Capture.State.NEEDS_HORSE and value.isdigit():
            horse = _horses().filter(pk=int(value)).first()
            if horse is None:
                return Reply('This horse is not in the yard now. Type part of the name of the horse.', notice=True)
            capture.horse = horse
            if capture.kind == Capture.Kind.NOTE:
                return _save_note(capture)
            if capture.kind == Capture.Kind.DOCUMENT:
                return _save_document(capture, fetch)
            capture.state = Capture.State.NEEDS_CATEGORY
            capture.save(update_fields=['horse', 'state'])
            return _ask_category(capture)
        if action == 's' and capture.state == Capture.State.NEEDS_HORSE:
            same = _same_again(capture)
            if same is None:
                return Reply('That photo is too old now. Select the horse.', notice=True)
            capture.horse, capture.category = same.horse, same.category
            return _save_photo(capture, fetch)
        if action == 'k' and capture.state == Capture.State.NEEDS_CATEGORY and value in PHOTO_CATEGORIES:
            if capture.horse is None or not capture.horse.is_active:
                capture.state = Capture.State.CANCELLED
                capture.save(update_fields=['state'])
                return Reply('This horse is not in the yard now. Nothing is saved. Send the photo again.', replace=True)
            capture.category = value
            return _save_photo(capture, fetch)
    return Reply(GONE, notice=True)


def _undo_button(capture):
    return [[('Undo', f'c:{capture.pk}:u')]]


def _mark_saved(capture, **records):
    for name, record in records.items():
        setattr(capture, name, record)
    capture.state = Capture.State.SAVED
    capture.saved_at = timezone.now()
    capture.save()


def _save_photo(capture, fetch):
    user = capture.link.user
    if not can_add_photo(user):
        return Reply('Your role in EquiTab cannot add photos now. Nothing is saved.', replace=True)
    try:
        data, name = fetch(capture.file_ref)
    except FetchError as error:
        return Reply(f'{error} Nothing is saved. Select the button again, or send the photo again.', notice=True)
    upload, reason = check_upload(SimpleUploadedFile(name, data))
    if reason:
        capture.state = Capture.State.CANCELLED
        capture.save(update_fields=['state'])
        return Reply(f'EquiTab cannot use this file: {reason} Nothing is saved.', replace=True)
    photo = HorsePhoto.objects.create(
        horse=capture.horse, image=upload, category=capture.category,
        caption=capture.text[:200], uploaded_by=user, organisation_id=capture.organisation_id,
    )
    _mark_saved(capture, photo=photo)
    return Reply(
        f'Saved: {_category_label(capture.category)} photo of {capture.horse.name}.',
        _undo_button(capture), replace=True,
    )


def _save_note(capture):
    user = capture.link.user
    if not can_add_note(user):
        return Reply('Your role in EquiTab cannot add notes now. Nothing is saved.', replace=True)
    note = HorseNote.objects.create(
        horse=capture.horse, text=capture.text, created_by=user, organisation_id=capture.organisation_id,
    )
    _mark_saved(capture, horse_note=note)
    return Reply(f'Saved: note for {capture.horse.name}.', _undo_button(capture), replace=True)


def _save_document(capture, fetch):
    from django.core.exceptions import ValidationError

    from core.models import Document

    user = capture.link.user
    if not can_add_photo(user):
        return Reply('Your role in EquiTab cannot add documents now. Nothing is saved.', replace=True)
    try:
        data, _name = fetch(capture.file_ref)
    except FetchError as error:
        return Reply(f'{error} Nothing is saved. Select the button again, or send the file again.', notice=True)
    name = (capture.data or {}).get('name') or 'document.pdf'
    document = Document(
        horse=capture.horse, doc_type=Document.DocType.OTHER, title=capture.text[:200],
        file=SimpleUploadedFile(name, data), uploaded_by=user, organisation_id=capture.organisation_id,
    )
    try:
        # The checks of the Documents form: the type, the size, the content.
        document.full_clean(exclude=['organisation'])
    except ValidationError as error:
        capture.state = Capture.State.CANCELLED
        capture.save(update_fields=['state'])
        return Reply(f"EquiTab cannot use this file: {' '.join(error.messages)[:300]} Nothing is saved.", replace=True)
    document.save()
    capture.data = {**(capture.data or {}), 'document': document.pk}
    _mark_saved(capture)
    return Reply(f'Saved: document "{document.title}" for {capture.horse.name}.', _undo_button(capture), replace=True)


def _undo_document(capture):
    from core.models import Document

    if capture.saved_at < timezone.now() - timedelta(hours=UNDO_HOURS):
        return Reply(f'Undo stops after {UNDO_HOURS} hours. Delete it in EquiTab.', notice=True)
    user = capture.link.user
    if not can_add_photo(user):
        return Reply('Your role in EquiTab cannot do this now.', notice=True)
    document = Document.objects.filter(pk=(capture.data or {}).get('document'), horse=capture.horse).first()
    if document is not None:
        # A soft delete, as in the app: it is in Recently deleted.
        document.soft_delete(user)
    capture.state = Capture.State.UNDONE
    capture.save(update_fields=['state'])
    horse = capture.horse.name if capture.horse else 'the horse'
    return Reply(f'Undone. The document for {horse} is removed.', replace=True)


def _undo(capture):
    if capture.state == Capture.State.UNDONE:
        return Reply('This is already undone.', notice=True)
    if capture.state != Capture.State.SAVED:
        return Reply(GONE, notice=True)
    if capture.saved_at < timezone.now() - timedelta(hours=UNDO_HOURS):
        return Reply(f'Undo stops after {UNDO_HOURS} hours. Delete it in EquiTab.', notice=True)
    user = capture.link.user
    if capture.kind == Capture.Kind.FEED:
        from . import feed
        return feed.undo(capture)
    if capture.kind in (Capture.Kind.WEIGHT, Capture.Kind.MOVE):
        from . import commands
        return commands.undo(capture)
    if capture.kind == Capture.Kind.DOCUMENT:
        return _undo_document(capture)
    horse = capture.horse.name if capture.horse else 'the horse'
    if capture.kind == Capture.Kind.PHOTO:
        if not can_add_photo(user):
            return Reply('Your role in EquiTab cannot do this now.', notice=True)
        if capture.photo is not None:
            # A soft delete, as in the app: it is in Recently deleted.
            capture.photo.soft_delete(user)
        text = f'Undone. The photo of {horse} is removed.'
    else:
        if not can_add_note(user):
            return Reply('Your role in EquiTab cannot do this now.', notice=True)
        # ``note``: a training note, from before notes went to the Diary.
        for name in ('horse_note', 'note'):
            record = getattr(capture, name)
            if record is not None:
                record.delete()
                setattr(capture, name, None)
        text = f'Undone. The note for {horse} is removed.'
    capture.state = Capture.State.UNDONE
    capture.save(update_fields=['state', 'note', 'horse_note'])
    return Reply(text, replace=True)
