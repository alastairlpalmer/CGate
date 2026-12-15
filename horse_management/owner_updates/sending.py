"""Sending updates to the owners.

- Every owner of the horse gets it (all the co-owners, not only the
  primary contact). A horse with no shares goes to the owner of its stay.
- Yard news goes to every owner with a horse on the yard; a note to one
  owner goes to that owner only.
- One email for each owner, with all of their updates in it: their notes
  first, then yard news, then their horses. A quick message about several
  of their horses is in it once, with the names of the horses.
- No email goes in quiet hours: an update sent then waits for the end of
  them (tasks.send_queued_owner_updates).
- An owner with no email that works is listed, so the yard can share the
  update from the phone (WhatsApp, a text) and mark it as shared.
"""

import logging
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import time, timedelta
from email.mime.image import MIMEImage

from django.conf import settings
from django.db import transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import OwnerLink, OwnerUpdate, link_expiry

logger = logging.getLogger(__name__)

# Photos shown in the email itself, for each update. The rest are on the
# owner's page.
EMAIL_PHOTOS = 3


def owners_of(horse):
    """Everyone who owns ``horse``, primary contact first."""
    shares = list(horse.ownership_shares.primary_first().select_related('owner'))
    if shares:
        return [share.owner for share in shares]
    stay = horse.current_placement
    return [stay.owner] if stay is not None and stay.owner_id else []


def everyone_on_the_yard():
    """Every owner of a horse on the yard, once each, A to Z: who yard
    news goes to."""
    from .drafting import horses_with_owners
    seen = {}
    for horse in horses_with_owners():
        for owner in owners_of(horse):
            seen.setdefault(owner.pk, owner)
    return sorted(seen.values(), key=lambda o: o.name.lower())


def recipients(update, everyone=None):
    """Who gets ``update``. ``everyone`` is everyone_on_the_yard(), when
    the caller has it already."""
    if update.is_note:
        return [update.owner] if update.owner_id else []
    if update.horse_id:
        return owners_of(update.horse)
    return everyone if everyone is not None else everyone_on_the_yard()


def email_address(owner):
    """The address updates go to, or '' when there is none that works."""
    from notifications.mail import can_email
    address = owner.updates_address
    return address if can_email(owner, address) else ''


# ── Quiet hours ──────────────────────────────────────────────────────────────

def in_quiet_hours(now=None):
    hour = timezone.localtime(now or timezone.now()).hour
    start, end = settings.OWNER_UPDATES_QUIET_START, settings.OWNER_UPDATES_QUIET_END
    if start == end:
        return False
    return hour >= start or hour < end if start > end else start <= hour < end


def end_of_quiet_hours(now=None):
    """When the quiet hours that hold ``now`` end."""
    local = timezone.localtime(now or timezone.now())
    end = local.replace(hour=settings.OWNER_UPDATES_QUIET_END, minute=0, second=0, microsecond=0)
    if end <= local:
        end += timedelta(days=1)
    return end


# ── Links ────────────────────────────────────────────────────────────────────

def link_for(horse, owner):
    """The owner's live link to ``horse``, made or kept open for
    OWNER_UPDATES_LINK_DAYS more."""
    link = OwnerLink.objects.live().filter(horse=horse, owner=owner).first()
    if link is None:
        # An old one ran out: close it, so the new one is the only open one.
        OwnerLink.objects.filter(horse=horse, owner=owner, revoked_at__isnull=True).update(
            revoked_at=timezone.now())
        return OwnerLink.objects.create(horse=horse, owner=owner)
    link.expires_at = link_expiry()
    link.save(update_fields=['expires_at'])
    return link


def link_url(link):
    from notifications.mail import absolute_url
    return absolute_url(reverse('owner_updates:owner_page', args=[link.key]))


def share_text(update, link=None):
    """The update as plain text, for the phone's share sheet."""
    parts = [update.title]
    for heading, text in (('', update.summary), ('From the yard', update.comment), ('Plans', update.plans)):
        if text.strip():
            parts.append(f'{heading}:\n{text.strip()}' if heading else text.strip())
    if link is not None:
        url = link_url(link)
        if url:
            parts.append(f'Photos and all the updates: {url}')
    return '\n\n'.join(parts)


