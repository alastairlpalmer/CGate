"""Make, sync and read notifications (notifications.models).

docs/SIDEBAR_AND_NOTIFICATIONS_PLAN.md, WP3.

Who gets a notification: every active user whose role can see the area it
is about (has_feature_access), who has not turned its topic off
(notifications/topics.py). The person who did the thing does not get told
about it. Each person chooses, topic by topic, where it goes: in the app,
by email, to their phone (notifications/push.py).

Event notifications (movements, money) are made from the code that does
the work, after the database commit, and never let a failure of their own
undo or break that work: an error here is logged and swallowed.

Needs-action notifications are a copy of the dashboard's attention list,
kept in step by ``sync_actions`` (hourly for everyone, at most every few
minutes for a person who is using the app, and each time a person opens the
notification centre).
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import asdict

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone

from organisations.people import members

from . import topics
from .models import (
    Notification,
    NotificationPreference,
    NotificationTopicPreference,
    PushSettings,
)

logger = logging.getLogger(__name__)

Category = Notification.Category

# The area a person must be able to see to get each category. Needs-action
# rows are gated item by item by the attention collectors themselves.
CATEGORY_FEATURE = {
    Category.MOVEMENT: 'horses',
    Category.MONEY: 'invoices',
}

SYNC_EVERY_SECONDS = 5 * 60
# More events than this at once (a nightly sweep finding 40 overdue
# invoices) become one notification that counts them.
GROUP_OVER = 5


# ── Preferences ──────────────────────────────────────────────────────────────

def _choices(topic, stored, old):
    """One topic's ``{'in_app', 'email', 'push'}``: the person's own row,
    or else what they chose for the category before there were topics."""
    row = stored.get(topic.key)
    if row is not None:
        return {'in_app': row.in_app, 'email': row.email, 'push': row.push}
    in_app, email = old.get(topic.category, (True, False))
    return {'in_app': in_app, 'email': email, 'push': topic.push}


def preferences(user):
    """``{topic key: {'in_app': bool, 'email': bool, 'push': bool}}`` for
    every topic, with the defaults filled in."""
    stored = {p.topic: p for p in NotificationTopicPreference.objects.filter(user=user)}
    old = {
        p.category: (p.in_app, p.email)
        for p in NotificationPreference.objects.filter(user=user)
    }
    return {topic.key: _choices(topic, stored, old) for topic in topics.TOPICS}


def kinds_off(user, channel, group=None, prefs=None):
    """The kinds this person turned off for ``channel`` ('in_app', 'email'
    or 'push'). A kind that is in no topic is never off."""
    prefs = prefs if prefs is not None else preferences(user)
    return frozenset(
        kind
        for topic in topics.TOPICS
        if (group is None or topic.group == group) and not prefs[topic.key][channel]
        for kind in topic.kinds
    )


def wants_any(user, channel, group, prefs=None):
    """Has this person a topic of ``group`` on for ``channel`` that their
    role can get?"""
    prefs = prefs if prefs is not None else preferences(user)
    return any(
        prefs[topic.key][channel] and topics.may_get(user, topic)
        for topic in topics.in_group(group)
    )


def push_settings(user):
    """This person's PushSettings, or one with the defaults (not saved)."""
    return PushSettings.objects.filter(user=user).first() or PushSettings(user=user)


def preference_groups(user):
    """The profile's Notifications tab: the two groups and their rows.
    A topic that the person's role can never get is left out."""
    prefs = preferences(user)
    groups = []
    for group in (topics.JOBS, topics.EVENTS):
        rows = [
            {'key': topic.key, 'label': topic.label, 'help': topic.help, **prefs[topic.key]}
            for topic in topics.in_group(group)
            if topics.may_get(user, topic)
        ]
        if rows:
            groups.append({
                'key': group,
                'label': topics.GROUP_LABELS[group],
                'help': topics.GROUP_HELP[group],
                'rows': rows,
            })
    return groups


def _hour(value):
    """An hour from a form, 0 to 23, or None."""
    try:
        hour = int(value)
    except (TypeError, ValueError):
        return None
    return hour if 0 <= hour <= 23 else None


