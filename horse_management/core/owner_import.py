"""Import owners from a spreadsheet (the import tool, plan section 7.5).

1. Upload a CSV file (from Excel, Yardman, miStable or any spreadsheet).
2. Check: each row is new, already in the yard (same name or email, left
   out), or has a problem. Nothing is saved.
3. Import: the new owners, in one transaction, as one batch.
4. Undo: delete the batch's owners in the first 14 days, except an owner
   that has records now (a horse, a charge, an invoice).

The horses come next, with Horses, Import a file (pedigree/import_views.py):
its "Owner" column links each new horse to its owner.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 2000
UNDO_DAYS = 14

COLUMNS = ['Name', 'Email', 'Phone', 'Address', 'Invoice email', 'Account code']

# Column heading (tidied: lower case, letters and digits only) → key.
_HEADINGS = {
    'name': 'name', 'owner': 'name', 'ownername': 'name', 'fullname': 'name', 'client': 'name',
    'clientname': 'name', 'customer': 'name', 'customername': 'name', 'contact': 'name',
    'email': 'email', 'emailaddress': 'email', 'ownersemail': 'email', 'mail': 'email',
    'phone': 'phone', 'telephone': 'phone', 'tel': 'phone', 'mobile': 'phone', 'mobilephone': 'phone',
    'phonenumber': 'phone', 'contactnumber': 'phone',
    'address': 'address', 'address1': 'address', 'addressline1': 'address', 'street': 'address',
    'address2': 'address', 'addressline2': 'address', 'address3': 'address', 'town': 'address',
    'city': 'address', 'county': 'address', 'postcode': 'address', 'postalcode': 'address', 'zip': 'address',
    'invoiceemail': 'invoice_email', 'billingemail': 'invoice_email', 'accountsemail': 'invoice_email',
    'accountcode': 'account_code', 'account': 'account_code', 'accountref': 'account_code',
    'reference': 'account_code', 'xerocontact': 'account_code',
}


class ImportError_(Exception):
    """The file as a whole cannot be read."""


@dataclass
class Row:
    number: int
    values: dict = field(default_factory=dict)
    problems: list = field(default_factory=list)
    status: str = 'new'  # new, in_yard, twice, problem
    note: str = ''


def _key(text):
    return re.sub(r'[^a-z0-9]', '', (text or '').lower())


def decode(raw: bytes) -> str:
    for encoding in ('utf-8-sig', 'cp1252', 'latin-1'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ImportError_('The file cannot be read.')  # pragma: no cover - latin-1 reads any byte


def read(raw: bytes) -> tuple[list[Row], list[str]]:
    """(rows, the column headings that are not used). Raises ImportError_."""
    if len(raw) > MAX_BYTES:
        raise ImportError_('The file is larger than 2 MB. Split it into smaller files.')
    text = decode(raw)
    if not text.strip():
        raise ImportError_('The file is empty.')
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except (StopIteration, csv.Error) as error:
        raise ImportError_('The file is not a CSV file.') from error
    keys = [_HEADINGS.get(_key(heading)) for heading in header]
    if 'name' not in keys:
        raise ImportError_('The file has no "Name" column. The first row must have the column names.')
    unknown = [heading for heading, key in zip(header, keys) if key is None and heading.strip()]
    rows = []
    try:
        for number, cells in enumerate(reader, start=2):
            if not any(cell.strip() for cell in cells):
                continue
            if len(rows) >= MAX_ROWS:
                raise ImportError_(f'The file has more than {MAX_ROWS} rows. Split it into smaller files.')
            rows.append(_tidy(number, keys, cells))
    except csv.Error as error:
        raise ImportError_(f'Line {reader.line_num} cannot be read: {error}.') from error
    return rows, unknown


def _tidy(number, keys, cells):
    row = Row(number)
    address = []
    for key, cell in zip(keys, cells):
        cell = (cell or '').strip()
        if not key or not cell:
            continue
        if key == 'address':
            address.append(cell)
        elif key in ('email', 'invoice_email'):
            try:
                validate_email(cell)
            except ValidationError:
                row.problems.append(f'"{cell}" is not an email address, so it is left out.')
                continue
            row.values[key] = cell.lower()[:254]
        elif key == 'name':
            row.values['name'] = cell[:200]
        elif key == 'phone':
            row.values['phone'] = cell[:50]
        elif key == 'account_code':
            row.values['account_code'] = cell[:50]
    if address:
        row.values['address'] = '\n'.join(address)[:1000]
    if not row.values.get('name'):
        row.problems.append('No name, so this row is left out.')
        row.status = 'problem'
    return row


def check(rows):
    """Mark each row: new, already in the yard, twice in the file."""
    from .models import Owner

    names = {name.lower() for name in Owner.objects.values_list('name', flat=True)}
    emails = {email.lower() for email in Owner.objects.exclude(email='').values_list('email', flat=True)}
    seen = set()
    for row in rows:
        if row.status == 'problem':
            continue
        name = row.values['name'].lower()
        email = row.values.get('email', '')
        if name in names or (email and email in emails):
            row.status, row.note = 'in_yard', 'Already in the yard (same name or email): left out.'
        elif name in seen:
            row.status, row.note = 'twice', 'The same name is on an earlier row: left out.'
        seen.add(name)
    return rows


@transaction.atomic
def save(rows, *, user, file_name=''):
    """Make the new owners as one batch. Returns the batch."""
    from .models import Owner, OwnerImport

    made = []
    for row in check(rows):
        if row.status != 'new':
            continue
        owner = Owner(**row.values)
        owner.save()
        made.append(owner.pk)
    return OwnerImport.objects.create(created_by=user, file_name=file_name[:255], owner_ids=made)


def can_undo(batch, now=None):
    now = now or timezone.now()
    return batch.undone_at is None and now - batch.created_at <= timedelta(days=UNDO_DAYS)


@transaction.atomic
def undo(batch):
    """Delete the batch's owners that have no records. Returns (deleted, kept)."""
    from .models import Owner

    deleted, kept = 0, []
    for owner in Owner.objects.filter(pk__in=batch.owner_ids).select_for_update():
        if owner.delete_blockers():  # a horse, a stay, an invoice: it stays
            kept.append(owner.name)
            continue
        owner.delete()
        deleted += 1
    batch.undone_at = timezone.now()
    batch.save(update_fields=['undone_at'])
    return deleted, kept
