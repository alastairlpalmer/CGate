"""C5: messages from the Contact page are deleted after MARKETING_ENQUIRY_RETENTION_DAYS."""

from datetime import timedelta

from django.conf import settings
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import ContactMessage
from .tasks import delete_old_enquiries


def enquiry(days_old, name='Sam'):
    message = ContactMessage.objects.create(name=name, email='sam@example.com')
    # created_at is auto_now_add, so the age is set after the save.
    ContactMessage.objects.filter(pk=message.pk).update(created_at=timezone.now() - timedelta(days=days_old))
    return message


@override_settings(MARKETING_ENQUIRY_RETENTION_DAYS=730)
class DeleteOldEnquiriesTests(TestCase):

    def test_old_enquiries_go_and_recent_ones_stay(self):
        old = enquiry(731, 'Old')
        recent = enquiry(10, 'Recent')
        edge = enquiry(729, 'Nearly two years')
        self.assertEqual(delete_old_enquiries(), 'Deleted 1 enquiries older than 730 days.')
        self.assertFalse(ContactMessage.objects.filter(pk=old.pk).exists())
        self.assertEqual(ContactMessage.objects.filter(pk__in=[recent.pk, edge.pk]).count(), 2)

    def test_handled_or_not_makes_no_difference(self):
        done = enquiry(800)
        ContactMessage.objects.filter(pk=done.pk).update(handled=True)
        enquiry(800)
        delete_old_enquiries()
        self.assertFalse(ContactMessage.objects.exists())

    @override_settings(MARKETING_ENQUIRY_RETENTION_DAYS=30)
    def test_the_period_is_a_setting(self):
        enquiry(31)
        keep = enquiry(29)
        delete_old_enquiries()
        self.assertEqual(list(ContactMessage.objects.values_list('pk', flat=True)), [keep.pk])

    def test_nothing_to_delete(self):
        self.assertEqual(delete_old_enquiries(), 'Deleted 0 enquiries older than 730 days.')

    def test_the_weekly_job(self):
        entry = settings.CELERY_BEAT_SCHEDULE['delete-old-enquiries']
        self.assertEqual(entry['task'], 'marketing.tasks.delete_old_enquiries')
        self.assertEqual(entry['schedule'].day_of_week, {0})  # Sunday

    def test_a_scheduled_run_finishes(self):
        """Run as beat runs it (a task id, so core/jobs.py claims the day)."""
        from core.models import ScheduledRun

        enquiry(731)
        delete_old_enquiries.apply(task_id='enquiries-1').get()
        run = ScheduledRun.objects.get(task_name='marketing.tasks.delete_old_enquiries')
        self.assertEqual(run.status, ScheduledRun.Status.SUCCESS)
        self.assertEqual(run.result, 'Deleted 1 enquiries older than 730 days.')