# ── Sending ──────────────────────────────────────────────────────────────────

@dataclass
class Result:
    sent: list = field(default_factory=list)        # updates sent
    queued: list = field(default_factory=list)      # updates that wait for the morning
    emails: int = 0
    no_email: list = field(default_factory=list)    # (update, [owners with no email that works])
    failed: list = field(default_factory=list)      # owners whose email did not go

    def message(self):
        if self.queued:
            when = timezone.localtime(self.queued[0].send_after)
            n = len(self.queued)
            return (f'{n} update{"s" if n != 1 else ""} will go at {when:%H:%M}, '
                    f'when the quiet hours end.')
        n = len(self.sent)
        text = (f'{n} update{"s" if n != 1 else ""} sent in {self.emails} email{"s" if self.emails != 1 else ""}.'
                if self.sent else 'Nothing was sent by email.')
        if self.failed:
            text += f' The email to {", ".join(o.name for o in self.failed)} did not go. Try again later.'
        if self.no_email:
            names = sorted({owner.name for _update, owners in self.no_email for owner in owners})
            text += f' No email that works for {", ".join(names)}: share it from your phone.'
        return text


def send(updates, user=None, *, now=None):
    """Send the updates that can go. In quiet hours they wait instead."""
    now = now or timezone.now()
    ready = [u for u in updates if u.can_send or (u.status == OwnerUpdate.Status.QUEUED and not u.needs_word)]
    result = Result()
    if not ready:
        return result
    if in_quiet_hours(now):
        when = end_of_quiet_hours(now)
        for update in ready:
            update.status = OwnerUpdate.Status.QUEUED
            update.send_after = when
            update.sent_by = update.sent_by or user
            update.save(update_fields=['status', 'send_after', 'sent_by', 'updated_at'])
            result.queued.append(update)
        return result
    return _send_now(ready, user, now, result)


def _send_now(updates, user, now, result):
    from notifications.mail import message

    from core.models import BusinessSettings

    bundles = OrderedDict()       # owner -> [update]
    reached = {u.pk: [] for u in updates}
    everyone = everyone_on_the_yard() if any(u.is_news for u in updates) else None
    for update in updates:
        missing = []
        for owner in recipients(update, everyone):
            if email_address(owner):
                bundles.setdefault(owner, []).append(update)
            else:
                missing.append(owner)
        if missing:
            result.no_email.append((update, missing))

    business = BusinessSettings.get_settings()
    for owner, owned in bundles.items():
        address = email_address(owner)
        items = email_items(owner, owned)
        images = _inline_photos(items)
        html = render_to_string('notifications/email/owner_update.html', {
            'owner': owner, 'items': items, 'business': business,
            'horse_names': _names(sorted({h.name for item in items for h in item['horses']})),
        })
        subject = _subject(items, business)
        email = message(subject, html, [address])
        if business.email:
            email.reply_to = [business.email]
        for image in images:
            email.attach(image)
        if images:
            email.mixed_subtype = 'related'
        try:
            email.send()
        except Exception:
            logger.exception('Owner update email to owner %s failed', owner.pk)
            result.failed.append(owner)
            continue
        result.emails += 1
        for u in owned:
            reached[u.pk].append({'owner': owner.pk, 'name': owner.name, 'address': address})

    for update in updates:
        if not reached[update.pk]:
            # Nobody could get it by email: it stays a draft, to share
            # from a phone. A queued one goes back to the drafts.
            if update.status == OwnerUpdate.Status.QUEUED:
                update.status = OwnerUpdate.Status.DRAFT
                update.send_after = None
                update.save(update_fields=['status', 'send_after', 'updated_at'])
            continue
        with transaction.atomic():
            update.status = OwnerUpdate.Status.SENT
            update.sent_at = now
            update.sent_by = update.sent_by or user
            update.sent_to = reached[update.pk]
            update.send_after = None
            update.save(update_fields=['status', 'sent_at', 'sent_by', 'sent_to', 'send_after', 'updated_at'])
        result.sent.append(update)
    return result


def _names(names):
    """"Ace", "Ace and Bolt", "Ace, Bolt and Clover"."""
    names = list(names)
    if len(names) < 2:
        return ''.join(names)
    return f'{", ".join(names[:-1])} and {names[-1]}'