def save_preferences(user, data):
    """Save the Notifications tab. ``data`` is the POST: for each topic a
    checkbox named ``<topic>_in_app``, ``<topic>_email`` and
    ``<topic>_push``, and the phone settings (``summary_hour``,
    ``only_overdue``, ``quiet_from``, ``quiet_to``).

    Only the topics on the person's form are saved. One that their role
    cannot get keeps its value, for the day the role changes.

    ``keep_push``: the form has no Phone column (the iPhone app, which
    cannot get web push), so each topic keeps its saved Phone choice."""
    channels = topics.CHANNELS
    if data.get('keep_push'):
        channels = tuple(channel for channel in channels if channel != 'push')
    turned_off = []
    for topic in topics.TOPICS:
        if not topics.may_get(user, topic):
            continue
        choice = {channel: data.get(f'{topic.key}_{channel}') == 'on' for channel in channels}
        NotificationTopicPreference.objects.update_or_create(
            user=user, topic=topic.key, defaults=choice,
        )
        if not choice['in_app']:
            turned_off.extend(topic.kinds)
    if turned_off:
        # Turned off: what is there now goes too, and the badge drops.
        Notification.objects.filter(
            recipient=user, kind__in=turned_off, read_at__isnull=True,
        ).update(read_at=timezone.now())

    if 'summary_hour' in data:
        # The form has the phone settings (web push is on for this app).
        quiet_from, quiet_to = _hour(data.get('quiet_from')), _hour(data.get('quiet_to'))
        if quiet_from is None or quiet_to is None or quiet_from == quiet_to:
            quiet_from = quiet_to = None
        summary_hour = _hour(data.get('summary_hour'))
        PushSettings.objects.update_or_create(user=user, defaults={
            'summary_hour': 7 if summary_hour is None else summary_hour,
            'only_overdue': data.get('only_overdue') == 'on',
            'quiet_from': quiet_from,
            'quiet_to': quiet_to,
        })


def enabled_categories(user):
    """The categories with a topic that shows in the app."""
    prefs = preferences(user)
    on = {topic.category for topic in topics.TOPICS if prefs[topic.key]['in_app']}
    return [c for c in Category.values if c in on]


# ── Reading ──────────────────────────────────────────────────────────────────

def visible(user):
    """This person's notifications, without the topics they turned off."""
    return Notification.objects.filter(recipient=user).exclude(kind__in=kinds_off(user, 'in_app'))


def unread_count(user):
    return visible(user).filter(read_at__isnull=True, resolved_at__isnull=True).count()


def mark_read(user, ids=None):
    """Mark some (``ids``) or all of this person's notifications read."""
    rows = Notification.objects.filter(recipient=user, read_at__isnull=True)
    if ids is not None:
        rows = rows.filter(pk__in=ids)
    return rows.update(read_at=timezone.now())


# ── Making event notifications ───────────────────────────────────────────────

def _current_actor():
    """The person whose request is running, if any (simple_history keeps
    the request on a thread-local for its own history rows)."""
    try:
        from simple_history.models import HistoricalRecords
        request = getattr(HistoricalRecords.context, 'request', None)
    except Exception:
        return None
    user = getattr(request, 'user', None)
    return user if getattr(user, 'is_authenticated', False) else None


def _short_key(*parts):
    raw = ':'.join(str(p) for p in parts)
    if len(raw) <= 180:
        return raw
    # Not a security use: a short, stable stand-in for a long key.
    return raw[:120] + ':' + hashlib.sha256(raw.encode()).hexdigest()[:40]


def _recipients(category, kind, feature, actor):
    """``[(user, in_app, email, push)]`` for an event of ``kind``."""
    from core.permissions import has_feature_access
    topic = topics.of_kind(kind)
    stored = {}
    if topic is not None:
        stored = {
            p.user_id: (p.in_app, p.email, p.push)
            for p in NotificationTopicPreference.objects.filter(topic=topic.key)
        }
    old = {
        p.user_id: (p.in_app, p.email)
        for p in NotificationPreference.objects.filter(category=category)
    }
    people = []
    # Only the people of the event's yard (organisations/people.py).
    for user in members(get_user_model().objects.filter(is_active=True)).order_by('pk'):
        if actor is not None and user.pk == actor.pk:
            continue
        if not has_feature_access(user, feature):
            continue
        if user.pk in stored:
            in_app, email, push = stored[user.pk]
        else:
            in_app, email = old.get(user.pk, (True, False))
            push = topic.push if topic is not None else False
        if in_app or email or push:
            people.append((user, in_app, email, push))
    return people


