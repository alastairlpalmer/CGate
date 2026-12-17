"""Retries, the failed-task record, once-a-day scheduled tasks and the
health check. docs/LAUNCH_READINESS_PLAN.md, P1 work package 7."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from unittest import mock

from celery.exceptions import Retry
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core import jobs
from core.models import BusinessSettings, Document, FailedTask, Owner, ScheduledRun
from core.roles_testutils import make_admin, make_user_with_access
from core.tasks import purge_soft_deleted
from invoicing.models import Invoice
from invoicing.tasks import claim_invoice_for_sending, send_invoice_email_task
from notifications.tasks import check_invoice_status, send_document_expiry_reminders
from organisations.background import HEADER
from organisations.models import DEFAULT_ORGANISATION_ID
from owner_updates.tasks import send_queued_owner_updates

CHECK_STATUS = 'notifications.tasks.check_invoice_status'
SEND_QUEUED = 'owner_updates.tasks.send_queued_owner_updates'
# The header of a yard's copy of a scheduled task (organisations/background.py).
YARD_1 = {HEADER: DEFAULT_ORGANISATION_ID}


class ScheduledOnceADayTests(TestCase):
    def test_second_copy_the_same_day_does_nothing(self):
        first = check_invoice_status.apply(headers=YARD_1)
        second = check_invoice_status.apply(headers=YARD_1)
        self.assertTrue(first.result.startswith('Updated'))
        self.assertEqual(second.result, jobs.ALREADY_RAN)
        run = ScheduledRun.objects.get(task_name=CHECK_STATUS)
        self.assertEqual(run.status, ScheduledRun.Status.SUCCESS)
        self.assertEqual(run.run_key, timezone.localdate().isoformat())

    def test_the_same_message_redelivered_runs_again(self):
        # A worker died mid-task; the broker hands the same id back.
        self.assertIsNotNone(jobs.claim_scheduled_run(CHECK_STATUS, 'id-1'))
        self.assertIsNotNone(jobs.claim_scheduled_run(CHECK_STATUS, 'id-1'))
        self.assertIsNone(jobs.claim_scheduled_run(CHECK_STATUS, 'id-2'))

    def test_plain_call_takes_no_claim(self):
        check_invoice_status()
        check_invoice_status()
        self.assertFalse(ScheduledRun.objects.exists())

    def test_a_failed_run_can_run_again_the_same_day(self):
        with mock.patch('notifications.tasks.Invoice.objects.filter', side_effect=ValueError('boom')):
            check_invoice_status.apply(headers=YARD_1, throw=False)
        run = ScheduledRun.objects.get(task_name=CHECK_STATUS)
        self.assertEqual(run.status, ScheduledRun.Status.FAILED)
        failure = FailedTask.objects.get(task_name=CHECK_STATUS)
        self.assertIn('ValueError: boom', failure.error)
        self.assertEqual(failure.retries, 0)  # A bug: not retried.

        again = check_invoice_status.apply(headers=YARD_1)
        self.assertTrue(again.result.startswith('Updated'))
        run.refresh_from_db()
        self.assertEqual(run.status, ScheduledRun.Status.SUCCESS)

    @override_settings(CRON_HEARTBEAT_URL='https://hc.example/ping/{task}')
    def test_heartbeat_ping_after_success(self):
        with mock.patch('requests.get') as get:
            check_invoice_status.apply(headers=YARD_1)
        get.assert_called_once_with('https://hc.example/ping/check_invoice_status', timeout=5)

    @override_settings(CRON_HEARTBEAT_URL='https://hc.example/ping/{task}')
    def test_no_heartbeat_when_the_task_did_nothing(self):
        from core.jobs import finish_scheduled_run

        run = ScheduledRun.objects.create(task_name='core.tasks.run_nightly_backup', run_key='k', task_id='x')
        with mock.patch('requests.get') as get:
            finish_scheduled_run(run, 'disabled')
        get.assert_not_called()
        self.assertEqual(run.status, ScheduledRun.Status.SUCCESS)

    @override_settings(CRON_HEARTBEAT_URL='https://hc.example/ping/{task}')
    def test_a_task_that_returns_a_dict_succeeds_and_pings(self):
        # purge_soft_deleted and apply_data_retention return counts in a dict.
        # A dict cannot be looked up in a set: the check of the result must
        # not turn a finished run into a failed one.
        with mock.patch('requests.get') as get:
            result = purge_soft_deleted.apply()
        self.assertEqual(result.state, 'SUCCESS')
        self.assertIsInstance(result.result, dict)
        run = ScheduledRun.objects.get(task_name='core.tasks.purge_soft_deleted')
        self.assertEqual(run.status, ScheduledRun.Status.SUCCESS)
        self.assertFalse(FailedTask.objects.exists())
        get.assert_called_once_with('https://hc.example/ping/purge_soft_deleted', timeout=5)


def at(hour, minute):
    """Set the clock to this local time on 9 December 2026."""
    moment = timezone.make_aware(datetime(2026, 12, 9, hour, minute))
    return mock.patch('django.utils.timezone.now', return_value=moment)


@override_settings(OWNER_UPDATES_ENABLED=True)
class ScheduledEveryQuarterHourTests(TestCase):
    """Beat runs send_queued_owner_updates every 15 minutes. With one claim
    a day, the 00:00 run took the day, and an update held until quiet hours
    ended (07:00) was never sent. The task returns 0 when it ran and found
    nothing due, and ALREADY_RAN when it was skipped."""

    def run_keys(self):
        return sorted(ScheduledRun.objects.filter(task_name=SEND_QUEUED).values_list('run_key', flat=True))

    def test_runs_15_minutes_apart_both_do_work(self):
        with at(7, 0):
            first = send_queued_owner_updates.apply(headers=YARD_1)
        with at(7, 15):
            second = send_queued_owner_updates.apply(headers=YARD_1)
        self.assertEqual((first.result, second.result), (0, 0))
        self.assertEqual(self.run_keys(), ['2026-12-09T07:00', '2026-12-09T07:15'])

    def test_two_copies_in_the_same_quarter_hour_run_once(self):
        with at(7, 15):
            first = send_queued_owner_updates.apply(headers=YARD_1)
        with at(7, 29):
            second = send_queued_owner_updates.apply(headers=YARD_1)
        self.assertEqual(first.result, 0)
        self.assertEqual(second.result, jobs.ALREADY_RAN)
        self.assertEqual(self.run_keys(), ['2026-12-09T07:15'])

    def test_other_tasks_keep_their_period(self):
        with at(7, 15):
            self.assertEqual(jobs._run_key(SEND_QUEUED), '2026-12-09T07:15')
            self.assertEqual(jobs._run_key('notifications.tasks.send_push_summaries'), '2026-12-09T07')
            self.assertEqual(jobs._run_key(CHECK_STATUS), '2026-12-09')

    def test_each_quarter_hourly_task_runs_on_the_quarter_hours(self):
        # A run between the quarter hours would share a claim with the run
        # before it, and do nothing.
        from django.conf import settings
        schedules = {entry['task']: entry['schedule'] for entry in settings.CELERY_BEAT_SCHEDULE.values()}
        self.assertIn(SEND_QUEUED, settings.QUARTER_HOURLY_SCHEDULED_TASKS)
        for name in settings.QUARTER_HOURLY_SCHEDULED_TASKS:
            self.assertIn(name, schedules)
            self.assertEqual(schedules[name].minute, {0, 15, 30, 45}, name)

    def test_a_weekly_run_still_shows_after_a_week_of_quarter_hours(self):
        # last_runs() feeds the health check and the Background tasks page.
        weekly = 'owner_updates.tasks.draft_weekly_owner_updates'
        week_ago = timezone.now() - timedelta(days=7)
        ScheduledRun.objects.create(task_name=weekly, run_key='2026-12-04', task_id='w',
                                    status=ScheduledRun.Status.FAILED, started_at=week_ago)
        ScheduledRun.objects.bulk_create(
            ScheduledRun(task_name=SEND_QUEUED, run_key=f'q{n}', task_id=f'q{n}',
                         status=ScheduledRun.Status.SUCCESS, started_at=week_ago + timedelta(minutes=15 * n))
            for n in range(1, 7 * 96)
        )
        latest = jobs.last_runs()
        self.assertEqual(latest[weekly].task_id, 'w')
        self.assertEqual(latest[SEND_QUEUED].task_id, f'q{7 * 96 - 1}')


class RetryTests(TestCase):
    """Eager mode does not run a retry, so each try is driven with
    ``apply(retries=n)``, which is what the worker does on redelivery."""

    def test_connection_error_asks_for_a_retry(self):
        with mock.patch('notifications.tasks.Invoice.objects.filter',
                        side_effect=ConnectionRefusedError('database went away')):
            with self.assertRaises(Retry):
                check_invoice_status.apply(headers=YARD_1, task_id='try-1')
        self.assertFalse(FailedTask.objects.exists())
        # The retry keeps the day's claim and succeeds.
        retry = check_invoice_status.apply(headers=YARD_1, task_id='try-1', retries=1)
        self.assertTrue(retry.result.startswith('Updated'))

    def test_last_try_failing_is_recorded(self):
        with mock.patch('notifications.tasks.Invoice.objects.filter',
                        side_effect=ConnectionRefusedError('down')):
            result = check_invoice_status.apply(headers=YARD_1, retries=3, throw=False)
        self.assertEqual(result.state, 'FAILURE')
        failure = FailedTask.objects.get()
        self.assertEqual(failure.retries, 3)
        self.assertIn('down', failure.error)


class InvoiceSendRetryTests(TestCase):
    def setUp(self):
        BusinessSettings.get_settings()
        self.owner = Owner.objects.create(name='Retry Owner', email='retry@example.com')
        self.invoice = Invoice.objects.create(
            owner=self.owner, invoice_number='RTY-1', period_start=date(2026, 3, 1),
            period_end=date(2026, 3, 31), subtotal=Decimal('10'), total=Decimal('10'),
        )
        self.assertTrue(claim_invoice_for_sending(self.invoice.pk))

    def test_worker_tries_again_after_a_failed_send(self):
        with mock.patch('notifications.emails.send_invoice_email', return_value=False):
            with self.assertRaises(Retry):
                send_invoice_email_task.apply(args=[self.invoice.pk])
        self.invoice.refresh_from_db()
        self.assertIsNotNone(self.invoice.send_queued_at)  # Still claimed.
        self.assertEqual(self.invoice.send_error, '')
        with mock.patch('notifications.emails.send_invoice_email', return_value=True):
            send_invoice_email_task.apply(args=[self.invoice.pk], retries=1)
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.Status.SENT)

    def test_worker_gives_up_and_keeps_the_invoice_in_drafts(self):
        with mock.patch('notifications.emails.send_invoice_email', return_value=False):
            result = send_invoice_email_task.apply(args=[self.invoice.pk], retries=3)
        self.assertEqual(result.result, 'failed')
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.Status.DRAFT)
        self.assertIsNone(self.invoice.send_queued_at)
        self.assertIn('Sending failed', self.invoice.send_error)

    def test_plain_call_tries_once(self):
        with mock.patch('notifications.emails.send_invoice_email', return_value=False) as send:
            self.assertEqual(send_invoice_email_task(self.invoice.pk), 'failed')
        self.assertEqual(send.call_count, 1)

    def test_bounced_address_is_not_tried(self):
        Owner.objects.filter(pk=self.owner.pk).update(email_bounced_at=timezone.now())
        with mock.patch('notifications.emails.send_invoice_email') as send:
            self.assertEqual(send_invoice_email_task(self.invoice.pk), 'failed')
        send.assert_not_called()
        self.invoice.refresh_from_db()
        self.assertIn('not arriving', self.invoice.send_error)
        self.assertIsNone(self.invoice.send_queued_at)


class DocumentExpiryClaimTests(TestCase):
    def test_emails_only_documents_this_run_claimed(self):
        BusinessSettings.objects.update_or_create(organisation_id=DEFAULT_ORGANISATION_ID, defaults={'email': 'yard@example.com'})
        BusinessSettings.get_settings()
        owner = Owner.objects.create(name='Doc Owner')
        soon = timezone.localdate() + timedelta(days=5)
        mine = Document.objects.create(owner=owner, title='Insurance', expiry_date=soon,
                                       file='documents/a.pdf')
        Document.objects.create(owner=owner, title='Passport', expiry_date=soon,
                                file='documents/b.pdf', expiry_reminder_sent=True)
        self.assertIn('1 document', send_document_expiry_reminders())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(mine.title, mail.outbox[0].alternatives[0][0])
        self.assertNotIn('Passport', mail.outbox[0].alternatives[0][0])
        self.assertEqual(send_document_expiry_reminders(), 'Sent 0 document expiry reminders')


class HealthCheckTests(TestCase):
    def test_a_task_that_failed_on_its_latest_run_fails_the_check(self):
        now = timezone.now()
        ScheduledRun.objects.create(
            task_name=CHECK_STATUS, run_key='2026-01-01', task_id='x',
            status=ScheduledRun.Status.SUCCESS, finished_at=now - timedelta(hours=2),
        )
        ScheduledRun.objects.create(
            task_name='core.tasks.run_nightly_backup', run_key='2026-01-01', task_id='y',
            status=ScheduledRun.Status.FAILED, finished_at=now - timedelta(hours=1),
        )
        response = self.client.get('/_health/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['checks']['scheduled_tasks'], 'failed')

    def test_a_failed_run_of_a_paused_yard_does_not_fail_the_check(self):
        # A suspended or closed yard runs no tasks, so its last failed run
        # stays its newest one. It must not keep /_health/ at 503.
        from organisations.models import Organisation

        paused = Organisation.objects.create(name='Paused', slug='paused', status=Organisation.Status.SUSPENDED)
        now = timezone.now()
        ScheduledRun.objects.create(
            task_name=CHECK_STATUS, run_key='2026-01-01', task_id='x',
            status=ScheduledRun.Status.SUCCESS, finished_at=now - timedelta(hours=2),
        )
        ScheduledRun.objects.create(
            organisation=paused, task_name=CHECK_STATUS, run_key='2026-01-01', task_id='y',
            status=ScheduledRun.Status.FAILED, finished_at=now - timedelta(hours=1),
        )
        self.assertEqual(self.client.get('/_health/').json()['checks']['scheduled_tasks'], 'ok')
        # The same failure counts again when the yard is open again.
        paused.status = Organisation.Status.ACTIVE
        paused.save(update_fields=['status'])
        self.assertEqual(self.client.get('/_health/').json()['checks']['scheduled_tasks'], 'failed')

    @override_settings(BACKUP_ENABLED=False)
    def test_backups_off_shows_disabled(self):
        response = self.client.get('/_health/')
        self.assertEqual(response.json()['checks']['backup'], 'disabled')
        self.assertEqual(response.status_code, 200)

    @override_settings(BACKUP_ENABLED=True, BACKUP_STALE_HOURS=26)
    def test_backup_states(self):
        from unittest import mock

        from core.models import BackupRun

        # The pg_dump on the machine that runs the tests is not part of this test.
        fits = mock.patch('core.backup.runner.version_problem', return_value='')
        fits.start()
        self.addCleanup(fits.stop)
        self.assertEqual(self.client.get('/_health/').json()['checks']['backup'], 'none yet')
        good = BackupRun.objects.create(status=BackupRun.STATUS_SUCCESS, finished_at=timezone.now())
        self.assertEqual(self.client.get('/_health/').json()['checks']['backup'], 'ok')
        BackupRun.objects.filter(pk=good.pk).update(
            started_at=timezone.now() - timedelta(hours=30), finished_at=timezone.now() - timedelta(hours=30),
        )
        self.assertEqual(self.client.get('/_health/').json()['checks']['backup'], 'stale')
        BackupRun.objects.create(status=BackupRun.STATUS_FAILED, finished_at=timezone.now())
        response = self.client.get('/_health/')
        self.assertEqual(response.json()['checks']['backup'], 'failed')
        self.assertEqual(response.status_code, 503)

    @override_settings(BACKUP_ENABLED=True, BACKUP_STALE_HOURS=26)
    def test_a_pg_dump_older_than_the_database_shows_before_the_backup_fails(self):
        """The last backup was good. The database was upgraded after it:
        the health check is red now, not after tonight's failure."""
        from unittest import mock

        from core.models import BackupRun

        BackupRun.objects.create(status=BackupRun.STATUS_SUCCESS, finished_at=timezone.now())
        with mock.patch('core.backup.runner.version_problem', return_value='pg_dump on this host is version 17'):
            response = self.client.get('/_health/')
        self.assertEqual(response.json()['checks']['backup'], 'pg_dump too old')
        self.assertEqual(response.status_code, 503)
        # The public answer names the state only: no versions, no file names.
        self.assertNotIn('17', response.content.decode())

    @override_settings(BACKUP_ENABLED=False)
    def test_backups_off_does_not_look_at_pg_dump(self):
        from unittest import mock

        with mock.patch('core.backup.runner.version_problem') as asked:
            self.client.get('/_health/')
        asked.assert_not_called()

    def test_ok_before_any_scheduled_run(self):
        response = self.client.get('/_health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['checks']['database'], 'ok')
        self.assertEqual(response.json()['checks']['scheduled_tasks'], 'none yet')

    def test_stale_scheduled_tasks_fail_the_check(self):
        ScheduledRun.objects.create(
            task_name=CHECK_STATUS, run_key='2026-01-01', task_id='x',
            status=ScheduledRun.Status.SUCCESS, finished_at=timezone.now() - timedelta(hours=30),
        )
        response = self.client.get('/_health/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['checks']['scheduled_tasks'], 'stale')

    def test_recent_run_is_ok(self):
        ScheduledRun.objects.create(
            task_name=CHECK_STATUS, run_key='2026-01-01', task_id='x',
            status=ScheduledRun.Status.SUCCESS, finished_at=timezone.now() - timedelta(hours=2),
        )
        self.assertEqual(self.client.get('/_health/').json()['checks']['scheduled_tasks'], 'ok')

    @override_settings(CELERY_TASK_ALWAYS_EAGER=False, CELERY_BROKER_URL='redis://127.0.0.1:1/0')
    def test_redis_down_fails_the_check(self):
        response = self.client.get('/_health/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['checks']['redis'], 'error')

    @override_settings(CELERY_TASK_ALWAYS_EAGER=False, CELERY_BROKER_URL='redis://127.0.0.1:6379/0')
    def test_redis_up(self):
        with mock.patch('redis.Redis.ping', return_value=True):
            self.assertEqual(self.client.get('/_health/').json()['checks']['redis'], 'ok')


class BackgroundTasksPageTests(TestCase):
    def setUp(self):
        self.failure = FailedTask.objects.create(
            task_name='invoicing.tasks.send_invoice_email_task', args=[42],
            error='SMTPServerDisconnected: gone', retries=3,
        )

    def test_admin_sees_failures_and_the_schedule(self):
        self.client.force_login(make_admin('tasksadmin'))
        page = self.client.get(reverse('background_tasks'))
        self.assertContains(page, 'Send invoice email task')
        self.assertContains(page, 'SMTPServerDisconnected')
        self.assertContains(page, 'Nightly backup')
        settings_page = self.client.get(reverse('app_settings'))
        self.assertContains(settings_page, '1 failed')

    def test_run_again_queues_it_with_the_same_arguments(self):
        admin = make_admin('tasksadmin2')
        self.client.force_login(admin)
        with mock.patch('celery.current_app.send_task') as send_task:
            self.client.post(reverse('failed_task_resolve', args=[self.failure.pk]), {'action': 'run_again'})
        send_task.assert_called_once_with(
            'invoicing.tasks.send_invoice_email_task', args=[42], kwargs={}, headers=YARD_1)
        self.failure.refresh_from_db()
        self.assertEqual(self.failure.resolution, 'run again')
        self.assertEqual(self.failure.resolved_by, admin)

    def test_dismiss(self):
        self.client.force_login(make_admin('tasksadmin3'))
        self.client.post(reverse('failed_task_resolve', args=[self.failure.pk]), {'action': 'dismiss'})
        self.failure.refresh_from_db()
        self.assertEqual(self.failure.resolution, 'dismissed')
        self.assertNotContains(self.client.get(reverse('background_tasks')), 'SMTPServerDisconnected')

    def test_non_admin_is_refused(self):
        self.client.force_login(make_user_with_access('tasksuser', settings='full'))
        self.assertEqual(self.client.get(reverse('background_tasks')).status_code, 403)
        response = self.client.post(reverse('failed_task_resolve', args=[self.failure.pk]), {'action': 'dismiss'})
        self.assertEqual(response.status_code, 403)


class TaskRecordPurgeTests(TestCase):
    @override_settings(SCHEDULED_RUN_RETENTION_DAYS=90, FAILED_TASK_RETENTION_DAYS=90)
    def test_old_records_are_removed(self):
        old = timezone.now() - timedelta(days=100)
        ScheduledRun.objects.create(task_name='a', run_key='old', task_id='1', started_at=old)
        ScheduledRun.objects.create(task_name='a', run_key='new', task_id='2')
        FailedTask.objects.create(task_name='a', error='x', resolved_at=old)
        FailedTask.objects.create(task_name='a', error='open', failed_at=old)
        counts = purge_soft_deleted()
        self.assertEqual((counts['ScheduledRun'], counts['FailedTask']), (1, 1))
        self.assertEqual(list(ScheduledRun.objects.values_list('run_key', flat=True)), ['new'])
        self.assertEqual(FailedTask.objects.get().error, 'open')


class WebHealthCheckTests(TestCase):
    """/_health/web/ is Railway's deploy check: the database only."""

    def test_ok_while_scheduled_tasks_are_stale(self):
        ScheduledRun.objects.create(
            task_name=CHECK_STATUS, run_key='2026-01-01', task_id='x',
            status=ScheduledRun.Status.SUCCESS, finished_at=timezone.now() - timedelta(hours=30),
        )
        self.assertEqual(self.client.get('/_health/').status_code, 503)
        response = self.client.get('/_health/web/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})

    def test_railway_uses_it_for_web_deploys(self):
        import json
        from pathlib import Path

        from django.conf import settings
        config = json.loads((Path(settings.BASE_DIR) / 'railway' / 'web.json').read_text())
        self.assertEqual(config['deploy']['healthcheckPath'], '/_health/web/')
