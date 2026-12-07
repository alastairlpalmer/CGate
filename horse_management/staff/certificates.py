"""Which certificates need renewal (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1).

A renewed certificate is often added as a new one, and the old one stays
on the person's page. So only the newest of each certificate counts: the
same person, type and name (Certificate.renewal_key).
"""

from __future__ import annotations

from datetime import date

from django.utils import timezone

# Worst first: the state a person's row shows.
STATE_ORDER = {'expired': 0, 'due': 1, 'valid': 2, 'no_expiry': 3}


def _sort_key(cert):
    return (cert.expiry_date or date.max, cert.pk or 0)


def latest(certificates):
    """The newest of each certificate, in the order they came."""
    best = {}
    for cert in certificates:
        current = best.get(cert.renewal_key)
        if current is None or _sort_key(cert) > _sort_key(current):
            best[cert.renewal_key] = cert
    return [cert for cert in certificates if best.get(cert.renewal_key) is cert]


def needing_renewal(today=None):
    """The newest certificates of current staff that expired, or expire
    within DUE_DAYS, soonest first."""
    from .models import Certificate

    today = today or timezone.localdate()
    certificates = list(Certificate.objects.filter(staff__is_active=True).select_related('staff'))
    return sorted(
        (cert for cert in latest(certificates) if cert.state(today) in ('expired', 'due')),
        key=_sort_key,
    )


def worst_state(certificates, today=None):
    """The state a person's row shows: the worst of their newest
    certificates, or '' with no certificates."""
    today = today or timezone.localdate()
    states = [cert.state(today) for cert in latest(list(certificates))]
    return min(states, key=STATE_ORDER.__getitem__) if states else ''
