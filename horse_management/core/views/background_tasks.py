"""Settings → Background Tasks: tasks that failed every retry, with Run
again and Dismiss, and when each scheduled task last ran (core/jobs.py)."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from organisations.history import for_current_yard

from .. import jobs, mfa
from ..models import FailedTask, ScheduledRun


def _require_admin(user):
    # Administrators only: a failed task can name any area of the app.
    if not mfa.is_administrator(user):
        raise PermissionDenied


@login_required
def background_tasks(request):
    _require_admin(request.user)
    # Only this yard's runs and failures (organisations/history.py). An
    # install-wide task (the backup) runs for the whole platform: the
    # platform sees it, not a yard (organisations/background.py).
    last = jobs.last_runs(for_current_yard(ScheduledRun.objects.all()))
    schedule = [
        {
            'label': key.replace('-', ' ').capitalize(),
            'install_wide': jobs.is_install_wide(entry['task']),
            'run': last.get(entry['task']),
        }
        for key, entry in settings.CELERY_BEAT_SCHEDULE.items()
    ]
    return render(request, 'settings/background_tasks.html', {
        'failures': for_current_yard(FailedTask.objects.filter(resolved_at__isnull=True))[:100],
        'schedule': schedule,
    })


@login_required
@require_POST
def failed_task_resolve(request, pk):
    _require_admin(request.user)
    failed = get_object_or_404(
        for_current_yard(FailedTask.objects.all()), pk=pk, resolved_at__isnull=True)
    if request.POST.get('action') == 'run_again':
        jobs.run_again(failed)
        failed.resolution = 'run again'
        messages.success(request, f'{failed.short_name}: queued to run again.')
    else:
        failed.resolution = 'dismissed'
        messages.success(request, f'{failed.short_name}: dismissed.')
    failed.resolved_at = timezone.now()
    failed.resolved_by = request.user
    failed.save(update_fields=['resolution', 'resolved_at', 'resolved_by'])
    return redirect('background_tasks')
