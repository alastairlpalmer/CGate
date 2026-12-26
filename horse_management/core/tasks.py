"""Scheduled maintenance tasks.

The nightly off-site backup, the purge of soft-deleted rows, and data
retention. See core/backup/ for what it does
and docs/BACKUP_RESTORE.md for how to restore from it.
"""

import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import mail_admins, send_mail
from django.utils import timezone

from core.backup import runner, storage
from core.models import BackupRun, BusinessSettings

logger = logging.getLogger(__name__)


# No automatic retry: a backup is heavy, and each failure already emails
# the yard. It is recorded in FailedTask and can be run again from there.
@shared_task(autoretry_for=())
def run_nightly_backup():
    """Back up the database and media off-site, then prune old copies.

    Off unless BACKUP_ENABLED is true. With BACKUP_ENABLED on and a storage
    credential missing, it records a failed run and raises: a backup that
    is switched on but cannot run must not look like a backup.

    On failure this does three things, and all three matter: it records the
    failure in BackupRun, it emails the yard, and it re-raises so Celery
    marks the task failed and Sentry captures it. A backup that fails
    quietly is worse than no backup, because you stop checking.
    """
    if not settings.BACKUP_ENABLED:
        # No heartbeat for this result (core.jobs.NO_HEARTBEAT_RESULTS): an
        # outside monitor must not read "backups off" as "backup taken".
        logger.info('Backup: BACKUP_ENABLED is off, nothing to do')
        return 'disabled'

    if not storage.is_configured():
        # On, but no storage: this is a failure, not a quiet skip. Record
        # it, tell the yard, and raise so the task shows as failed.
        error = runner.BackupError(
            'BACKUP_ENABLED is on but BACKUP_S3_BUCKET, BACKUP_S3_ACCESS_KEY or '
            'BACKUP_S3_SECRET_KEY is missing. No backup was taken.'
        )
        BackupRun.objects.create(
            status=BackupRun.STATUS_FAILED, finished_at=timezone.now(), error=str(error),
        )
        logger.error('Backup: %s', error)
        _notify_failure(error)
        raise error

    run = BackupRun.objects.create()
    try:
        summary = runner.run(include_media=settings.BACKUP_INCLUDE_MEDIA)
    except Exception as exc:
        run.status = BackupRun.STATUS_FAILED
        run.finished_at = timezone.now()
        run.error = str(exc)[:2000]
        run.save(update_fields=['status', 'finished_at', 'error'])
        logger.exception('Backup failed')
        _notify_failure(exc)
        raise

    run.status = BackupRun.STATUS_SUCCESS
    run.finished_at = timezone.now()
    run.database_bytes = summary['database_bytes']
    run.media_bytes = summary['media_bytes']
    run.objects_pruned = summary['pruned']
    run.keys = '\n'.join(summary['keys'])
    run.save()

    logger.info(
        'Backup complete in %s: database %s bytes, media %s bytes, '
        '%s expired objects removed',
        run.duration, run.database_bytes, run.media_bytes, run.objects_pruned,
    )
    return 'ok'


def _notify_failure(exc):
    """Tell someone. Never let this hide the original failure."""
    subject = 'EquiTab backup FAILED'
    body = (
        'The nightly off-site backup did not complete.\n\n'
        f'Error: {exc}\n\n'
        'Until this is fixed there is no recent off-site copy of the '
        'database or the uploaded documents.\n\n'
        'See docs/BACKUP_RESTORE.md.'
    )
    try:
        recipient = BusinessSettings.get_settings().email
    except Exception:
        recipient = ''

    try:
        if recipient:
            send_mail(
                subject, body, settings.DEFAULT_FROM_EMAIL, [recipient],
                fail_silently=False,
            )
        else:
            # No business address configured — fall back to ADMINS so the
            # failure still reaches somebody.
            mail_admins(subject, body, fail_silently=False)
    except Exception:
        # The task re-raises the original error either way. Losing the
        # email is bad; masking the backup failure behind an SMTP error
        # would be worse.
        logger.exception('Backup: could not send the failure notification')


@shared_task
def purge_soft_deleted():
    """Delete for good what has sat in Recently Deleted past the limit.

    Runs after the nightly backup, so the last backup before a purge still
    holds the row. Documents lose their file here too. Each row goes
    through its own ``purge`` (when it has one) so model rules still run:
    a purged charge zeroes its health record's cost, so the charge is not
    rebuilt (billing.models.ExtraCharge.purge), and a photo takes its
    files with it (core.models.HorsePhoto.purge).
    """
    from organisations.context import all_organisations

    # An install-wide task (organisations/background.py): it reads the rows
    # of every yard, also in strict mode (wave 3), and purges each row in
    # its own yard.
    with all_organisations():
        return _purge_soft_deleted()


