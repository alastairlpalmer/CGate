"""Personal data about staff: export it, delete it, and stop keeping it
longer than the yard needs to (UK GDPR articles 15, 17 and 5(1)(e);
docs/DATA_RETENTION.md, Staff).

* ``export_staff_member``: everything held about one person, as a ZIP of
  CSV files plus their photo and certificate copies (a subject access
  request).
* ``delete_staff_member``: the person, their certificates, the files, and
  the record history.
* The emergency contact is deleted on the day the person leaves
  (StaffMemberForm.save). ``apply_retention`` deletes a leaver
  ``STAFF_RETENTION_YEARS`` after the day they left.
"""

from __future__ import annotations

import io
import logging
import zipfile

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.csv_export import csv_bytes

logger = logging.getLogger(__name__)

CHANGE = {'+': 'Created', '~': 'Changed', '-': 'Deleted'}


def _basename(name: str) -> str:
    return name.rsplit('/', 1)[-1]


def export_staff_member(member) -> bytes:
    """A ZIP of everything held about ``member``."""
    certificates = list(member.certificates.order_by('kind', 'title', 'expiry_date'))
    files = {
        'person.csv': csv_bytes(
            ['Name', 'Job', 'Phone', 'Email', 'Works at', 'Started', 'Left on', 'Login',
             'Emergency contact', 'Emergency phone', 'Relationship', 'Notes', 'Added'],
            [[member.name, member.job_title, member.phone, member.email, ', '.join(member.sites or []),
              member.start_date, member.end_date, member.user.get_username() if member.user_id else '',
              member.emergency_name, member.emergency_phone, member.emergency_relationship,
              member.notes, member.created_at]],
        ),
        'person_history.csv': csv_bytes(
            ['Changed at', 'Change', 'Name', 'Job', 'Phone', 'Email', 'Emergency contact', 'Emergency phone',
             'Notes'],
            [[h.history_date, CHANGE.get(h.history_type, ''), h.name, h.job_title, h.phone, h.email,
              h.emergency_name, h.emergency_phone, h.notes]
             for h in member.history.order_by('history_date')],
        ),
        'certificates.csv': csv_bytes(
            ['Type', 'Name', 'Number', 'Expires', 'File in this ZIP'],
            [[c.get_kind_display(), c.title, c.number, c.expiry_date,
              f'certificates/{c.pk}-{_basename(c.file.name)}' if c.file else '']
             for c in certificates],
        ),
    }
    stored = [(f'certificates/{c.pk}-{_basename(c.file.name)}', c.file) for c in certificates if c.file]
    if member.photo:
        stored.append((f'photo/{_basename(member.photo.name)}', member.photo))

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('README.txt', (
            f'Personal data held about {member.name}, exported {timezone.localdate():%d %B %Y}.\n\n'
            'person.csv          Details as they are now.\n'
            'person_history.csv  Earlier versions of those details.\n'
            'certificates.csv    Certificates. The copies are in certificates/.\n'
            'photo/              The photo, if there is one.\n'
        ))
        for name, data in files.items():
            archive.writestr(name, data)
        for name, field in stored:
            try:
                with field.open('rb') as fh:
                    archive.writestr(name, fh.read())
            except (FileNotFoundError, OSError):
                logger.warning('Staff export: a file of staff member %s is missing from storage.', member.pk)
    return buffer.getvalue()


def _delete_file(field) -> None:
    if not field:
        return
    try:
        field.storage.delete(field.name)
    except OSError:
        logger.warning('Staff: could not delete the file %s.', field.name)


def delete_certificate(cert) -> None:
    """Delete a certificate and its copy."""
    _delete_file(cert.file)
    cert.delete()


@transaction.atomic
def delete_staff_member(member) -> None:
    """Delete a person, their certificates and files, and their history."""
    for cert in member.certificates.all():
        delete_certificate(cert)
    _delete_file(member.photo)
    pk = member.pk
    history = member.history.model
    member.delete()
    # The deletion adds a history row too: it holds the same details.
    history.objects.filter(id=pk).delete()


# ── Retention ────────────────────────────────────────────────────────────────

def retention_cutoff():
    years = settings.STAFF_RETENTION_YEARS
    today = timezone.localdate()
    try:
        return today.replace(year=today.year - years)
    except ValueError:  # 29 February
        return today.replace(year=today.year - years, day=28)


def leavers_past_retention():
    from .models import StaffMember

    return StaffMember.objects.leavers().filter(end_date__lt=retention_cutoff())


def apply_retention() -> int:
    """Delete leavers past STAFF_RETENTION_YEARS. Returns how many."""
    deleted = 0
    for member in leavers_past_retention():
        delete_staff_member(member)
        deleted += 1
    return deleted
