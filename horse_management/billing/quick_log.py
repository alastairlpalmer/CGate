"""The Quick log card: the services a person logs most, one tap each
(docs/DOOR_TAG_QR_PLAN.md, section 5).

A scan of a door tag's QR code opens the horse's page with ``?scan=1``.
The card on top shows up to 6 services of the yard's price list. A tap
opens the charge pop-up with the horse and the service filled in
(``?horse=&service=``), so one more tap on Save logs it.
"""

from __future__ import annotations

from collections import Counter
from datetime import timedelta

from django.utils import timezone

from .models import ChargeRequest, ExtraCharge, ServiceItem

MOST = 6
DAYS = 90
# Billing-only services. A vaccination, a farrier visit, worming, an egg
# count and a vet visit have their own record forms, which also keep the
# health history and the next due date (ExtraChargeForm's help text).
CATEGORIES = (ServiceItem.Category.OTHER, ServiceItem.Category.TRANSPORT)


def services(most=MOST):
    """The yard's billing-only services, the most used in the last 90 days
    first, then in the order of the price list."""
    items = list(ServiceItem.objects.yard().filter(is_active=True, category__in=CATEGORIES)
                 .order_by('sort_order', 'name'))
    if len(items) <= 1:
        return items
    since = timezone.localdate() - timedelta(days=DAYS)
    # A charge keeps the service's name as its description (ExtraChargeForm,
    # service_fill); a request keeps the service itself.
    names = Counter(
        ExtraCharge.objects.filter(date__gte=since).values_list('description', flat=True)
    )
    picked = Counter(
        ChargeRequest.objects.filter(date__gte=since, service_item__isnull=False)
        .values_list('service_item_id', flat=True)
    )
    order = {item.pk: i for i, item in enumerate(items)}
    items.sort(key=lambda item: (-(names[item.name] + picked[item.pk]), order[item.pk]))
    return items[:most]


def initial_for(request):
    """The form's first values for ``?service=<id>``: the service, its name,
    its type and its price. Empty for no service or an unknown one."""
    service_id = request.GET.get('service', '')
    if not service_id.isdigit():
        return {}
    item = ServiceItem.objects.yard().filter(is_active=True, pk=service_id).first()
    if item is None:
        return {}
    return {
        'service_item': str(item.pk),
        'description': item.name,
        'charge_type': item.charge_type,
        'amount': item.price,
    }
