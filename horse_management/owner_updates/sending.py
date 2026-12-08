"""Sending updates to the owners.

- Every owner of the horse gets it (all the co-owners, not only the
  primary contact). A horse with no shares goes to the owner of its stay.
- One email for each owner, with all of their horses' updates in it.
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
    for update in updates:
        missing = []
        for owner in owners_of(update.horse):
            if email_address(owner):
                bundles.setdefault(owner, []).append(update)
            else:
                missing.append(owner)
        if missing:
            result.no_email.append((update, missing))

    business = BusinessSettings.get_settings()
    for owner, owned in bundles.items():
        address = email_address(owner)
        items = [{'update': u, 'link': link_url(link_for(u.horse, owner))} for u in owned]
        images = _inline_photos(items)
        subject = (owned[0].title if len(owned) == 1
                   else f'News of your {len(owned)} horses from {business.business_name}')
        html = render_to_string('notifications/email/owner_update.html', {
            'owner': owner, 'items': items, 'business': business,
        })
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


def _inline_photos(items):
    """The photos to show in the email itself (cid: images), so the owner
    sees them without opening the page. Sets ``item['inline']`` for the
    template and returns the images to attach. A photo that cannot be read
    is left out."""
    images = []
    for item in items:
        shown = []
        for photo in item['update'].photos.all()[:EMAIL_PHOTOS]:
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

