"""How every background task runs. docs/LAUNCH_READINESS_PLAN.md, P1
work package 7.

Every task is a ``ReliableTask`` (set as the app's task class in
horse_management/celery.py). That gives each one three things:

1. **Retries with backoff.** A database or network error (the worker lost
   Postgres for a second, Redis or the mail server refused a connection)
   retries the task up to ``max_retries`` times, waiting about 1, 2 and 4
   minutes. Other errors are bugs, and a retry would only fail again.

2. **A record when it gives up.** A task that fails every retry is written
   to ``FailedTask``, and Settings → Background Tasks lists it with a
   **Run again** button. Before this, a failed task left a line in the
   log and nothing else.

3. **Once a day for scheduled tasks.** A task in ``CELERY_BEAT_SCHEDULE``
   first claims a ``ScheduledRun`` row for (yard, task, today). A second
   beat process, a redelivered message or a manual "run" from the Django
   admin finds the claim taken and does nothing. A failed run gives up its
   claim, so **Run again** works the same day. The rows also show when each
   task last ran, which the health check and the Background Tasks page use.

Each task also runs in the yard that queued it, and each scheduled task
runs once for each yard (organisations/background.py).

Calling a task as a plain function (``send_vaccination_reminders()``, as
the tests and the inline invoice send do) skips all three: the claim and
the record need a task id, and there is no queue to retry through.
"""

import logging
import traceback

from celery import Task
from django.conf import settings
from django.db import IntegrityError, InterfaceError, OperationalError, transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

# Errors that a second try a few minutes later can fix. OSError covers
# socket errors, timeouts, refused connections and smtplib's errors.
RETRYABLE_ERRORS = (OperationalError, InterfaceError, OSError)

# The result Celery stores when a scheduled task finds today's claim taken.
ALREADY_RAN = 'already_ran'

# Results that mean the task did no work, so no heartbeat is sent: the
# outside monitor must alert when, for example, backups are switched off.
NO_HEARTBEAT_RESULTS = {'disabled'}


def scheduled_task_names():
    """Dotted names of the tasks that beat runs on a schedule."""
    return {entry['task'] for entry in settings.CELERY_BEAT_SCHEDULE.values()}


def is_install_wide(task_name):
    from organisations.background import is_install_wide

    return is_install_wide(task_name)


def _yard_of_task(task):
    """The yard a task runs in: the one in its header (organisations/
    background.py), or None. An install-wide task has no yard."""
    from organisations.background import yard_of

    if is_install_wide(task.name):
        return None
    return yard_of(task.request)


class ReliableTask(Task):
    autoretry_for = RETRYABLE_ERRORS
    max_retries = 3
    retry_backoff = 60
    retry_backoff_max = 10 * 60
    retry_jitter = True

    def __call__(self, *args, **kwargs):
        from organisations.context import organisation_context

        from core.monitoring import tag_yard

        organisation_id = _yard_of_task(self)
        tag_yard(organisation_id)  # a failed task's report says its yard
        if organisation_id is None:
            return self._run(None, args, kwargs)
        with organisation_context(organisation_id):
            return self._run(organisation_id, args, kwargs)

    def _run(self, organisation_id, args, kwargs):
        from organisations.background import queue_for_each_yard

        task_id = self.request.id
        if not task_id or self.name not in scheduled_task_names():
            return super().__call__(*args, **kwargs)
        try:
            if organisation_id is None and not is_install_wide(self.name):
                # Beat's copy: one copy for each yard does the work.
                return queue_for_each_yard(self, args, kwargs)
            run = claim_scheduled_run(self.name, task_id, organisation_id)
        except RETRYABLE_ERRORS as exc:
            # autoretry_for covers the task body only, not this claim.
            raise self.retry(exc=exc)
        if run is None:
            logger.info('%s already ran today; skipped this copy.', self.name)
            return ALREADY_RAN
        result = super().__call__(*args, **kwargs)
        finish_scheduled_run(run, result)
        return result

    def on_retry(self, exc, task_id, args, kwargs, einfo):
        logger.warning('%s failed (%s); retrying.', self.name, exc)

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        # Never let the record hide the real error. If the database is the
        # thing that failed, this write fails too, and the log still has it.
        try:
            record_failure(self, exc, task_id, args, kwargs, einfo)
        except Exception:
            logger.exception('Could not record the failure of %s', self.name)


def _run_key(task_name=None):
    """The claim's period: today, this hour for a task in
    settings.HOURLY_SCHEDULED_TASKS, or this quarter hour (00, 15, 30, 45)
    for a task in settings.QUARTER_HOURLY_SCHEDULED_TASKS. One claim a day
    would run such a task once a day."""
    if task_name in getattr(settings, 'QUARTER_HOURLY_SCHEDULED_TASKS', ()):
        now = timezone.localtime()
        return f'{now:%Y-%m-%dT%H}:{now.minute // 15 * 15:02d}'
    if task_name in getattr(settings, 'HOURLY_SCHEDULED_TASKS', ()):
        return timezone.localtime().strftime('%Y-%m-%dT%H')
    return timezone.localdate().isoformat()


