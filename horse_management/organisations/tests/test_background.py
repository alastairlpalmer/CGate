"""Background tasks and commands for each yard (wave 2, step 2):
organisations/background.py, core/jobs.py and organisations/commands.py."""

import types
from unittest import mock

from celery import shared_task
from celery.signals import before_task_publish
from django.apps import apps
from django.core.management import call_command, get_commands, load_command_class
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from core import jobs
from core.models import FailedTask, ScheduledRun
from core.roles_testutils import make_admin
from core.tasks import purge_soft_deleted
from notifications.tasks import check_invoice_status
from organisations import registry
from organisations.background import HEADER, INSTALL_WIDE_TASKS, add_yard_header, yard_of
from organisations.commands import INSTALL_WIDE_COMMANDS, YardCommandMixin
from organisations.context import current_organisation_id, organisation_context
from organisations.models import DEFAULT_ORGANISATION_ID, Organisation

CHECK_STATUS = 'notifications.tasks.check_invoice_status'
BACKUP = 'core.tasks.run_nightly_backup'
PURGE = 'core.tasks.purge_soft_deleted'


@shared_task(name='organisations.tests.current_yard')
def current_yard():
    """Says which yard it ran in."""
    return current_organisation_id()


@shared_task(name='organisations.tests.fails')
def fails():
    raise ValueError('boom')


def make_yard(slug, status=Organisation.Status.ACTIVE):
    return Organisation.objects.create(name=slug.title(), slug=slug, status=status)


class HeaderTests(TestCase):
    """Rule 1: a task queued in a yard carries the yard."""

    def test_a_task_queued_in_a_yard_carries_it(self):
        headers = {}
        with organisation_context(7):
            add_yard_header(sender='some.task', headers=headers)
        self.assertEqual(headers, {HEADER: 7})

    def test_no_yard_no_header(self):
        headers = {}
        add_yard_header(sender='some.task', headers=headers)
        self.assertEqual(headers, {})

    def test_a_header_the_caller_gave_is_kept(self):
        headers = {HEADER: 3}
        with organisation_context(7):
            add_yard_header(sender='some.task', headers=headers)
        self.assertEqual(headers, {HEADER: 3})

    def test_an_install_wide_task_gets_no_header(self):
        headers = {}
        with organisation_context(7):
            add_yard_header(sender=BACKUP, headers=headers)
        self.assertEqual(headers, {})

    def test_it_is_connected_to_celery(self):
        headers = {}
        with organisation_context(7):
            before_task_publish.send(sender='some.task', body=None, headers=headers)
        self.assertEqual(headers, {HEADER: 7})

    def test_yard_of_a_worker_request(self):
        # A worker puts each header on the request; apply() keeps them in
        # request.headers.
        self.assertEqual(yard_of(types.SimpleNamespace(cgate_organisation=5, headers=None)), 5)
        self.assertEqual(yard_of(types.SimpleNamespace(headers={HEADER: '6'})), 6)
        self.assertIsNone(yard_of(types.SimpleNamespace(headers=None)))
        with self.assertRaises(TypeError):
            yard_of(types.SimpleNamespace(cgate_organisation=True))

    def test_each_install_wide_task_is_on_the_schedule(self):
        self.assertLessEqual(INSTALL_WIDE_TASKS, jobs.scheduled_task_names())


class TaskRunsInItsYardTests(TestCase):

    def setUp(self):
        self.yard_b = make_yard('yard-b')

    def test_a_task_runs_in_the_yard_of_its_header(self):
        self.assertEqual(current_yard.apply(headers={HEADER: self.yard_b.pk}).get(), self.yard_b.pk)

    def test_the_yard_ends_with_the_task(self):
        current_yard.apply(headers={HEADER: self.yard_b.pk})
        self.assertIsNone(current_organisation_id())

    def test_no_header_no_yard(self):
        self.assertIsNone(current_yard.apply().get())

    def test_a_plain_call_keeps_the_callers_yard(self):
        with organisation_context(self.yard_b):
            self.assertEqual(current_yard(), self.yard_b.pk)

    def test_a_failure_records_the_yard(self):
        fails.apply(headers={HEADER: self.yard_b.pk}, throw=False)
        self.assertEqual(FailedTask.objects.get(task_name='organisations.tests.fails').organisation, self.yard_b)

    def test_a_failure_with_no_yard_records_none(self):
        fails.apply(throw=False)
        self.assertIsNone(FailedTask.objects.get(task_name='organisations.tests.fails').organisation)

    def test_run_again_runs_in_the_yard_of_the_failure(self):
        failed = FailedTask.objects.create(organisation=self.yard_b, task_name=CHECK_STATUS, error='x')
        with mock.patch('celery.current_app.send_task') as send_task:
            jobs.run_again(failed)
        send_task.assert_called_once_with(CHECK_STATUS, args=[], kwargs={}, headers={HEADER: self.yard_b.pk})

    def test_run_again_of_an_install_wide_task_has_no_yard(self):
        failed = FailedTask.objects.create(organisation=None, task_name=BACKUP, error='x')
        with mock.patch('celery.current_app.send_task') as send_task:
            jobs.run_again(failed)
        send_task.assert_called_once_with(BACKUP, args=[], kwargs={})


