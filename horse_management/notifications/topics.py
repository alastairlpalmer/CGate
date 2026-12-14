"""What a person can choose to be told about.

The profile's Notifications tab is a table of these topics. For each one
the person chooses where it goes: in the app, by email, to their phone
(NotificationTopicPreference).

There are two groups:

* ``jobs``: work that is overdue or due today. Each topic is one or more
  kinds of the dashboard's attention list (core.dashboard.attention). In
  the app they are the Needs action rows. By email and to the phone they
  come as one summary a day.
* ``events``: something happened (a horse arrived, an invoice was paid).
  The kinds are those that notifications.centre gives its event
  notifications. They go out when they happen.

A topic shows only to a person whose role can see one of its
``features``. The code that makes the notifications does the real access
check; this only keeps rows that can never fire out of the table.

To add a kind: put it in a topic here. A test fails when an attention
kind is in no topic (notifications/test_push.py).
"""

from dataclasses import dataclass

from .models import Notification

Category = Notification.Category

JOBS = 'jobs'
EVENTS = 'events'

CHANNELS = ('in_app', 'email', 'push')

GROUP_LABELS = {
    JOBS: 'Work to do',
    EVENTS: 'When something happens',
}
GROUP_HELP = {
    JOBS: 'Work that is overdue or due today. By email and on your phone it comes as one summary a day.',
    EVENTS: 'These come when they happen. You are not told about a change that you made.',
}


@dataclass(frozen=True)
class Topic:
    key: str
    label: str
    help: str
    group: str
    category: str
    kinds: tuple
    features: tuple
    # The start value of "On your phone". Work is on; events are off, so
    # a phone is quiet until the person asks for more.
    push: bool = False
    # A setting that switches the area on. While it is off, nobody gets
    # the topic and Settings does not list it (owner updates).
    switch: str = ''
    # A module that must be on for the person's yard (organisations/
    # modules.py). While it is off there, nobody of that yard gets the
    # topic and Settings does not list it (racing).
    module: str = ''


TOPICS = (
    # ── Work to do ──
    Topic('vaccinations', 'Vaccinations', 'A vaccination is due, also EHV for a mare in foal.',
          JOBS, Category.ACTION, ('vaccination', 'ehv'), ('health',), push=True),
    Topic('farrier', 'Farrier', 'A horse is due the farrier.',
          JOBS, Category.ACTION, ('farrier',), ('health',), push=True),
    Topic('worming', 'Worming and egg counts', 'A wormer is due, or an egg count is high.',
          JOBS, Category.ACTION, ('worming', 'egg_count'), ('health',), push=True),
    Topic('vet', 'Vet follow-ups', 'The vet asked to see a horse again.',
          JOBS, Category.ACTION, ('vet',), ('health',), push=True),
    Topic('breeding', 'Breeding and foals', 'A scan, a foal that is due, a newborn check, a foal passport.',
          JOBS, Category.ACTION, ('scan', 'foal', 'foal_check', 'foal_passport'), ('breeding',), push=True),
    Topic('documents', 'Documents and passports', 'A document or a passport is missing or runs out.',
          JOBS, Category.ACTION, ('document',), ('horses',), push=True),
    Topic('departures', 'Departures', 'A horse is due to leave, or left and waits for you to confirm.',
          JOBS, Category.ACTION, ('departure', 'departure_expected'), ('horses',), push=True),
    Topic('rates', 'Rates to check', 'A horse moved and its rate may be wrong.',
          JOBS, Category.ACTION, ('rate',), ('horses',), push=True),
    Topic('feed', 'Feed stock', 'A feed is low.',
          JOBS, Category.ACTION, ('feed',), ('feed',), push=True),
    Topic('yard', 'Yard and calendar', 'A location is over capacity, or the calendar has an item for today.',
          JOBS, Category.ACTION, ('capacity', 'calendar'), ('locations', 'dashboard'), push=True),
    Topic('training', 'Training', 'The lot board, lots not confirmed, horses with no work, reviews.',
          JOBS, Category.ACTION,
          ('training_board', 'training_unconfirmed', 'training_no_work', 'training_review'),
          ('training',), push=True),
    Topic('invoices_due', 'Invoices to chase', 'An invoice is not paid and is past its due date.',
          JOBS, Category.ACTION, ('invoice',), ('invoices',), push=True),
    Topic('charge_requests', 'Charge requests', 'Yard staff asked for a charge, and it waits for you to approve it.',
          JOBS, Category.ACTION, ('charge_request',), ('charges',), push=True),
    Topic('owner_updates', 'Owner updates', 'Owner updates wait to be sent, or a horse has had no update for a time.',
          JOBS, Category.ACTION, ('owner_update',), ('owners',), push=True,
          switch='OWNER_UPDATES_ENABLED'),
    Topic('door_tags', 'Door tags', 'On 1 January the ages go up. Print the door tags again.',
          JOBS, Category.ACTION, ('door_tags',), ('horses',), push=True,
          module='racing'),
    Topic('staff_certificates', 'Staff certificates', 'A certificate of a member of staff runs out within 30 days.',
          JOBS, Category.ACTION, ('certificate',), ('staff',), push=True),

    # ── When something happens ──
    Topic('arrivals', 'A horse arrives', 'Somebody logged an arrival.',
          EVENTS, Category.MOVEMENT, ('arrived',), ('horses',)),
    Topic('moves', 'A horse moves', 'Somebody moved a horse to another location.',
          EVENTS, Category.MOVEMENT, ('moved',), ('horses',)),
    Topic('leaves', 'A horse leaves', 'Somebody logged a departure.',
          EVENTS, Category.MOVEMENT, ('departed',), ('horses',)),
    Topic('invoice_paid', 'An invoice is paid', 'Somebody marked an invoice as paid.',
          EVENTS, Category.MONEY, ('invoice_paid',), ('invoices',)),
    Topic('invoice_overdue', 'An invoice becomes overdue', 'An invoice passed its due date last night.',
          EVENTS, Category.MONEY, ('invoice_overdue',), ('invoices',)),
    Topic('xero', 'Xero cannot sync', 'Xero refused an invoice or a contact, or lost its connection.',
          EVENTS, Category.MONEY, ('xero_problem',), ('xero',)),
)

BY_KEY = {topic.key: topic for topic in TOPICS}
BY_KIND = {kind: topic for topic in TOPICS for kind in topic.kinds}


def of_kind(kind):
    """The topic a notification of this kind belongs to, or None."""
    return BY_KIND.get(kind)


def in_group(group):
    return [topic for topic in TOPICS if topic.group == group]


def may_get(user, topic):
    """Can this person's role see an area the topic is about, and is the
    area switched on (for the current yard: the person's yard in a request,
    the yard of the task in a task)?"""
    from django.conf import settings

    from core.permissions import has_feature_access
    if topic.switch and not getattr(settings, topic.switch, False):
        return False
    if topic.module:
        from organisations.modules import module_on

        if not module_on(topic.module):
            return False
    return any(has_feature_access(user, feature) for feature in topic.features)