def _purge_soft_deleted():
    from datetime import timedelta

    from billing.models import ExtraCharge, YardCost
    from core.models import Document, HorsePhoto
    from organisations.context import organisation_context

    cutoff = timezone.now() - timedelta(days=settings.SOFT_DELETE_RETENTION_DAYS)
    counts = {}
    for model in (ExtraCharge, YardCost, Document, HorsePhoto):
        purged = 0
        for row in model.all_objects.filter(deleted_at__lt=cutoff).iterator():
            try:
                with organisation_context(row.organisation_id):
                    if isinstance(row, Document) and row.file:
                        row.file.delete(save=False)
                    if hasattr(row, 'purge'):
                        row.purge()
                    else:
                        row.delete()
                purged += 1
            except Exception:
                logger.exception('Purge: could not delete %s %s', model.__name__, row.pk)
        counts[model.__name__] = purged
    counts.update(_purge_task_records())
    # Notifications read more than 90 days ago (notifications/centre.py).
    from notifications.centre import purge_old
    counts['Notification'] = purge_old()
    logger.info('Purge: %s', counts)
    return counts


def _purge_task_records():
    """Remove old ScheduledRun rows and dealt-with FailedTask rows."""
    from datetime import timedelta

    from core.models import FailedTask, ScheduledRun

    now = timezone.now()
    runs, _ = ScheduledRun.objects.filter(
        started_at__lt=now - timedelta(days=settings.SCHEDULED_RUN_RETENTION_DAYS),
    ).delete()
    failures, _ = FailedTask.objects.filter(
        resolved_at__lt=now - timedelta(days=settings.FAILED_TASK_RETENTION_DAYS),
    ).delete()
    return {'ScheduledRun': runs, 'FailedTask': failures}


@shared_task
def apply_data_retention():
    """Stop keeping personal data longer than needed (core/gdpr.py)."""
    from core import gdpr

    return gdpr.apply_retention()


# How many copies one yard makes in one night, of each kind.
PHOTO_COPIES_A_NIGHT = 300


@shared_task
def refresh_photo_copies():
    """Make the uncropped copies for photos that came before them.

    A horse's ``photo_display``, and the ``thumb`` of a photo in the log
    that is still a square cut from the middle. New photos get theirs on
    save, so after the first nights this finds nothing. Each row is
    updated only if its photo is still the same one. A photo whose file is
    gone is passed over.
    """
    from django.db.models import Q

    from core.models import Horse, HorsePhoto

    made = {'horses': 0, 'photos': 0}

    horses = Horse.objects.exclude(Q(photo='') | Q(photo__isnull=True)).filter(
        Q(photo_display='') | Q(photo_display__isnull=True))
    for horse in horses.iterator():
        if made['horses'] >= PHOTO_COPIES_A_NIGHT:
            break
        if not horse.photo.storage.exists(horse.photo.name) or not horse._make_photo_display():
            continue
        saved = Horse.objects.filter(pk=horse.pk, photo=horse.photo.name).update(
            photo_display=horse.photo_display.name,
            photo_display_width=horse.photo_display_width,
            photo_display_height=horse.photo_display_height,
        )
        if saved:
            made['horses'] += 1
        else:
            horse.photo_display.storage.delete(horse.photo_display.name)

    photos = HorsePhoto.objects.exclude(thumb__contains=HorsePhoto.WHOLE_THUMB)
    for photo in photos.iterator():
        if made['photos'] >= PHOTO_COPIES_A_NIGHT:
            break
        old = photo.thumb.name if photo.thumb else ''
        if not photo.image.storage.exists(photo.image.name) or not photo.make_thumb():
            continue
        HorsePhoto.objects.filter(pk=photo.pk).update(thumb=photo.thumb.name)
        if old:
            photo.thumb.storage.delete(old)
        made['photos'] += 1
    return f"Made {made['horses']} horse and {made['photos']} log photo copies."


@shared_task
def apply_rate_prices():
    """Bring each rate type's shown price up to today's (RatePrice).

    Billing already prices every day from RatePrice; this only moves the
    price shown on screens when a dated change comes into effect. Daily.
    """
    from core.models import RateType

    changed = sum(
        1 for rate in RateType.objects.prefetch_related('prices') if rate.apply_current_price()
    )
    return f"Updated {changed} rate price(s)."


@shared_task(autoretry_for=())
def run_yardman_import(batch_id, user_id):
    """A large Import from Yardman (core/yardman_import.py), in the yard
    that queued it. The import is one transaction: if it stops, nothing
    is saved, and the batch says why."""
    from django.contrib.auth import get_user_model

    from . import audit
    from . import yardman_import as importer
    from .models import AuditEvent, YardmanImport

    batch = YardmanImport.objects.filter(pk=batch_id, status=YardmanImport.Status.IMPORTING).first()
    if batch is None:
        return 'nothing'
    user = get_user_model().objects.filter(pk=user_id).first()
    try:
        importer.save(batch, user=user)
    except Exception as error:
        logger.exception('Import from Yardman %s stopped', batch_id)
        YardmanImport.objects.filter(pk=batch_id).update(
            status=YardmanImport.Status.FAILED, data={}, counts={'error': str(error)[:300]})
        return 'failed'
    audit.record(AuditEvent.Action.YARDMAN_IMPORTED, actor=user, detail=importer.audit_detail(batch))
    return 'imported'
