"""Background tasks for each yard (wave 2, step 2).
docs/MULTI_TENANCY_PLAN.md, section 7.6 ("Wave 2 in steps").

Three rules:

1. **A task carries the yard that queued it.** When a task is queued
   while a yard is current (a request, or a task that runs for a yard),
   ``add_yard_header`` puts the yard's id in the message's
   ``cgate_organisation`` header. ``ReliableTask`` (core/jobs.py) makes
   that yard current while the task runs. A task queued with no yard
   current (by beat, or from a shell) has no header and runs with no yard.

2. **A scheduled task runs once for each yard.** Beat queues one copy of
   each task on ``CELERY_BEAT_SCHEDULE``, with no yard. That copy does no
   work: it queues one copy for each yard that uses the app (in its trial
   or active), each with its yard in the header. Each yard's copy claims
   its own run for the day (``core.ScheduledRun`` has the yard), so a
   slow or failed yard does not stop the others, and **Run again** runs
   one yard.

3. **Some scheduled tasks are for the whole platform.** The tasks in
   ``INSTALL_WIDE_TASKS`` run once, with no yard, whatever the header:
   the backup copies the whole database, and the clean-ups use limits
   that are the same for every yard. Their runs and failures have no
   yard, so only the platform sees them (organisations/history.py).

Wave 3 (``ORGANISATION_SCOPE = 'strict'``) refuses a query on yard data
with no yard. Before then, the install-wide tasks must read yard data
through an explicit "all yards" context.
"""

from .context import current_organisation_id

HEADER = 'cgate_organisation'

# Scheduled tasks that run once for the whole platform, with no yard.
INSTALL_WIDE_TASKS = frozenset({
    'core.tasks.run_nightly_backup',
    'core.tasks.purge_soft_deleted',
    # Messages from the public Contact page: platform data.
    'marketing.tasks.delete_old_enquiries',
})


def is_install_wide(task_name):
    return task_name in INSTALL_WIDE_TASKS


def add_yard_header(sender=None, headers=None, **kwargs):
    """Celery's ``before_task_publish``: put the current yard in the header.

    ``sender`` is the task's name. A header that the caller gave is kept
    (a yard copy of a scheduled task, **Run again**).
    """
    if headers is None or HEADER in headers or is_install_wide(sender):
        return
    organisation_id = current_organisation_id()
    if organisation_id is not None:
        headers[HEADER] = organisation_id


def yard_of(request):
    """The yard id in a task's request, or None.

    A worker puts each header of the message on the request. ``apply()``
    (eager mode, the tests) keeps the headers in ``request.headers``.
    """
    value = getattr(request, HEADER, None)
    if value is None:
        value = (getattr(request, 'headers', None) or {}).get(HEADER)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise TypeError(f'{HEADER} must be a yard id, not {value!r}')
    return int(value)


def yards_that_run_tasks():
    """The ids of the yards whose scheduled tasks run: those in their trial
    or active. A suspended or closed yard gets no reminders or invoices."""
    from .models import Organisation

    return list(
        Organisation.objects.filter(
            status__in=[Organisation.Status.TRIAL, Organisation.Status.ACTIVE],
        ).order_by('pk').values_list('pk', flat=True)
    )


def queue_for_each_yard(task, args, kwargs):
    """Queue one copy of ``task`` for each yard (rule 2 above)."""
    ids = yards_that_run_tasks()
    for organisation_id in ids:
        task.apply_async(args=args, kwargs=kwargs, headers={HEADER: organisation_id})
    return f'queued for {len(ids)} yard(s)'
