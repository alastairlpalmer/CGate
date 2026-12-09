"""Scheduled jobs of owner updates (settings.CELERY_BEAT_SCHEDULE).
Each does nothing while OWNER_UPDATES_ENABLED is off."""

import logging

from celery import shared_task
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def draft_weekly_owner_updates():
    """Friday morning: a draft for each horse on the yard. Nothing is sent:
    the yard reads them on Ready to send, adds its word, and sends."""
    if not settings.OWNER_UPDATES_ENABLED:
        return 0
    from .drafting import draft_weekly
    made = draft_weekly()
    logger.info('Owner updates: %s weekly drafts made', made)
    return made


@shared_task
def send_queued_owner_updates():
    """Send the updates that waited for the end of quiet hours, all in one
    go, so each owner gets one email. Each keeps the person who sent it."""
    if not settings.OWNER_UPDATES_ENABLED:
        return 0
    from .models import OwnerUpdate
    from .sending import send

    due = list(OwnerUpdate.objects.filter(status=OwnerUpdate.Status.QUEUED, send_after__lte=timezone.now())
               .select_related('horse', 'sent_by', 'race_entry'))
    return len(send(due).sent) if due else 0