def notify(category, *, kind, title, body='', url='', dedupe_key, feature=None,
           tags='', actor=None):
    """Tell everyone who should know. Safe to call from any code path: it
    never raises. Returns how many notifications it made."""
    try:
        return _notify(category, kind=kind, title=title, body=body, url=url,
                       dedupe_key=dedupe_key, feature=feature or CATEGORY_FEATURE[category],
                       tags=tags or category, actor=actor)
    except Exception:
        logger.exception('Could not make the %s notification %r', category, dedupe_key)
        return 0


def _notify(category, *, kind, title, body, url, dedupe_key, feature, tags, actor):
    made = 0
    emails = []
    # ``[(user id, the id of their notification in the app, or None)]``
    phones = []
    for user, in_app, email, push in _recipients(category, kind, feature, actor):
        row = None
        if in_app:
            try:
                with transaction.atomic():
                    row, created = Notification.objects.get_or_create(
                        recipient=user, dedupe_key=dedupe_key,
                        defaults={
                            'category': category, 'kind': kind, 'title': title[:200],
                            'body': body[:500], 'url': url[:500], 'tags': tags[:100],
                        },
                    )
            except IntegrityError:
                created = False
            made += int(created)
            if not created:
                continue
        if email and user.email:
            emails.append(user.pk)
        if push:
            phones.append((user.pk, row.pk if row is not None else None))
    payload = {'title': title, 'body': body, 'url': url, 'category': category}
    if emails:
        from .tasks import send_notification_email
        transaction.on_commit(lambda: send_notification_email.delay(emails, payload))
    if phones:
        from messaging import notify as telegram

        from . import push as web_push
        if web_push.enabled() or telegram.enabled():
            from .tasks import send_push
            tag = hashlib.sha256(dedupe_key.encode()).hexdigest()[:24]
            transaction.on_commit(lambda: send_push.delay(phones, {**payload, 'tag': tag}))
    return made


def after_commit(func, *args, **kwargs):
    """Run a notify helper once the surrounding transaction commits, so a
    rolled-back change tells nobody. The actor is read now, while the
    request is still known."""
    kwargs.setdefault('actor', _current_actor())
    transaction.on_commit(lambda: func(*args, **kwargs))


# ── Horse movements ──────────────────────────────────────────────────────────

def _names(horses, limit=3):
    names = [h.name for h in horses]
    shown = ', '.join(names[:limit])
    rest = len(names) - limit
    return f'{shown} and {rest} more' if rest > 0 else shown


def horses_moved(event, horses, *, location=None, day=None, actor=None):
    """``event``: 'arrived', 'moved' or 'departed'."""
    from django.urls import reverse

    horses = [h for h in horses if h is not None]
    if not horses:
        return 0
    day = day or timezone.localdate()
    where = ''
    if location is not None:
        where = location.name + (f', {location.site}' if getattr(location, 'site', '') else '')
    verb = {'arrived': 'arrived', 'moved': 'moved', 'departed': 'left the yard'}[event]
    if len(horses) == 1:
        horse = horses[0]
        title = f'{horse.name} {verb}'
        url = reverse('horse_detail', args=[horse.pk])
    else:
        title = f'{len(horses)} horses {verb}'
        url = reverse('horse_list')
    if event == 'arrived':
        body = f'At {where}' if where else ''
    elif event == 'moved':
        body = f'To {where}' if where else ''
    else:
        body = f'From {where}' if where else ''
    if len(horses) > 1:
        body = f'{_names(horses)}' + (f' · {body}' if body else '')
    body += f' · {day.day} {day:%b}'
    key = _move_key(event, horses, getattr(location, 'pk', ''), day)
    return notify(Category.MOVEMENT, kind=event, title=title, body=body, url=url,
                  dedupe_key=key, actor=actor)