class ScheduledTaskForEachYardTests(TestCase):
    """Rules 2 and 3: a scheduled task runs once for each yard; an
    install-wide one runs once, with no yard."""

    def setUp(self):
        self.yard_b = make_yard('yard-b')
        self.trial = make_yard('trial-yard', Organisation.Status.TRIAL)
        make_yard('suspended-yard', Organisation.Status.SUSPENDED)
        make_yard('closed-yard', Organisation.Status.CLOSED)

    def _runs(self, task_name):
        return sorted(
            ScheduledRun.objects.filter(task_name=task_name).values_list('organisation_id', 'status')
        )

    def test_beats_copy_queues_one_copy_for_each_yard_that_uses_the_app(self):
        result = check_invoice_status.apply()
        self.assertEqual(result.get(), 'queued for 3 yard(s)')
        success = ScheduledRun.Status.SUCCESS
        self.assertEqual(self._runs(CHECK_STATUS), [
            (DEFAULT_ORGANISATION_ID, success), (self.yard_b.pk, success), (self.trial.pk, success),
        ])

    def test_each_yard_claims_its_own_run(self):
        yard_b = {HEADER: self.yard_b.pk}
        self.assertTrue(check_invoice_status.apply(headers=yard_b).get().startswith('Updated'))
        self.assertEqual(check_invoice_status.apply(headers=yard_b).get(), jobs.ALREADY_RAN)
        # Yard 1's run is its own.
        yard_1 = {HEADER: DEFAULT_ORGANISATION_ID}
        self.assertTrue(check_invoice_status.apply(headers=yard_1).get().startswith('Updated'))

    def test_a_failed_yard_does_not_stop_the_others(self):
        # The tests run tasks in the caller (eager) and pass on each error
        # (CELERY_TASK_EAGER_PROPAGATES), which a worker does not do: there,
        # each yard's copy is a message of its own.
        conf = check_invoice_status.app.conf
        conf.task_eager_propagates = False
        self.addCleanup(setattr, conf, 'task_eager_propagates', True)
        real = check_invoice_status.run

        def fail_in_yard_b():
            if current_organisation_id() == self.yard_b.pk:
                raise ValueError('boom')
            return real()

        with mock.patch.object(check_invoice_status, 'run', side_effect=fail_in_yard_b):
            check_invoice_status.apply(throw=False)
        runs = dict(self._runs(CHECK_STATUS))
        self.assertEqual(runs[self.yard_b.pk], ScheduledRun.Status.FAILED)
        self.assertEqual(runs[DEFAULT_ORGANISATION_ID], ScheduledRun.Status.SUCCESS)
        self.assertEqual(runs[self.trial.pk], ScheduledRun.Status.SUCCESS)
        failure = FailedTask.objects.get(task_name=CHECK_STATUS)
        self.assertEqual(failure.organisation, self.yard_b)

    def test_an_install_wide_task_runs_once_with_no_yard(self):
        self.assertIsInstance(purge_soft_deleted.apply().get(), dict)
        self.assertEqual(self._runs(PURGE), [(None, ScheduledRun.Status.SUCCESS)])
        self.assertEqual(purge_soft_deleted.apply().get(), jobs.ALREADY_RAN)

    def test_an_install_wide_task_ignores_a_yard_header(self):
        purge_soft_deleted.apply(headers={HEADER: self.yard_b.pk})
        self.assertEqual(self._runs(PURGE), [(None, ScheduledRun.Status.SUCCESS)])

    def test_the_database_refuses_a_second_install_wide_run(self):
        ScheduledRun.objects.create(organisation=None, task_name=PURGE, run_key='k', task_id='1')
        with self.assertRaises(IntegrityError), transaction.atomic():
            ScheduledRun.objects.create(organisation=None, task_name=PURGE, run_key='k', task_id='2')

    def test_the_database_refuses_a_second_run_in_one_yard(self):
        ScheduledRun.objects.create(organisation=self.yard_b, task_name=CHECK_STATUS, run_key='k', task_id='1')
        ScheduledRun.objects.create(organisation=self.trial, task_name=CHECK_STATUS, run_key='k', task_id='2')
        with self.assertRaises(IntegrityError), transaction.atomic():
            ScheduledRun.objects.create(organisation=self.yard_b, task_name=CHECK_STATUS, run_key='k', task_id='3')


