"""Scheduled jobs for the public site (horse_management/settings.py, CELERY_BEAT_SCHEDULE)."""

import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def delete_old_enquiries():
    """Delete Contact page messages older than MARKETING_ENQUIRY_RETENTION_DAYS.

    The privacy policy says how long a message is kept, and
    docs/DATA_RETENTION.md has the same rule. A copy that was emailed to
    the team is not in reach: the team deletes it by hand.
    """
    from .models import ContactMessage

    days = settings.MARKETING_ENQUIRY_RETENTION_DAYS
    deleted, _ = ContactMessage.objects.filter(created_at__lt=timezone.now() - timedelta(days=days)).delete()
    logger.info('Enquiries: deleted %s older than %s days', deleted, days)
    # A string, not a dict: core.jobs.finish_scheduled_run looks the
    # result up in a set, and a dict cannot be looked up.
    return f'Deleted {deleted} enquiries older than {days} days.'
