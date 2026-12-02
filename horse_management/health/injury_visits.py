"""A vet visit is for an injury or a condition
(docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.9).

``VetVisit.condition`` joins a visit to one condition of the same horse.
An injury can have many visits: the first one, and each recheck. The
injury pop-out lists them (``health.injury_photos.detail_context``).

A visit gets its condition in four places:

- the injury form makes the visit of the injury, and can join a visit
  that was recorded before the injury (``health.injury``);
- the vet visit form has a box for it, when the horse has a condition
  (``health.forms.VetVisitForm``);
- "Add a vet visit" in the injury pop-out opens that form with the
  injury chosen;
- "Join" in the injury pop-out, here, for a visit that is recorded and
  not joined.

To take a visit out of an injury, edit the visit and choose "Not for an
injury or condition".
"""

from datetime import timedelta

from django.db.models import Case, IntegerField, Value, When
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.permissions import feature_required
from core.views._popup import is_popup_request

from .models import MedicalCondition, VetVisit

# The injury form offers the visits of this many days that are not
# joined. A person records the vet visit, and then the injury, on the same
# day or some days later.
JOIN_WINDOW_DAYS = 30
# The pop-out offers this many visits at most.
LOOSE_LIMIT = 5


def reason_for(condition):
    """The reason of a vet visit for this condition: "Tendon strain (near fore)"."""
    where = f" ({condition.get_body_part_display().lower()})" if condition.body_part else ''
    return f"{condition.name}{where}"[:500]


def condition_label(condition):
    """One line for the box on the vet visit form: "Cut on the knee (injury, since 27 Nov 2026)"."""
    facts = []
    if condition.kind != MedicalCondition.Kind.OTHER:
        facts.append(condition.get_kind_display().lower())
    if condition.status == MedicalCondition.Status.RESOLVED:
        facts.append('resolved')
    elif condition.diagnosed_date:
        facts.append(f"since {condition.diagnosed_date.day} {condition.diagnosed_date:%b %Y}")
    return f"{condition.name} ({', '.join(facts)})" if facts else condition.name


def conditions_of(horse_id):
    """The conditions a vet visit of this horse can be for: open ones first, then newest first."""
    if not horse_id:
        return MedicalCondition.objects.none()
    resolved_last = Case(
        When(status=MedicalCondition.Status.RESOLVED, then=Value(1)), default=Value(0), output_field=IntegerField(),
    )
    return MedicalCondition.objects.filter(horse_id=horse_id).order_by(resolved_last, '-diagnosed_date', '-pk')


def loose_visits(horse_id, since):
    """The vet visits of a horse from ``since`` that are joined to no condition, newest first."""
    return VetVisit.objects.filter(
        horse_id=horse_id, condition__isnull=True, date__gte=since,
    ).select_related('vet').order_by('-date', '-pk')


def recent_loose_visits(horse_id):
    """What the injury form offers: the visits of the last JOIN_WINDOW_DAYS days."""
    return loose_visits(horse_id, timezone.localdate() - timedelta(days=JOIN_WINDOW_DAYS))


def visit_label(visit):
    """One line for a visit in a list of choices: "Wed 2 Dec 2026 · Lame near fore · Downland Vets"."""
    parts = [f"{visit.date:%a} {visit.date.day} {visit.date:%b %Y}", visit.reason]
    if visit.vet:
        parts.append(visit.vet.name)
    return ' · '.join(parts)


def visits_context(condition, can_change):
    """What the injury pop-out shows about vet visits."""
    from .visit_photos import with_photos

    return {
        # Each visit with its photos: the row says how many (plan 9.13).
        'visits': with_photos(condition.vet_visits.select_related('vet').order_by('date', 'pk')),
        # A visit that is recorded and not joined, from the date of the injury.
        'loose_visits': list(loose_visits(condition.horse_id, condition.start_date)[:LOOSE_LIMIT]) if can_change else [],
        'visit_reason': reason_for(condition),
    }


@require_POST
@feature_required('health')
def injury_visit_join(request, pk):
    """Join one recorded vet visit of the horse to this injury or condition."""
    from .injury_photos import CHANGED_TRIGGER, detail_context

    condition = get_object_or_404(MedicalCondition.objects.select_related('horse'), pk=pk)
    visit_id = request.POST.get('visit', '')
    # Only a visit of the same horse that is joined to nothing: a second
    # tap, or a visit that another person joined in the meantime, changes nothing.
    joined = VetVisit.objects.filter(
        pk=visit_id if visit_id.isdigit() else None, horse_id=condition.horse_id, condition__isnull=True,
    ).update(condition=condition)
    note = 'Vet visit joined.' if joined else 'That vet visit is not there to join. Nothing changed.'
    if is_popup_request(request):
        html = render_to_string(
            'health/partials/injury_detail.html', detail_context(request, condition, saved_note=note), request=request,
        )
        return HttpResponse(html, headers={'HX-Trigger': CHANGED_TRIGGER})
    from django.contrib import messages

    (messages.success if joined else messages.warning)(request, note)
    return redirect('injury_detail', pk=condition.pk)
