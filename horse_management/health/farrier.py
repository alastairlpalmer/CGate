"""The farrier page: who may open it, and the only queries it may run.

docs/FARRIER_PAGE_PLAN.md, sections 4 and 8. Two rules live here so the
views cannot get them wrong:

* **The gate.** ``provider_page`` lets a view run only for a signed-in
  user with Full on ``farrier_portal`` whose login is linked to an active
  ``ServiceProvider``. The provider is put on ``request.provider``. A user
  with the access but no linked provider sees a page that says so.
* **The scope.** Every query takes that provider. No view reads a
  provider id from the URL or a form, so one farrier can never reach
  another farrier's visits or prices: an id that is not theirs is a 404.
"""

from functools import wraps

from django.shortcuts import get_object_or_404, render

from billing.models import ServiceItem, ServiceProvider
from core.permissions import LEVEL_FULL, feature_required, is_provider_only

from .models import ProviderVisit


def provider_page(view_func):
    """Gate a farrier page view; see the module docstring.

    A signed-out visitor goes to "Who is on the yard today?". That page
    asks them to scan the yard's QR code: only the address in the code
    (with its secret) shows the list of names.
    """

    @wraps(view_func)
    def _outer(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.shortcuts import redirect
            return redirect('farrier:who')
        return _wrapped(request, *args, **kwargs)

    @feature_required('farrier_portal', LEVEL_FULL)
    def _wrapped(request, *args, **kwargs):
        provider = ServiceProvider.for_user(request.user)
        if provider is None:
            if not is_provider_only(request.user):
                # Staff (an administrator, a superuser) opening the
                # farrier's page, for example from the QR code: say what
                # the page is and how to test it, not "ask the yard".
                return render(request, 'farrier/staff_notice.html')
            return render(request, 'farrier/no_provider.html', status=403)
        request.provider = provider
        return view_func(request, *args, **kwargs)

    return _outer


def qr_sign_in_farriers():
    """Farriers who can be picked on "Who is on the yard today?".

    An active farrier provider with a linked, active, farrier-only login.
    A provider linked to a staff login (or to a switched-off login) is
    never offered, so the QR code can never sign anyone in as staff.

    A farrier with no login is not offered. An anonymous request never
    makes a login: staff make them when they open the QR code page
    (``prepare_qr_logins``).
    """
    providers = (
        ServiceProvider.objects.filter(
            provider_type=ServiceProvider.ProviderType.FARRIER, is_active=True,
            user__isnull=False, user__is_active=True,
        )
        .select_related('user')
        .order_by('name')
    )
    return [p for p in providers if is_provider_only(p.user)]


def prepare_qr_logins():
    """Make a farrier-only login for each active farrier with no login.

    Called from the staff QR code page, so the QR code works for every
    farrier the yard has added, without a login made by hand. Returns the
    providers that could not get a safe login (see ``ensure_farrier_login``).
    """
    refused = []
    providers = ServiceProvider.objects.filter(
        provider_type=ServiceProvider.ProviderType.FARRIER, is_active=True, user__isnull=True,
    )
    for provider in providers:
        if ensure_farrier_login(provider) is None:
            refused.append(provider)
    return refused


# --- The secret in the QR code address ----------------------------------------

def qr_token():
    """The yard's current QR code secret, made on first use."""
    import secrets

    from django.db import transaction

    from core.models import BusinessSettings

    settings_row = BusinessSettings.get_settings()
    if settings_row.farrier_qr_token:
        return settings_row.farrier_qr_token
    with transaction.atomic():
        locked = BusinessSettings.objects.select_for_update().get(pk=settings_row.pk)
        if not locked.farrier_qr_token:
            locked.farrier_qr_token = secrets.token_urlsafe(32)
            locked.skip_history_when_saving = True
            locked.save(update_fields=['farrier_qr_token'])
        return locked.farrier_qr_token


def regenerate_qr_token():
    """Make a new QR code secret, so every old code stops working.

    Also signs out every farrier-only login, so a session that was opened
    with a leaked code ends. Returns the number of sessions ended.
    """
    import secrets

    from core.account_security import sign_out_everywhere
    from core.models import BusinessSettings

    settings_row = BusinessSettings.get_settings()
    settings_row.farrier_qr_token = secrets.token_urlsafe(32)
    settings_row.skip_history_when_saving = True
    settings_row.save(update_fields=['farrier_qr_token'])
    ended = 0
    providers = ServiceProvider.objects.filter(
        provider_type=ServiceProvider.ProviderType.FARRIER, user__isnull=False,
    ).select_related('user')
    for provider in providers:
        if is_provider_only(provider.user):
            ended += sign_out_everywhere(provider.user)
    return ended


def yard_of_qr_token(token):
    """The id of the yard whose current QR code secret is ``token``, or None.

    The QR code page opens with no one signed in, so the secret finds its
    yard (wave 2, step 5). Each yard's secret is 32 random bytes.
    """
    import hmac

    from core.models import BusinessSettings
    from organisations.context import all_organisations

    if not token:
        return None
    with all_organisations():
        row = (
            BusinessSettings._base_manager.filter(farrier_qr_token=str(token))
            .values_list('organisation_id', 'farrier_qr_token')
            .first()
        )
    if row is None or not hmac.compare_digest(str(token), row[1]):
        return None
    from organisations.models import is_open_yard

    if not is_open_yard(row[0]):
        return None  # a suspended or closed yard: its QR code stops
    return row[0]


def _farrier_role():
    """The role a QR-made farrier login gets: farrier page only.

    The seeded "Farrier" role (migration 0053), made again with the same
    access if the yard deleted it. Returns None if the yard has changed
    the "Farrier" role so that it reaches more than the farrier page:
    such a role is never given out by the QR code.
    """
    import importlib

    from core.models import Role
    from core.permissions import LEVEL_HIDDEN

    seed = importlib.import_module('core.migrations.0053_seed_farrier_role')
    role, _ = Role.objects.get_or_create(
        name='Farrier',
        defaults={
            'description': 'A visiting farrier: their own visit page only.',
            'access': dict(seed.FARRIER_ACCESS),
        },
    )
    access = role.resolved_access()
    farrier_only = (
        access.get('farrier_portal') == LEVEL_FULL
        and all(level == LEVEL_HIDDEN for key, level in access.items() if key != 'farrier_portal')
    )
    return role if farrier_only and not role.is_system else None


def ensure_farrier_login(provider):
    """The provider's farrier-only login, made now if they have none.

    The login has no password (it is used only from the QR code) and the
    Farrier role. Returns the user, or None if no safe login can be given
    (a staff login is linked, or the "Farrier" role reaches more than the
    farrier page).
    """
    from django.contrib.auth import get_user_model
    from django.db import transaction
    from django.utils.text import slugify

    from organisations.roles import set_role

    User = get_user_model()
    with transaction.atomic():
        provider = ServiceProvider.objects.select_for_update().get(pk=provider.pk)
        if provider.user_id is not None:
            user = provider.user
            return user if user.is_active and is_provider_only(user) else None
        role = _farrier_role()
        if role is None:
            return None
        base = f"farrier-{slugify(provider.name)[:100] or provider.pk}"
        username, n = base, 1
        while User.objects.filter(username=username).exists():
            n += 1
            username = f"{base}-{n}"
        first, _, last = provider.name.partition(' ')
        user = User(
            username=username, email=provider.email or '',
            first_name=first[:150], last_name=last[:150],
        )
        user.set_unusable_password()
        user.save()
        set_role(user, role)
        provider.user = user
        provider.save(update_fields=['user', 'updated_at'])
    return user


# --- Queries, always scoped to one provider -------------------------------

def visits(provider):
    """This provider's visits, newest first."""
    return ProviderVisit.objects.filter(provider=provider)


def open_visit(provider):
    """This provider's open visit, or None."""
    return visits(provider).filter(status=ProviderVisit.Status.OPEN).first()


def earlier_open_visit(provider, today=None):
    """The open visit, when the farrier left it open on an earlier day.

    Only one with lines counts: an empty one becomes today's visit when
    the farrier adds a horse (``_get_or_open_visit``).
    """
    from django.utils import timezone

    visit = open_visit(provider)
    if visit is None or visit.date >= (today or timezone.localdate()):
        return None
    return visit if visit.farrier_visits.exists() else None


def get_visit(provider, pk):
    """One of this provider's visits, or 404 (also for another's id)."""
    return get_object_or_404(ProviderVisit, pk=pk, provider=provider)


def price_list(provider, active_only=True):
    """This provider's own prices, in display order."""
    items = ServiceItem.objects.for_provider(provider)
    if active_only:
        items = items.filter(is_active=True)
    return items.order_by('sort_order', 'name')


def get_price(provider, pk):
    """One of this provider's prices, or 404 (also for the yard's items)."""
    return get_object_or_404(ServiceItem, pk=pk, provider=provider)


# --- Today's visit: the horse list ----------------------------------------

DUE_WITHIN_DAYS = 14


def horse_rows(provider, *, search='', location_id=None, today=None):
    """Active horses for Today's visit, split into (due, others).

    Each horse carries its last farrier work (any farrier's, so the
    farrier sees the real history), its next due date, its current
    location, and this provider's line on the open visit, if any. Owners
    are never loaded (docs/FARRIER_PAGE_PLAN.md, section 8, rule 6).
    """
    from datetime import timedelta

    from django.db.models import OuterRef, Subquery
    from django.utils import timezone

    from core.models import Horse, Placement

    from .models import FarrierVisit

    today = today or timezone.localdate()
    visit = open_visit(provider)
    # History leaves out lines on visits not yet finished (this farrier's
    # or another's): a horse tapped a moment ago stays in its group, with
    # a tick, instead of jumping out of "Due now".
    latest = (
        FarrierVisit.objects.filter(horse=OuterRef('pk'))
        .exclude(provider_visit__status=ProviderVisit.Status.OPEN)
        .order_by('-date', '-pk')
    )
    placement = Placement.objects.filter(horse=OuterRef('pk'), end_date__isnull=True).order_by('-start_date')
    horses = (
        Horse.objects.filter(is_active=True)
        .annotate(
            last_date=Subquery(latest.values('date')[:1]),
            last_work=Subquery(latest.values('work_done')[:1]),
            next_due=Subquery(latest.values('next_due_date')[:1]),
            location_id=Subquery(placement.values('location_id')[:1]),
            location_name=Subquery(placement.values('location__name')[:1]),
        )
        .only('pk', 'name', 'photo_thumb', 'photo')
        .order_by('name')
    )
    # The stable beside the barn's name: the farrier finds the horse by it.
    from core.stables import annotate_stable
    horses = annotate_stable(horses)
    if search:
        horses = horses.filter(name__icontains=search.strip())
    if location_id:
        horses = horses.filter(location_id=location_id)
        # One barn on the screen: list it in the order you walk it, the
        # horses with no stable last. (Nothing changes for a field, where
        # no horse has a stable position.)
        from django.db.models import F
        horses = horses.order_by(F('stable_position').asc(nulls_last=True), 'name')

    lines = {}
    if visit is not None:
        lines = {line.horse_id: line for line in visit.farrier_visits.all()}
    jobs = {job.horse_id: job for job in todays_jobs(provider, today)}
    notes = {}
    for note in todays_notes(provider, today):
        notes.setdefault(note.horse_id, []).append(note)

    work_labels = dict(FarrierVisit.WorkType.choices)
    horizon = today + timedelta(days=DUE_WITHIN_DAYS)
    due, others = [], []
    for horse in horses:
        horse.last_work_label = work_labels.get(horse.last_work, '')
        horse.line = lines.get(horse.pk)
        if horse.next_due is not None:
            horse.days_overdue = (today - horse.next_due).days
        else:
            horse.days_overdue = None
        horse.job = jobs.get(horse.pk)
        horse.today_notes = notes.get(horse.pk, [])
        is_due = horse.next_due is not None and horse.next_due <= horizon
        (due if is_due or horse.job else others).append(horse)
    # The yard's list first (in name order), then the most overdue.
    due.sort(key=lambda h: (h.job is None, h.next_due or today, h.name))
    return due, others


SEARCH_LIMIT = 25


def today_rows(provider, *, search='', extra_pk=None, today=None):
    """Today's visit screen, kept short: ``(on_list, results)``.

    ``on_list`` is only the yard's list for today plus the horses this
    farrier has already added (to do first, then done, each by name).
    Every other horse is hidden until the farrier searches: ``results``
    holds the search hits that are not on the list. ``extra_pk`` adds one
    more horse to the results (a panel opened without script).
    """
    due, others = horse_rows(provider, today=today)
    rows = due + others
    on_list = sorted(
        (h for h in rows if h.job or h.line),
        key=lambda h: (h.line is not None, h.name.lower()),
    )
    shown = {h.pk for h in on_list}
    results = []
    search = (search or '').strip().lower()
    if search:
        results = [h for h in rows if h.pk not in shown and search in h.name.lower()][:SEARCH_LIMIT]
    if extra_pk and extra_pk not in shown and extra_pk not in {h.pk for h in results}:
        results += [h for h in rows if h.pk == extra_pk]
    return on_list, results


def work_choices(prices, horse):
    """The "Work done" tiles for one horse: ``(choices, cost)``.

    One tile per price on the farrier's list, then one per work type that
    no price covers, so every kind of work can always be picked. The tile
    that matches the horse's line (or the yard's request) is selected, and
    ``cost`` is the price to show in the Cost box.
    """
    from .models import FarrierVisit

    choices = [
        {'value': f'item:{i.pk}', 'label': i.name, 'price': i.price, 'work': i.farrier_work}
        for i in prices
    ]
    covered = {i.farrier_work for i in prices if i.farrier_work}
    choices += [
        {'value': f'work:{value}', 'label': label, 'price': None, 'work': value}
        for value, label in FarrierVisit.WorkType.choices if value not in covered
    ]
    line, job = getattr(horse, 'line', None), getattr(horse, 'job', None)
    selected = None
    if line is not None:
        selected = (
            next((c for c in choices if c['work'] == line.work_done and c['price'] == line.cost), None)
            or next((c for c in choices if c['work'] == line.work_done), None)
        )
    elif job is not None and job.work_needed:
        selected = next((c for c in choices if c['work'] == job.work_needed), None)
    for choice in choices:
        choice['selected'] = choice is selected
    if line is not None:
        cost = line.cost
    elif selected is not None and selected['price'] is not None:
        cost = selected['price']
    else:
        cost = ''
    return choices, cost


def todays_notes(provider, today=None):
    """Notes this provider left today (see FarrierNote), oldest first."""
    from django.utils import timezone

    from .models import FarrierNote

    return FarrierNote.objects.filter(provider=provider, date=today or timezone.localdate()).order_by('created_at')


def add_note(provider, user, horse, text):
    """Leave a note on ``horse`` with no work and no charge.

    It joins today's open visit if there is one, so the yard sees it with
    that visit; otherwise it stands alone on the horse's record.
    """
    from django.utils import timezone

    from .models import FarrierNote

    text = (text or '').strip()
    if not text:
        raise LineError("Write the note first.")
    if len(text) > NOTE_MAX:
        raise LineError(f"Keep the note under {NOTE_MAX} characters.")
    today = timezone.localdate()
    visit = open_visit(provider)
    if visit is not None and visit.date != today:
        # A visit left open on an earlier day: today's note is not part of
        # it. Finish visit picks the note up for today's visit.
        visit = None
    return FarrierNote.objects.create(
        horse=horse, provider=provider, provider_visit=visit,
        date=today, text=text, created_by=user,
    )


def todays_jobs(provider, today=None):
    """The yard's list for this provider on ``today`` (see FarrierJob)."""
    from django.utils import timezone

    from .models import FarrierJob

    return FarrierJob.objects.filter(provider=provider, date=today or timezone.localdate())


# --- Recording a line ------------------------------------------------------

class LineError(ValueError):
    """A line the farrier cannot save; the message says why."""


def _get_or_open_visit(provider, user):
    """This provider's open visit for today, made if there is none.

    Locks the provider row first, so two taps at once open one visit,
    not two (the database also allows only one open visit).

    A visit is one day's work. If the farrier did not tap Finish visit on
    an earlier day, that visit is still open. Today's work must not go on
    it: each line takes the visit's date, so the work was dated and billed
    on the earlier day, and a second line for the same horse replaced the
    first one. So the earlier visit is finished here first, and billed with
    its own date. One with no lines becomes today's visit.

    The visit returned has ``earlier_visit``: the visit that was finished
    on the way, or None.
    """
    from django.utils import timezone

    from billing.models import ServiceProvider

    ServiceProvider.objects.select_for_update().filter(pk=provider.pk).first()
    today = timezone.localdate()
    visit = open_visit(provider)
    earlier = None
    if visit is not None and visit.date < today:
        if visit.farrier_visits.exists():
            _finish(provider, visit)
            earlier, visit = visit, None
        else:
            visit.date = today
            visit.started_at = timezone.now()
            visit.save(update_fields=['date', 'started_at', 'updated_at'])
    if visit is None:
        visit = ProviderVisit.objects.create(provider=provider, created_by=user)
    visit.earlier_visit = earlier
    return visit


MAX_PRICE = '9999.99'
NOTE_MAX = 1000


def parse_price(value):
    """A price from a form, as Decimal to the penny, or LineError."""
    from decimal import Decimal, InvalidOperation

    try:
        price = Decimal(str(value).strip().lstrip('£')).quantize(Decimal('0.01'))
    except (InvalidOperation, TypeError, ValueError):
        raise LineError("Enter a price, for example 95 or 95.00.") from None
    if price < 0 or price > Decimal(MAX_PRICE):
        raise LineError("Enter a price between £0 and £9,999.99.")
    return price


def _line_values(provider, *, item=None, work_done=None, price=None, note=''):
    """Check a line's work, price and note: ``(work_done, price, notes)``.

    ``item`` is one of the provider's own active prices; without it,
    ``work_done`` and ``price`` are required ("Other"). A ``price`` with
    an item overrides the item's price for this horse only.
    """
    from .models import FarrierVisit

    if item is not None:
        if item.provider_id != provider.pk or not item.is_active:
            raise LineError("That price is not on your list.")
        work_done = item.farrier_work or work_done or FarrierVisit.WorkType.REMEDIAL
        if price in (None, ''):
            price = item.price
    if work_done not in dict(FarrierVisit.WorkType.choices):
        raise LineError("Choose the work done.")
    if price in (None, ''):
        raise LineError("Enter a price, for example 95 or 95.00.")
    price = parse_price(price)
    note = (note or '').strip()[:NOTE_MAX]
    # The price's name goes in the notes only when its work type does not
    # already say it (a custom price with no farrier work type).
    label = item.name if item is not None and not item.farrier_work else ''
    if label and (note == label or note.startswith(f'{label} · ')):
        label = ''  # The note was filled in from this line and already says it.
    notes = ' · '.join(part for part in (label, note) if part)
    return work_done, price, notes


def record_line(provider, user, horse, *, item=None, work_done=None, price=None, note=''):
    """Add or change this horse's line on the provider's open visit.

    One line per horse per visit: a second tap replaces the first. See
    ``_line_values`` for the price rules.

    No charge is made here. Charges are made when the farrier taps Finish
    visit (step 4), through ``sync_record_charge``.

    The line returned has ``earlier_visit``: a visit left open on an
    earlier day that was finished first (``_get_or_open_visit``), or None.
    """
    from django.db import transaction

    from .models import FarrierVisit

    if not horse.is_active:
        raise LineError("This horse has left the yard.")
    work_done, price, notes = _line_values(
        provider, item=item, work_done=work_done, price=price, note=note,
    )
    with transaction.atomic():
        visit = _get_or_open_visit(provider, user)
        line = visit.farrier_visits.select_for_update().filter(horse=horse).first()
        if line is None:
            line = FarrierVisit(horse=horse, provider_visit=visit, service_provider=provider)
        line.date = visit.date
        line.work_done = work_done
        line.cost = price
        line.notes = notes
        line.save()
    # A visit left open on an earlier day, finished on the way (or None).
    line.earlier_visit = visit.earlier_visit
    return line


def remove_line(provider, horse):
    """Take this horse off the provider's open visit. Returns True if removed.

    A visit that becomes empty stays open; the farrier can keep adding.
    """
    from django.db import transaction

    with transaction.atomic():
        visit = open_visit(provider)
        if visit is None:
            return False
        line = visit.farrier_visits.select_for_update().filter(horse=horse).first()
        if line is None:
            return False
        if line.extra_charge_id is not None:
            raise LineError("This line is already billed. Ask the yard to change it.")
        line.delete()
        return True


# --- Finish visit ----------------------------------------------------------

class FinishedLine:
    """One line of a finished visit, as the farrier and the yard see it."""

    def __init__(self, record, status):
        self.record = record
        self.horse = record.horse
        self.work = record.get_work_done_display()
        self.cost = record.cost
        self.next_due = record.next_due_date
        self.note = record.notes
        # 'created' or 'updated': on the owner's next invoice. 'no_owner':
        # kept, not billed. 'invoiced': already on an invoice (unchanged).
        self.status = status
        charge = record.extra_charge
        self.billed_to = charge.owner if charge is not None else None

    @property
    def billed(self):
        """True when the line has a charge on an owner's account."""
        return self.record.extra_charge_id is not None


def finish_visit(provider, user):
    """Close the provider's open visit and bill every line.

    Each line goes through ``sync_record_charge`` (the one billing path,
    docs/FARRIER_PAGE_PLAN.md, section 8, rule 1): a charge for the
    horse's current owner, split between co-owners when the invoice is
    made. A horse with no owner keeps its record and is not billed.

    Runs once: the provider row is locked, and a second tap finds no open
    visit and returns None. After the transaction commits, the farrier
    and the yard each get a summary email.

    Returns ``(visit, lines)`` or None when there is nothing to finish.
    """
    from django.db import transaction

    from billing.models import ServiceProvider

    with transaction.atomic():
        ServiceProvider.objects.select_for_update().filter(pk=provider.pk).first()
        visit = open_visit(provider)
        if visit is None:
            return None
        lines = _finish(provider, visit)
    return visit, lines


def _finish(provider, visit):
    """Bill every line of the open ``visit`` and close it. Returns the lines.

    Call it in a transaction with the provider row locked. The summary
    emails go after the commit.
    """
    from django.db import transaction
    from django.utils import timezone

    from .models import FarrierNote
    from .views import sync_record_charge

    records = list(
        visit.farrier_visits.select_for_update()
        .select_related('horse').order_by('horse__name')
    )
    if not records:
        raise LineError("Add at least one horse before you finish.")
    lines = []
    for record in records:
        status = sync_record_charge(record)
        record.refresh_from_db()
        lines.append(FinishedLine(record, status))
    visit.status = ProviderVisit.Status.FINISHED
    visit.finished_at = timezone.now()
    visit.save(update_fields=['status', 'finished_at', 'updated_at'])
    # Notes left that day before the visit opened go with it, so the yard
    # sees them on the visit page.
    FarrierNote.objects.filter(
        provider=provider, date=visit.date, provider_visit__isnull=True,
    ).update(provider_visit=visit)
    transaction.on_commit(lambda: send_visit_emails(visit.pk))
    return lines


def finished_lines(visit):
    """The lines of a finished visit, rebuilt for the done screen."""
    lines = []
    for record in visit.farrier_visits.select_related('horse', 'extra_charge__owner').order_by('horse__name'):
        status = 'created' if record.extra_charge_id else ('no_owner' if record.cost > 0 else None)
        lines.append(FinishedLine(record, status))
    return lines


def farrier_email_address(provider):
    """Where the farrier's summary goes: the provider's email, else the login's."""
    if provider.email:
        return provider.email
    user = provider.user
    return getattr(user, 'email', '') or ''


def send_visit_emails(visit_pk):
    """Email the visit summary to the farrier and to the yard.

    A failed email never undoes the visit: the charges are already made.
    Returns ``(farrier_sent, yard_sent)``.
    """
    from notifications.emails import send_farrier_visit_summary, send_yard_visit_summary

    visit = ProviderVisit.objects.select_related('provider__user').get(pk=visit_pk)
    lines = finished_lines(visit)
    return (
        send_farrier_visit_summary(visit, lines, farrier_email_address(visit.provider)),
        send_yard_visit_summary(visit, lines),
    )


# --- Same-day changes to a finished visit ---------------------------------

def can_change_finished(visit, today=None):
    """True while the farrier may still change a finished visit.

    Same day only, and only until the yard has checked the visit
    (docs/FARRIER_PAGE_PLAN.md, section 5, screen 4) or paid for it: the
    payment is one yard cost for the visits of the month, and a changed
    line would no longer add up to it (farrier_yard.record_payment). Each
    line is also refused once its charge is on a live invoice.
    """
    from django.utils import timezone

    today = today or timezone.localdate()
    return (
        not visit.is_open
        and visit.date == today
        and visit.checked_at is None
        and visit.paid_on is None
    )


def get_finished_line(provider, visit_pk, line_pk):
    """A line on one of this provider's visits, or 404."""
    from .models import FarrierVisit

    visit = get_visit(provider, visit_pk)
    line = get_object_or_404(
        FarrierVisit.objects.select_related('horse', 'extra_charge'), pk=line_pk, provider_visit=visit,
    )
    return visit, line


def _guard_finished_change(visit, line):
    if not can_change_finished(visit):
        raise LineError("This visit can no longer be changed here. Ask the yard.")
    if line.extra_charge is not None and line.extra_charge.on_live_invoice:
        raise LineError("This line is already on an invoice. Ask the yard to change it.")


def change_finished_line(provider, visit, line, *, item=None, work_done=None, price=None, note=''):
    """Change one line of a finished visit, and its charge, on the same day.

    The charge follows through ``sync_record_charge``: a new amount and
    description, a charge made if the line was free before, or the charge
    removed if the price is now £0.
    """
    from django.db import transaction

    from .views import sync_record_charge

    _guard_finished_change(visit, line)
    work_done, price, notes = _line_values(
        provider, item=item, work_done=work_done, price=price, note=note,
    )
    with transaction.atomic():
        line.work_done = work_done
        line.cost = price
        line.notes = notes
        line.save()
        status = sync_record_charge(line)
    return status


def remove_finished_line(provider, visit, line):
    """Take one line off a finished visit on the same day, with its charge."""
    from django.db import transaction

    from .views import sync_record_charge

    _guard_finished_change(visit, line)
    with transaction.atomic():
        line.cost = 0
        line.save(update_fields=['cost'])
        sync_record_charge(line)
        line.delete()


# --- My prices -------------------------------------------------------------

def save_price(provider, *, name, work_done, price, item=None):
    """Add a price to the provider's list, or change one of theirs."""
    from django.db.models import Max

    from .models import FarrierVisit

    name = (name or '').strip()
    if not name:
        raise LineError("Enter a name, for example Full set.")
    if len(name) > 120:
        raise LineError("Use 120 characters or fewer for the name.")
    if work_done and work_done not in dict(FarrierVisit.WorkType.choices):
        raise LineError("Choose a work type from the list.")
    price = parse_price(price)
    clash = price_list(provider, active_only=False).filter(name__iexact=name)
    if item is not None:
        clash = clash.exclude(pk=item.pk)
    if clash.exists():
        raise LineError("You already have a price with this name.")
    if item is None:
        top = price_list(provider, active_only=False).aggregate(top=Max('sort_order'))['top']
        item = ServiceItem(
            provider=provider,
            category=ServiceItem.Category.FARRIER,
            sort_order=(top or 0) + 1,
        )
    elif item.provider_id != provider.pk:
        raise LineError("That price is not on your list.")
    item.name = name
    item.farrier_work = work_done or ''
    item.price = price
    item.save()
    return item
