"""Template tags for charge requests (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C2)."""

from django import template

register = template.Library()


@register.simple_tag
def to_approve_count():
    """How many things wait on the To approve tab: charge requests, and
    finished farrier visits that nobody has checked."""
    from billing.models import ChargeRequest
    from health import farrier_yard

    return (
        ChargeRequest.objects.filter(status=ChargeRequest.Status.WAITING).count()
        + farrier_yard.visits_needing_attention().count()
    )