def _move_key(event, horses, location_pk, day):
    ids = '-'.join(str(h.pk) for h in sorted(horses, key=lambda h: h.pk))
    return _short_key('move', event, ids, location_pk, day.isoformat())


def move_undone(horses, *, moved_to_id, day, back_in=None, actor=None):
    """A group move was undone (PlacementService.undo_move_group).

    The "moved" notifications of that move are not true any more, so they
    go from everyone's list. Usually nobody has seen them: an Undo comes
    seconds after the slip. If somebody has read one, or gets movements
    by e-mail, one new notification says that the horses are back.

    ``back_in``: the location they are back in, or None if they came
    from more than one. Never raises. Returns how many it made.
    """
    try:
        return _move_undone(horses, moved_to_id, day, back_in, actor)
    except Exception:
        logger.exception('Could not put right the notifications of an undone move')
        return 0


def _move_undone(horses, moved_to_id, day, back_in, actor):
    from django.urls import reverse

    horses = [h for h in horses if h is not None]
    if not horses:
        return 0
    # The move told each horse on its own (PlacementService.move_horse).
    stale = Notification.objects.filter(
        category=Category.MOVEMENT,
        dedupe_key__in=[_move_key('moved', [horse], moved_to_id, day) for horse in horses],
    )
    # Read in the app, or sent by email or to a phone: it cannot be taken back.
    seen = (
        stale.filter(read_at__isnull=False).exists()
        or any(email or push for _, _, email, push in _recipients(Category.MOVEMENT, 'moved', 'horses', None))
    )
    stale.delete()
    if not seen:
        return 0
    one = len(horses) == 1
    if back_in is not None:
        where = f'in {back_in.name}'
    else:
        where = 'where it was' if one else 'where they were'
    if one:
        title = f'Move undone: {horses[0].name} is back {where}'
        url = reverse('horse_detail', args=[horses[0].pk])
        body = ''
    else:
        title = f'Move undone: {len(horses)} horses are back {where}'
        url = reverse('location_detail', args=[back_in.pk]) if back_in is not None else reverse('horse_list')
        body = _names(horses)
    body += (' · ' if body else '') + f'{day.day} {day:%b}'
    # The time is in the key: a group can go to the wrong place and come
    # back two times in one day, and each time is its own event. (A second
    # tap on one Undo does not get here: it finds nothing to put back.)
    key = _short_key(_move_key('undone', horses, moved_to_id, day), f'{timezone.now():%H%M%S%f}')
    return notify(Category.MOVEMENT, kind='moved', title=title, body=body, url=url,
                  dedupe_key=key, actor=actor)


# ── Money ────────────────────────────────────────────────────────────────────

def invoice_paid(invoice, actor=None):
    from django.urls import reverse
    from core.templatetags.ui_extras import gbp
    owner = getattr(invoice.owner, 'name', '')
    return notify(
        Category.MONEY, kind='invoice_paid',
        title=f'Invoice {invoice.invoice_number} paid',
        body=' · '.join(p for p in (owner, gbp(invoice.total)) if p),
        url=reverse('invoice_detail', args=[invoice.pk]),
        dedupe_key=_short_key('invoice-paid', invoice.pk, (invoice.paid_at or timezone.now()).date().isoformat()),
        actor=actor,
    )


def invoices_overdue(invoices, actor=None):
    from django.urls import reverse
    from core.templatetags.ui_extras import gbp
    invoices = list(invoices)
    if not invoices:
        return 0
    today = timezone.localdate()
    if len(invoices) > GROUP_OVER:
        total = sum((i.balance_due for i in invoices), start=0)
        return notify(
            Category.MONEY, kind='invoice_overdue',
            title=f'{len(invoices)} invoices are now overdue',
            body=f'{gbp(total)} owed',
            url=reverse('aged_debtors'),
            dedupe_key=_short_key('invoices-overdue', today.isoformat()),
            actor=actor,
        )
    made = 0
    for invoice in invoices:
        owner = getattr(invoice.owner, 'name', '')
        due = f'was due {invoice.due_date.day} {invoice.due_date:%b}' if invoice.due_date else ''
        made += notify(
            Category.MONEY, kind='invoice_overdue',
            title=f'Invoice {invoice.invoice_number} is overdue',
            body=' · '.join(p for p in (owner, gbp(invoice.balance_due), due) if p),
            url=reverse('invoice_detail', args=[invoice.pk]),
            dedupe_key=_short_key('invoice-overdue', invoice.pk),
            actor=actor,
        )
    return made