class FailedLatestRunTests(TestCase):
    """The health check: a task that fails for one yard is seen."""

    def setUp(self):
        self.yard_b = make_yard('yard-b')

    def _run(self, organisation, status, key, task_name=CHECK_STATUS):
        return ScheduledRun.objects.create(
            organisation=organisation, task_name=task_name, run_key=key, task_id=key, status=status,
        )

    def test_a_failure_in_one_yard_behind_a_success_in_another(self):
        failed = self._run(self.yard_b, ScheduledRun.Status.FAILED, 'b-1')
        self._run(Organisation.objects.get(pk=DEFAULT_ORGANISATION_ID), ScheduledRun.Status.SUCCESS, 'a-2')
        self.assertEqual(list(jobs.failed_latest_runs()), [failed])

    def test_a_failure_with_a_newer_success_in_the_same_yard(self):
        self._run(self.yard_b, ScheduledRun.Status.FAILED, 'b-1')
        self._run(self.yard_b, ScheduledRun.Status.SUCCESS, 'b-2')
        self.assertFalse(jobs.failed_latest_runs().exists())

    def test_an_install_wide_failure_with_a_newer_success(self):
        self._run(None, ScheduledRun.Status.FAILED, 'p-1', task_name=PURGE)
        self._run(None, ScheduledRun.Status.SUCCESS, 'p-2', task_name=PURGE)
        self.assertFalse(jobs.failed_latest_runs().exists())

    def test_an_install_wide_failure(self):
        failed = self._run(None, ScheduledRun.Status.FAILED, 'p-1', task_name=PURGE)
        self.assertEqual(list(jobs.failed_latest_runs()), [failed])


class BackgroundTasksPageTests(TestCase):

    def test_a_yard_sees_its_own_runs_only(self):
        yard_b = make_yard('yard-b')
        ScheduledRun.objects.create(
            organisation=yard_b, task_name=CHECK_STATUS, run_key='k', task_id='1',
            status=ScheduledRun.Status.FAILED,
        )
        ScheduledRun.objects.create(organisation=None, task_name=BACKUP, run_key='k', task_id='2')
        self.client.force_login(make_admin('yardadmin'))
        page = self.client.get(reverse('background_tasks'))
        schedule = {item['label']: item for item in page.context['schedule']}
        self.assertIsNone(schedule['Check invoice status']['run'])
        self.assertTrue(schedule['Nightly backup']['install_wide'])
        self.assertIsNone(schedule['Nightly backup']['run'])
        self.assertContains(page, 'Whole platform')
        self.assertNotContains(page, 'badge-danger')


class ProbeCommand(YardCommandMixin, BaseCommand):
    def handle(self, *args, **options):
        self.seen = current_organisation_id()


class YardCommandTests(TestCase):

    def _run(self, **options):
        command = ProbeCommand()
        call_command(command, **options)
        return command.seen

    def test_with_one_yard_the_option_can_be_left_out(self):
        self.assertEqual(self._run(), DEFAULT_ORGANISATION_ID)

    def test_with_more_than_one_yard_the_option_is_needed(self):
        make_yard('yard-b')
        with self.assertRaisesMessage(CommandError, '--organisation'):
            self._run()

    def test_the_yard_by_slug_or_id(self):
        yard_b = make_yard('yard-b')
        self.assertEqual(self._run(organisation='yard-b'), yard_b.pk)
        self.assertEqual(self._run(organisation=str(yard_b.pk)), yard_b.pk)

    def test_an_unknown_yard_is_refused(self):
        with self.assertRaisesMessage(CommandError, "'nowhere'"):
            self._run(organisation='nowhere')

    def test_the_yard_ends_with_the_command(self):
        self._run()
        self.assertIsNone(current_organisation_id())

    def test_the_option_is_in_the_help(self):
        parser = ProbeCommand().create_parser('manage.py', 'probe')
        self.assertIn('--organisation', parser.format_help())

    def test_each_project_command_is_a_yard_command_or_install_wide(self):
        project_apps = {
            config.name for config in apps.get_app_configs() if registry.is_project_app(config)
        }
        unsorted = []
        names = set()
        for name, app_name in get_commands().items():
            if app_name not in project_apps:
                continue
            names.add(name)
            command = load_command_class(app_name, name)
            if isinstance(command, YardCommandMixin) == (name in INSTALL_WIDE_COMMANDS):
                unsorted.append(name)
        self.assertEqual(
            unsorted, [],
            'Make a command that reads or makes yard rows a yard command '
            '(organisations.commands.YardCommandMixin), or add it to INSTALL_WIDE_COMMANDS.',
        )
        self.assertLessEqual(INSTALL_WIDE_COMMANDS, names, 'A name in INSTALL_WIDE_COMMANDS is not a command.')
