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
* ``apply_hours_retention`` deletes hours, holiday and absence days, and
  saved weeks ``STAFF_RECORDS_YEARS`` after the day (phase S2), and rota
  shifts ``STAFF_ROTA_YEARS`` after the day (phase S3).
"""

from __future__ import annotations

import io
import logging
import zipfile
from datetime import timedelta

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
        'hours.csv': csv_bytes(['Date', 'Hours', 'Day'], _hours_rows(member)),
        'hours_settings.csv': csv_bytes(
            ['Usual week (Monday to Sunday)', 'Irregular hours', 'Holiday allowance (days)',
             'Leave year starts in', 'Opted out of the 48-hour week', 'Opt-out signed on', 'Pay'],
            [[' / '.join(str(member.usual_for(day) or '-') for day in range(7)),
              'Yes' if member.irregular_hours else 'No', member.holiday_allowance,
              member.get_leave_year_start_display(), 'Yes' if member.opted_out_48h else 'No',
              member.opt_out_date, member.get_pay_type_display()]],
        ),
        'rota.csv': csv_bytes(
            ['Date', 'Part of the day', 'Site'],
            [[shift.date, shift.get_part_display(), shift.site] for shift in member.shifts.order_by('date')],
        ),
        'payroll_extras.csv': csv_bytes(
            ['Month', 'Extras'],
            [[f'{note.month:%Y-%m}', note.extras] for note in member.month_notes.order_by('month')],
        ),
        'payments.csv': csv_bytes(
            ['Date', 'Description', 'Amount'],
            [[cost.date, cost.description, cost.amount]
             for cost in member.payments.order_by('date')],
        ),
    }
    stored = [(f'certificates/{c.pk}-{_basename(c.file.name)}', c.file) for c in certificates if c.file]
    if member.photo:
        stored.append((f'photo/{_basename(member.photo.name)}', member.photo))
    if member.opt_out_file:
        stored.append((f'opt-out/{_basename(member.opt_out_file.name)}', member.opt_out_file))

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('README.txt', (
            f'Personal data held about {member.name}, exported {timezone.localdate():%d %B %Y}.\n\n'
            'person.csv          Details as they are now.\n'
            'person_history.csv  Earlier versions of those details.\n'
            'certificates.csv    Certificates. The copies are in certificates/.\n'
            'hours.csv           Hours worked, holiday, days off and absences, day by day.\n'
            'hours_settings.csv  The usual week, the holiday allowance and the 48-hour opt-out.\n'
            'payroll_extras.csv  The extras typed on Payroll for each month.\n'
            'rota.csv            The days the person was on the rota.\n'
            'payments.csv        Payments to the person that the yard recorded.\n'
            'photo/              The photo, if there is one.\n'
            'opt-out/            The signed 48-hour opt-out form, if there is one.\n'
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


def _hours_rows(member):
    from .hours import Cell, format_hours
    from .models import DayMark

    days = {}
    for work in member.work_days.all():
        days[work.date] = Cell(work.hours)
    labels = dict(DayMark.Kind.choices)
    rows = {}
    for day, cell in days.items():
        rows[day] = [day, format_hours(cell.hours), '']
    for mark in member.day_marks.all():
        row = rows.setdefault(mark.date, [mark.date, '', ''])
        row[2] = labels[mark.kind] + (' (half day)' if mark.half_day else '')
    return [rows[day] for day in sorted(rows)]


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
    _delete_file(member.opt_out_file)
    pk = member.pk
    history = member.history.model
    member.delete()
    # The deletion adds a history row too: it holds the same details. The
    # hours and day marks go with the person (CASCADE); their history too.
    history.objects.filter(id=pk).delete()
    from .models import DayMark, MonthNote, WorkDay
    WorkDay.history.model.objects.filter(staff_id=pk).delete()
    DayMark.history.model.objects.filter(staff_id=pk).delete()
    MonthNote.history.model.objects.filter(staff_id=pk).delete()


# ── Retention ────────────────────────────────────────────────────────────────

def retention_cutoff(years=None):
    years = settings.STAFF_RETENTION_YEARS if years is None else years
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


@transaction.atomic
def apply_hours_retention() -> int:
    """Delete hours, day marks and saved weeks older than
    STAFF_RECORDS_YEARS, with their history, and rota shifts older than
    STAFF_ROTA_YEARS (a plan, not a record). Returns how many rows."""
    from .models import DayMark, EnteredWeek, MonthNote, Shift, WorkDay

    cutoff = retention_cutoff(settings.STAFF_RECORDS_YEARS)
    deleted = 0
    for model in (WorkDay, DayMark):
        deleted += model.objects.filter(date__lt=cutoff).delete()[0]
        model.history.model.objects.filter(date__lt=cutoff).delete()
    deleted += MonthNote.objects.filter(month__lt=cutoff.replace(day=1)).delete()[0]
    MonthNote.history.model.objects.filter(month__lt=cutoff.replace(day=1)).delete()
    # A week is kept while one of its days is in the period.
    EnteredWeek.objects.filter(week_start__lt=cutoff - timedelta(days=6)).delete()
    deleted += Shift.objects.filter(date__lt=retention_cutoff(settings.STAFF_ROTA_YEARS)).delete()[0]
    return deleted