def claim_scheduled_run(task_name, task_id, organisation_id=None):
    """Claim today's run of a scheduled task for a yard (None: an
    install-wide task). None if another copy has it.

    The same task id may take its own claim back: that is a retry, or the
    broker redelivering the message after the worker died (acks_late).
    A failed run may be taken over by a new id, so "Run again" works.
    """
    from django.db.models import Q

    from core.models import ScheduledRun

    key = _run_key(task_name)
    this_run = {'task_name': task_name, 'run_key': key, 'organisation_id': organisation_id}
    try:
        with transaction.atomic():
            return ScheduledRun.objects.create(task_id=task_id, **this_run)
    except IntegrityError:
        pass
    claimed = ScheduledRun.objects.filter(**this_run).filter(
        Q(task_id=task_id) | Q(status=ScheduledRun.Status.FAILED)
    ).update(task_id=task_id, status=ScheduledRun.Status.RUNNING,
             started_at=timezone.now(), finished_at=None, result='')
    if not claimed:
        return None
    return ScheduledRun.objects.get(**this_run)


def finish_scheduled_run(run, result):
    from core.models import ScheduledRun

    run.status = ScheduledRun.Status.SUCCESS
    run.finished_at = timezone.now()
    run.result = str(result)[:500]
    run.save(update_fields=['status', 'finished_at', 'result'])
    # Only a word can mean "did nothing". A task can return any value (some
    # return a dict of counts), and a dict cannot be looked up in a set.
    if not (isinstance(result, str) and result in NO_HEARTBEAT_RESULTS):
        ping_heartbeat(run.task_name)


def record_failure(task, exc, task_id, args, kwargs, einfo):
    from core.models import FailedTask, ScheduledRun

    # The yard of the task: on_failure runs after __call__, when the yard
    # is no longer current. None: an install-wide task, or beat's copy of
    # a scheduled task; only the platform sees it.
    organisation_id = _yard_of_task(task)
    FailedTask.objects.create(
        organisation_id=organisation_id,
        task_name=task.name,
        task_id=task_id or '',
        args=list(args or []),
        kwargs=dict(kwargs or {}),
        error=f'{type(exc).__name__}: {exc}'[:1000],
        traceback=(str(einfo) if einfo else traceback.format_exc())[-8000:],
        retries=task.request.retries,
    )
    if task.name in scheduled_task_names():
        ScheduledRun.objects.filter(
            task_name=task.name, task_id=task_id, organisation_id=organisation_id,
        ).update(
            status=ScheduledRun.Status.FAILED, finished_at=timezone.now(),
            result=f'{type(exc).__name__}: {exc}'[:500],
        )
    logger.error('%s failed after %s retries: %s', task.name, task.request.retries, exc)


def ping_heartbeat(task_name):
    """Tell an outside monitor that a scheduled task finished.

    ``CRON_HEARTBEAT_URL`` is a URL with ``{task}`` in it, for example a
    Healthchecks.io ping URL with a slug per check. The monitor alerts when
    a ping does not arrive on time, which catches a beat that has stopped:
    nothing inside the app can report that it is not running.
    """
    template = getattr(settings, 'CRON_HEARTBEAT_URL', '')
    if not template:
        return
    import requests

    url = template.replace('{task}', task_name.rsplit('.', 1)[-1])
    try:
        requests.get(url, timeout=5)
    except requests.RequestException:
        logger.warning('Heartbeat ping failed for %s', task_name)


def run_again(failed):
    """Queue a failed task again with its original arguments, in its yard."""
    from celery import current_app

    from organisations.background import HEADER

    options = {}
    if failed.organisation_id is not None and not is_install_wide(failed.task_name):
        options['headers'] = {HEADER: failed.organisation_id}
    current_app.send_task(failed.task_name, args=failed.args, kwargs=failed.kwargs, **options)


def last_runs(runs=None):
    """The newest ScheduledRun of each scheduled task, by task name.

    ``runs``: the rows to look in, for example one yard's
    (``for_current_yard``). All rows when not given.

    One query a task. A task that runs every 15 minutes writes 96 rows a
    day, so the newest rows of the whole table would leave out a weekly
    or a monthly task.
    """
    from core.models import ScheduledRun

    if runs is None:
        runs = ScheduledRun.objects.all()
    latest = {}
    for name in scheduled_task_names():
        run = runs.filter(task_name=name).order_by('-started_at').first()
        if run is not None:
            latest[name] = run
    return latest


def failed_latest_runs():
    """The failed ScheduledRun rows that are the newest of their task in
    their yard: a task that fails each day for one yard must not hide
    behind its runs for the other yards.

    Only for install-wide tasks and for yards whose tasks run (in their
    trial or active). A suspended or closed yard runs no tasks
    (organisations/background.py), so its last failed run stayed the
    newest one, and kept /_health/ at 503 until the purge removed it,
    90 days later."""
    from django.db.models import Exists, OuterRef, Q, Value
    from django.db.models.functions import Coalesce

    from core.models import ScheduledRun
    from organisations.models import Organisation

    # 0 for no yard (an install-wide task): no yard has id 0, and NULL is
    # not equal to NULL in SQL.
    with_yard = ScheduledRun.objects.filter(
        Q(organisation__isnull=True) | Q(organisation__status__in=Organisation.OPEN_STATUSES),
    ).annotate(yard=Coalesce('organisation_id', Value(0)))
    newer = with_yard.filter(
        task_name=OuterRef('task_name'), yard=OuterRef('yard'), started_at__gt=OuterRef('started_at'),
    )
    return with_yard.filter(status=ScheduledRun.Status.FAILED).exclude(Exists(newer))
