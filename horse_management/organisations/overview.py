"""The platform's view of each yard: the Django admin, Organisations.

Platform staff (an active superuser) track each yard here: its people,
its data, its use and its set-up. The numbers are counts and dates only,
read in all yards (``all_organisations()``, the reviewed way to read every
yard). A yard's own people never see this page.

- ``numbers()``: a few numbers for each yard, for the list of yards.
- ``yard_overview(yard)``: the detail of one yard, for its page.
"""

from collections import defaultdict
from datetime import timedelta

# "Used lately": a sign-in, or an invoice made, in this many days.
RECENT_DAYS = 30


def numbers():
    """{yard id: numbers} for every yard. 4 queries, whatever the number of
    yards. Keys: people (active people), with_role, recent_sign_ins (people
    who signed in in the last RECENT_DAYS days), last_sign_in, horses
    (active horses), owners (not archived), recent_invoices."""
    from django.db.models import Count, Max, Q
    from django.utils import timezone

    from core.models import Horse, Owner
    from invoicing.models import Invoice

    from .context import all_organisations
    from .models import Membership

    since = timezone.now() - timedelta(days=RECENT_DAYS)
    result = defaultdict(lambda: {
        'people': 0, 'with_role': 0, 'recent_sign_ins': 0, 'last_sign_in': None,
        'horses': 0, 'owners': 0, 'recent_invoices': 0,
    })
    with all_organisations():
        people = (
            Membership.objects.filter(user__is_active=True)
            .values('organisation_id').order_by()
            .annotate(
                people=Count('pk'),
                with_role=Count('pk', filter=Q(role__isnull=False)),
                recent_sign_ins=Count('pk', filter=Q(user__last_login__gte=since)),
                last_sign_in=Max('user__last_login'),
            )
        )
        for row in people:
            result[row.pop('organisation_id')].update(row)
        counts = (
            ('horses', Horse.objects.filter(is_active=True)),
            ('owners', Owner.objects.filter(is_archived=False)),
            ('recent_invoices', Invoice.objects.filter(created_at__gte=since)),
        )
        for key, queryset in counts:
            for row in queryset.values('organisation_id').order_by().annotate(n=Count('pk')):
                result[row['organisation_id']][key] = row['n']
    return result


def yard_overview(organisation):
    """The detail of one yard, for its page in the Django admin."""
    from django.db.models import F
    from django.utils import timezone

    from core.models import AuditEvent, FailedTask
    from core.setup_checklist import yard_steps

    from .context import organisation_context
    from .models import Membership

    with organisation_context(organisation):
        steps = yard_steps(organisation)
        events = list(
            AuditEvent.objects.filter(organisation_id=organisation.pk)
            .order_by('-created_at')[:10]
        )
        open_failures = FailedTask.objects.filter(
            organisation_id=organisation.pk, resolved_at__isnull=True,
        ).count()
    people = []
    for membership in (
        Membership.objects.filter(organisation_id=organisation.pk)
        .select_related('user', 'role')
        # The Administrators first; a person with no role last.
        .order_by(F('role__is_system').desc(nulls_last=True), 'user__first_name', 'user__last_name', 'user__email')
    ):
        user = membership.user
        if not user.is_active:
            state = 'Inactive'
        elif user.last_login is None:
            state = 'Invited, has not signed in yet'
        else:
            state = ''
        people.append({
            'name': user.get_full_name() or user.username,
            'email': user.email,
            'role': membership.role.name if membership.role else 'No role',
            'last_sign_in': user.last_login,
            'state': state,
        })
    age = (timezone.now() - organisation.created_at).days
    return {
        'yard': organisation,
        'numbers': numbers()[organisation.pk],
        'recent_days': RECENT_DAYS,
        'age_days': age,
        'steps': steps,
        'steps_done': sum(1 for step in steps if step['done']),
        'people': people,
        'invited': sum(1 for person in people if person['state'].startswith('Invited')),
        'events': events,
        'open_failures': open_failures,
    }