def xero_problem(what, detail='', actor=None):
    """Xero could not sync. One notification per kind of problem per day."""
    from django.urls import reverse
    return notify(
        Category.MONEY, kind='xero_problem',
        title=f'Xero: {what}',
        body=detail,
        url=reverse('app_settings') + '#set-integrations',
        dedupe_key=_short_key('xero', what, timezone.localdate().isoformat()),
        feature='xero',
        actor=actor,
    )


# ── Needs action ─────────────────────────────────────────────────────────────

def _tags_for(row):
    tags = [row.severity]
    for item in row.items:
        tags.append('yard' if item.category == 'documents' else item.category)
    return ' '.join(dict.fromkeys(tags))


def _line(item):
    return {
        'text': item.detail or item.label,
        'kind': item.kind,
        'severity': item.severity,
        'due': item.due_date.isoformat() if item.due_date else '',
        'delta': item.delta,
        'actions': [asdict(a) for a in item.actions],
    }


def _row_fields(row):
    from core.dashboard import dismissals
    if row.kind == 'visit':
        body = f'{row.subtitle} · {len(row.horses)} horses, one visit'
    else:
        parts = [row.subtitle] if row.subtitle else []
        parts += [item.detail or item.label for item in row.items]
        body = ' · '.join(p for p in parts if p)
    data = {
        'lines': [_line(item) for item in row.items] if row.kind != 'visit' else [_line(row.items[0])],
        'row_action': asdict(row.action) if row.action else None,
        'dismiss': [] if row.key == 'invoices-more' else [dismissals.token(i) for i in row.items],
        'horses': len(row.horses),
        'visit': row.kind == 'visit',
        'horse_id': row.horse.pk if row.horse is not None else None,
    }
    return {
        'kind': row.items[0].kind if row.items else 'action',
        'severity': row.severity,
        'tags': _tags_for(row)[:100],
        'title': row.title[:200],
        'body': body[:500],
        'url': (row.url or '')[:500],
        'due_date': row.due_date,
        'data': data,
    }


def _live_rows(user, today, without=frozenset()):
    """The Needs action rows for this person now. ``without``: kinds to
    leave out (the topics they turned off for one channel)."""
    from core.dashboard import attention, dismissals
    items = attention.collect(user, today=today)
    if without:
        items = [item for item in items if item.kind not in without]
    items, _ = dismissals.without_dismissed(items)
    inbox, _ = attention.split(items, today)
    return attention.rows(inbox, user)


def job_rows(user, channel, today=None):
    """The open work this person wants by ``channel`` ('email' or
    'push'), most urgent first: ``[{'title', 'body', 'url', 'severity'}]``."""
    prefs = preferences(user)
    if not wants_any(user, channel, topics.JOBS, prefs):
        return []
    rows = _live_rows(user, today or timezone.localdate(), kinds_off(user, channel, topics.JOBS, prefs))
    result = []
    for row in rows:
        fields = _row_fields(row)
        result.append({key: fields[key] for key in ('title', 'body', 'url', 'severity')})
    return result


def push_summary(user, today=None, rows=None):
    """The day's summary for this person's phone, or None when there is
    nothing to say. ``{'title', 'body', 'url', 'tag'}``."""
    from django.urls import reverse

    if rows is None:
        rows = job_rows(user, 'push', today)
    if not rows:
        return None
    overdue = sum(1 for row in rows if row['severity'] == 'overdue')
    if push_settings(user).only_overdue and not overdue:
        return None
    due = sum(1 for row in rows if row['severity'] == 'due')
    other = len(rows) - overdue - due
    parts = []
    if overdue:
        parts.append(f'{overdue} overdue')
    if due:
        parts.append(f'{due} due today')
    if other:
        parts.append(f'{other} to check')
    names = [row['title'] for row in rows[:3]]
    body = ' · '.join(names)
    if len(rows) > 3:
        body += f' and {len(rows) - 3} more'
    return {
        'title': 'Work to do: ' + ', '.join(parts),
        'body': body,
        'url': reverse('dashboard') + '?notifications=action',
        'tag': 'summary',
    }