# The order of an owner's email: notes to them, yard news, their horses.
_ORDER = {'note': 0, 'news': 1}


def email_items(owner, updates, preview=False):
    """The sections of one owner's email, in order. Each is
    {update, title, horses, links [{horse, url}], photos}. The updates of
    one batch (a quick message about several horses) make one section.

    ``preview``: for the yard to see the email before it goes. No link is
    made or kept open (a link goes to the owner), and each photo has the
    address of its small copy on this site (``item['inline']``)."""
    items, by_batch = [], {}
    for update in sorted(updates, key=lambda u: (_ORDER.get(u.kind, 2), u.horse.name if u.horse_id else '')):
        if update.batch and update.horse_id and update.batch in by_batch:
            item = by_batch[update.batch]
            item['horses'].append(update.horse)
            item['updates'].append(update)
            continue
        item = {'update': update, 'horses': [update.horse] if update.horse_id else [], 'updates': [update]}
        if update.batch and update.horse_id:
            by_batch[update.batch] = item
        items.append(item)
    for item in items:
        update = item['update']
        if len(item['horses']) > 1:
            item['title'] = f'{_names(h.name for h in item["horses"])}: news from the yard'
        else:
            item['title'] = update.title
        item['links'] = [{'horse': horse, 'url': '#' if preview else link_url(link_for(horse, owner))}
                         for horse in item['horses']]
        # A batch has the same photos on each horse: the first one's.
        item['photos'] = list(update.photos.all()[:EMAIL_PHOTOS])
        if preview:
            item['inline'] = [{'photo': photo, 'src': (photo.thumb or photo.image).url} for photo in item['photos']]
    # A note or yard news with a voice note: the owner listens on the page
    # of one of their horses, where it shows too.
    first = next((h for item in items for h in item['horses']), None)
    for item in items:
        if not item['horses'] and item['update'].voice_note:
            horse = first or _a_horse_of(owner)
            url = '#' if preview else (link_url(link_for(horse, owner)) if horse else '')
            item['links'] = [{'horse': horse, 'url': url}] if horse else []
    return items


def _a_horse_of(owner):
    from .drafting import horses_on_the_yard
    return horses_on_the_yard().filter(ownership_shares__owner=owner).first()


def _subject(items, business):
    horses = {h.pk for item in items for h in item['horses']}
    if len(items) == 1 and len(horses) <= 1:
        update = items[0]['update']
        if update.is_note:
            return f'A note from {business.business_name}'
        if update.is_news:
            return f'News from {business.business_name}'
        return items[0]['title']
    if len(horses) > 1:
        return f'News of your {len(horses)} horses from {business.business_name}'
    return f'News from {business.business_name}'


def _inline_photos(items):
    """The photos to show in the email itself (cid: images), so the owner
    sees them without opening the page. Sets ``item['inline']`` for the
    template and returns the images to attach. A photo that cannot be read
    is left out."""
    images = []
    for item in items:
        shown = []
        for photo in item['photos']:
            source = photo.thumb or photo.image
            cid = f'photo-{photo.pk}'
            try:
                with source.open('rb') as f:
                    image = MIMEImage(f.read())
            except Exception:   # a file that is gone, or a type mail cannot show (HEIC)
                logger.warning('Could not attach photo %s to an owner update', photo.pk)
                continue
            image.add_header('Content-ID', f'<{cid}>')
            image.add_header('Content-Disposition', 'inline', filename=f'{cid}.jpg')
            images.append(image)
            shown.append({'photo': photo, 'cid': cid})
        item['inline'] = shown
    return images


def mark_shared(update, user=None, now=None):
    """The yard shared the update from its phone (the share sheet)."""
    update.status = OwnerUpdate.Status.SENT
    update.sent_at = now or timezone.now()
    update.sent_by = user
    update.sent_to = [{'owner': None, 'name': 'Shared from a phone', 'address': ''}]
    update.save(update_fields=['status', 'sent_at', 'sent_by', 'sent_to', 'updated_at'])


def quiet_hours_label():
    start = time(settings.OWNER_UPDATES_QUIET_START)
    end = time(settings.OWNER_UPDATES_QUIET_END)
    return f'{start:%H:%M} to {end:%H:%M}'