def _sync_key(user_pk):
    """The throttle of one person in the current yard. Without the yard, a
    sync in yard A held back the sync of the person's yard B."""
    from organisations.fields import yard_or_default_id

    return f'notif-sync:{yard_or_default_id()}:{user_pk}'


def sync_actions(user, *, force=False, today=None):
    """Bring this person's needs-action notifications in step with the
    attention list. New rows are made unread; rows that left the list are
    closed. Runs at most every SYNC_EVERY_SECONDS unless ``force``.
    Returns True when it ran."""
    if not force and not cache.add(_sync_key(user.pk), 1, SYNC_EVERY_SECONDS):
        return False
    try:
        _sync_actions(user, today or timezone.localdate())
    except Exception:
        logger.exception('Needs-action sync failed for user %s', user.pk)
        return False
    return True


def _sync_actions(user, today):
    now = timezone.now()
    open_rows = {
        n.dedupe_key: n
        for n in Notification.objects.filter(
            recipient=user, category=Category.ACTION, resolved_at__isnull=True,
        )
    }
    prefs = preferences(user)
    live = {}
    if wants_any(user, 'in_app', topics.JOBS, prefs):
        for row in _live_rows(user, today, kinds_off(user, 'in_app', topics.JOBS, prefs)):
            due = row.due_date.isoformat() if row.due_date else ''
            live[_short_key('action', row.key, due)] = row

    for key, row in live.items():
        fields = _row_fields(row)
        existing = open_rows.get(key)
        if existing is None:
            # New, or back after it was closed (a restored dismissal).
            Notification.objects.update_or_create(
                recipient=user, dedupe_key=key,
                defaults={**fields, 'category': Category.ACTION, 'created_at': now,
                          'read_at': None, 'resolved_at': None},
            )
            continue
        changed = [name for name, value in fields.items() if getattr(existing, name) != value]
        if changed:
            for name in changed:
                setattr(existing, name, fields[name])
            existing.save(update_fields=changed)

    gone = [n.pk for key, n in open_rows.items() if key not in live]
    if gone:
        Notification.objects.filter(pk__in=gone).update(resolved_at=now)
        Notification.objects.filter(pk__in=gone, read_at__isnull=True).update(read_at=now)


def sync_everyone():
    """The hourly sync: every active person, whether or not they are in the
    app, so the badge is right when they open it and the morning email
    has what is new."""
    ran = 0
    for user in members(get_user_model().objects.filter(is_active=True)):
        ran += int(sync_actions(user, force=True))
    return ran


def resync_soon(user=None):
    """Forget the throttle, so the next look syncs at once (after a
    dismissal, a restore, or a job done from the panel)."""
    if user is None:
        for pk in members(get_user_model().objects.filter(is_active=True)).values_list('pk', flat=True):
            cache.delete(_sync_key(pk))
    else:
        cache.delete(_sync_key(user.pk))


# ── Clean-up ─────────────────────────────────────────────────────────────────

KEEP_READ_DAYS = 90
KEEP_SUMMARY_CLAIM_DAYS = 7


def purge_old(now=None):
    """Delete notifications read more than KEEP_READ_DAYS ago."""
    from datetime import timedelta
    from .models import PushSummarySent

    now = now or timezone.now()
    cutoff = now - timedelta(days=KEEP_READ_DAYS)
    deleted, _ = Notification.objects.filter(read_at__lt=cutoff).delete()
    # The claims of old phone summaries: only today's claim stops a second
    # summary, so a week is plenty.
    PushSummarySent.objects.filter(day__lt=(now - timedelta(days=KEEP_SUMMARY_CLAIM_DAYS)).date()).delete()
    return deleted
