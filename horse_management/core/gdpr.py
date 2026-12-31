"""Personal data about horse owners: export it, erase it, and stop keeping
it longer than the yard needs to (UK GDPR articles 15, 17 and 5(1)(e)).

Three operations:

* ``export_owner`` — everything held about one owner, as a ZIP of CSV files
  plus their uploaded documents (a subject access request).
* ``erase_contact_details`` — a request to be forgotten, for an archived
  owner. Removes email, phone, notes, account code, the picture and every
  document, from the live row **and** from the record history, and the notes on
  their ownership shares. Name and postal
  address stay, because they are on invoices that the yard must keep for
  ``OWNER_RETENTION_YEARS`` (HMRC: six years) and UK GDPR article
  17(3)(b) allows keeping what a legal duty requires.
* ``anonymise_owner`` — replaces the name and address too, and removes the
  Xero contact link. Done by ``apply_retention`` once the newest invoice
  is older than the retention period, or by hand when there are no
  invoices to keep.

Not reached by this code, and written down in docs/DATA_RETENTION.md:
off-site backups (they age out under their own retention), Xero (a
separate system), and emails already sent.
"""

from __future__ import annotations

import io
import logging
import zipfile
from datetime import date, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .csv_export import csv_bytes

logger = logging.getLogger(__name__)

# Fields on Owner that hold personal data, by what may be kept.
# email_bounce_reason too: a mail server's bounce text usually quotes the
# address it refused.
CONTACT_FIELDS = ('email', 'invoice_email', 'updates_email', 'phone', 'notes', 'account_code',
                  'email_bounce_reason', 'email_bounced_address')
INVOICE_FIELDS = ('name', 'address')


def anonymous_name(owner) -> str:
    return f'Former owner #{owner.pk}'


def owner_label(owner) -> str:
    """How the audit trail names an owner: never by their name."""
    return f'Owner #{owner.pk}'


# ── Export ───────────────────────────────────────────────────────────────────

def export_owner(owner) -> bytes:
    """A ZIP of everything held about ``owner``."""
    from billing.models import ExtraCharge
    from invoicing.models import Payment

    from .models import Document, OwnershipShare, Placement

    files = {}
    files['owner.csv'] = csv_bytes(
        ['Name', 'Email', 'Send invoices to', 'Send updates to', 'Phone', 'Prefers', 'Address',
         'Account code', 'Notes', 'Archived', 'Created', 'Has a sign-in'],
        [[owner.name, owner.email, owner.invoice_email, owner.updates_email, owner.phone,
          owner.get_preferred_channel_display(), owner.address, owner.account_code,
          owner.notes, owner.is_archived, owner.created_at, bool(owner.user_id)]],
    )
    files['owner_history.csv'] = csv_bytes(
        ['Changed at', 'Change', 'Name', 'Email', 'Phone', 'Address', 'Notes'],
        [[h.history_date, {'+': 'Created', '~': 'Changed', '-': 'Deleted'}.get(h.history_type, ''),
          h.name, h.email, h.phone, h.address, h.notes]
         for h in owner.history.order_by('history_date')],
    )
    files['horses_owned.csv'] = csv_bytes(
        ['Horse', 'Share %', 'Primary contact', 'Notes'],
        [[s.horse.name, s.share_percentage, s.is_primary_contact, s.notes]
         for s in OwnershipShare.objects.filter(owner=owner).select_related('horse')],
    )
    # The legacy dated table (core.models.HorseOwnership): nothing shows it
    # in the app, but it is held, so a subject access request includes it.
    files['earlier_ownership.csv'] = csv_bytes(
        ['Horse', 'Share %', 'From', 'To', 'Billing contact', 'Notes'],
        [[o.horse.name, o.share_percentage, o.effective_from, o.effective_to,
          o.is_billing_contact, o.notes]
         for o in owner.horse_ownerships.select_related('horse').order_by('effective_from')],
    )
    files['stays.csv'] = csv_bytes(
        ['Horse', 'Location', 'From', 'To', 'Rate'],
        [[p.horse.name, str(p.location), p.start_date, p.end_date, str(p.rate_type or '')]
         for p in Placement.objects.filter(owner=owner).select_related('horse', 'location', 'rate_type')
         .order_by('start_date')],
    )
    invoices = list(owner.invoices.order_by('period_start'))
    files['invoices.csv'] = csv_bytes(
        ['Number', 'From', 'To', 'Net', 'VAT', 'Total', 'Status', 'Due'],
        [[i.invoice_number, i.period_start, i.period_end, i.subtotal, i.vat_amount,
          i.total, i.status_label, i.due_date] for i in invoices],
    )
    files['payments.csv'] = csv_bytes(
        ['Invoice', 'Date', 'Amount', 'Method', 'Reference', 'Voided'],
        [[p.invoice.invoice_number, p.date, p.amount, p.get_method_display(), p.reference,
          p.is_voided]
         for p in Payment.all_objects.filter(invoice__owner=owner).select_related('invoice')
         .order_by('date')],
    )
    files['client_credit.csv'] = csv_bytes(
        ['Date', 'Amount', 'From', 'Reference', 'Notes', 'Removed'],
        [[c.date, c.amount, c.get_source_display(), c.reference, c.notes, bool(c.voided_at)]
         for c in owner.client_credits.all()],
    )
    files['charges.csv'] = csv_bytes(
        ['Date', 'Horse', 'Type', 'Description', 'Amount', 'Invoiced'],
        [[c.date, c.horse.name, c.get_charge_type_display(), c.description, c.amount, c.invoiced]
         for c in ExtraCharge.all_objects.filter(owner=owner).select_related('horse').order_by('date')],
    )
    from owner_updates.privacy import EXPORT_HEADER, export_rows
    files['owner_updates.csv'] = csv_bytes(EXPORT_HEADER, export_rows(owner))
    # all_objects: a document in Recently Deleted is still held (for 30
    # days), so a subject access request must include it.
    documents = list(Document.all_objects.filter(owner=owner))
    # Documents filed on the owner's horses (an insurance policy, a vet
    # certificate in their name) are about them too. They were left out.
    documents += [d for d in _horse_documents(owner) if d not in documents]
    files['documents.csv'] = csv_bytes(
        ['Title', 'Type', 'Expires', 'Added', 'File in this ZIP'],
        [[d.title, d.get_doc_type_display(), d.expiry_date, d.uploaded_at,
          f'documents/{d.pk}-{_basename(d.file.name)}' if d.file else '']
         for d in documents],
    )

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('README.txt', _readme(owner))
        for name, data in files.items():
            archive.writestr(name, data)
        for d in documents:
            if not d.file:
                continue
            try:
                with d.file.open('rb') as fh:
                    archive.writestr(f'documents/{d.pk}-{_basename(d.file.name)}', fh.read())
            except (FileNotFoundError, OSError):
                logger.warning('Export: file for document %s is missing from storage.', d.pk)
        if owner.picture:
            try:
                with owner.picture.open('rb') as fh:
                    archive.writestr('picture.jpg', fh.read())
            except (FileNotFoundError, OSError):
                logger.warning('Export: the picture of owner %s is missing from storage.', owner.pk)
    return buffer.getvalue()


def _basename(name: str) -> str:
    return name.rsplit('/', 1)[-1]


def _readme(owner) -> str:
    return (
        f'Personal data held about {owner.name}, exported {timezone.localdate():%d %B %Y}.\n\n'
        'owner.csv          Contact details as they are now.\n'
        'owner_history.csv  Earlier versions of those details.\n'
        'horses_owned.csv   Horses and ownership shares.\n'
        'earlier_ownership.csv  Dated ownership records from an older part of the system.\n'
        'stays.csv          Where each horse was kept, and at what rate.\n'
        'invoices.csv       Invoices.\n'
        'payments.csv       Payments recorded against those invoices.\n'
        'charges.csv        Extra charges (vet, farrier and similar).\n'
        'owner_updates.csv  The updates about their horses that were emailed to them.\n'
        'documents.csv      Uploaded documents. The files are in documents/.\n'
        'picture.jpg        The picture or logo beside their name, if the yard added one.\n'
    )


# ── Erase ────────────────────────────────────────────────────────────────────

class ErasureRefused(Exception):
    pass


def erase_blockers(owner) -> list[str]:
    if not owner.is_archived:
        return ["Archive this owner first. An owner with horses on the yard still needs their contact details."]
    return []


@transaction.atomic
def erase_contact_details(owner, user=None) -> None:
    """Remove what the yard does not need to keep: see the module docstring."""
    from .models import AuditEvent

    blockers = erase_blockers(owner)
    if blockers:
        raise ErasureRefused(' '.join(blockers))
    _clear(owner, CONTACT_FIELDS)
    _clear_share_notes(owner)
    _unlink_sign_in(owner)
    _delete_documents(owner)
    _delete_picture(owner)
    _forget_owner_updates(owner)
    _record(owner, AuditEvent.Action.OWNER_ERASED, user, 'Contact details and documents erased')


@transaction.atomic
def anonymise_owner(owner, user=None, reason='') -> None:
    """Remove the name and address as well, and the Xero contact link."""
    from .models import AuditEvent

    blockers = erase_blockers(owner)
    if blockers:
        raise ErasureRefused(' '.join(blockers))
    _clear(owner, CONTACT_FIELDS + INVOICE_FIELDS)
    _clear_share_notes(owner)
    _unlink_sign_in(owner)
    _delete_documents(owner)
    _delete_picture(owner)
    _forget_owner_updates(owner)
    from xero_integration.models import XeroContactMapping, XeroFoundInvoice
    XeroContactMapping.objects.filter(owner=owner).delete()
    XeroFoundInvoice.objects.filter(owner=owner).delete()
    _record(owner, AuditEvent.Action.OWNER_ANONYMISED, user, reason or 'Name, address and contact details removed')


def _clear(owner, fields) -> None:
    blank = {f: '' for f in fields}
    if 'email_bounce_reason' in fields:
        blank['email_bounced_at'] = None
    if 'name' in fields:
        blank['name'] = anonymous_name(owner)
    for field, value in blank.items():
        setattr(owner, field, value)
    # Not a tracked change: the history row it would add is exactly the
    # kind of copy being removed.
    owner.skip_history_when_saving = True
    owner.save(update_fields=list(blank))
    _clear_invoice_copies(owner, blank)


def _forget_owner_updates(owner) -> None:
    """Their links to the horses' updates stop, and the address each
    update went to is taken out (owner_updates.privacy)."""
    from owner_updates.privacy import forget
    forget(owner)


def _unlink_sign_in(owner) -> None:
    """An erased owner is no longer tied to a sign-in (Owner.user). The
    account itself is a staff matter: Settings, Users."""
    if owner.user_id:
        type(owner).objects.filter(pk=owner.pk).update(user=None)
        owner.user = None


def _clear_share_notes(owner) -> None:
    """Free-text notes on the owner's shares ("paid by her brother"), in
    the current and the legacy ownership tables. Notes like the owner's
    own, so they go with them."""
    owner.ownership_shares.exclude(notes='').update(notes='')
    owner.horse_ownerships.exclude(notes='').update(notes='')


def _clear_invoice_copies(owner, blank) -> None:
    """The same change in the owner details kept on issued invoices
    (Invoice.issue_snapshot), which are another copy of them."""
    from invoicing.models import Invoice

    for invoice in Invoice.objects.filter(owner=owner, issuer__isnull=False).only('pk', 'issuer'):
        kept = dict(invoice.issuer)
        bill_to = kept.get('bill_to')
        if not isinstance(bill_to, dict):
            continue
        changed = {field: value for field, value in blank.items() if field in bill_to}
        if changed:
            kept['bill_to'] = {**bill_to, **changed}
            Invoice.objects.filter(pk=invoice.pk).update(issuer=kept)
    del owner.skip_history_when_saving
    # Earlier versions of the row hold the same details.
    owner.history.update(**blank)


def delete_documents(owner) -> None:
    """Delete every document of the owner and its file, Recently Deleted too."""
    _delete_documents(owner)


def _horse_ids(owner, sole_only=False):
    """Horses the owner has, or had, a share or a stay of.

    ``sole_only``: only the horses no other owner ever had a share or a
    stay of, and that are no longer on the yard. Their documents can only
    be about this owner.
    """
    from .models import OwnershipShare, Placement

    ids = set(OwnershipShare.objects.filter(owner=owner).values_list('horse_id', flat=True))
    ids |= set(Placement.objects.filter(owner=owner).values_list('horse_id', flat=True))
    if not sole_only or not ids:
        return ids
    shared = set(
        OwnershipShare.objects.filter(horse_id__in=ids).exclude(owner=owner).values_list('horse_id', flat=True)
    ) | set(
        Placement.objects.filter(horse_id__in=ids).exclude(owner=owner).values_list('horse_id', flat=True)
    )
    from .models import Horse
    still_here = set(Horse.objects.filter(pk__in=ids, is_active=True).values_list('pk', flat=True))
    return ids - shared - still_here


def _horse_documents(owner, sole_only=False):
    """Documents filed on the owner's horses, not on another owner."""
    from django.db.models import Q

    from .models import Document

    return list(
        Document.all_objects.filter(horse_id__in=_horse_ids(owner, sole_only=sole_only))
        .filter(Q(owner__isnull=True) | Q(owner=owner))
    )


def _delete_documents(owner) -> None:
    from .models import Document

    # Also the documents of horses that only this owner ever had and that
    # have left: nobody else's data is in them. A horse another owner has
    # or had keeps its documents (a passport goes with the horse).
    documents = list(Document.all_objects.filter(owner=owner))
    documents += [d for d in _horse_documents(owner, sole_only=True) if d not in documents]
    for document in documents:
        if document.file:
            try:
                document.file.delete(save=False)
            except Exception:
                logger.exception('Erase: could not delete the file of document %s', document.pk)
        document.delete()


def delete_picture(owner) -> None:
    """The picture or logo beside the owner's name (docs/OWNER_PICTURES.md):
    it can be a photo of the person. The file goes when the change is saved."""
    _delete_picture(owner)


def _delete_picture(owner) -> None:
    from .views.owner_picture import remove_picture

    try:
        remove_picture(owner)
    except Exception:
        logger.exception('Erase: could not delete the picture of owner %s', owner.pk)


def _record(owner, action, user, detail) -> None:
    from . import audit

    audit.record(action, actor=user, detail=f'{owner_label(owner)}: {detail}')


# ── Retention ────────────────────────────────────────────────────────────────

def retention_cutoff() -> date:
    years = settings.OWNER_RETENTION_YEARS
    today = timezone.localdate()
    try:
        return today.replace(year=today.year - years)
    except ValueError:  # 29 February
        return today.replace(year=today.year - years, day=28)


def owners_past_retention():
    """Archived owners whose newest invoice (or archive date, with no
    invoices) is older than the retention period, not yet anonymised."""
    from django.db.models import Max, Q

    from .models import Owner

    cutoff = retention_cutoff()
    return (
        Owner.objects.archived()
        .annotate(last_period=Max('invoices__period_end'))
        .filter(
            Q(last_period__lt=cutoff)
            | Q(last_period__isnull=True, archived_at__date__lt=cutoff),
        )
        .exclude(name__startswith='Former owner #')
    )


def apply_retention() -> dict:
    """Anonymise owners past retention, drop old account events, and
    delete staff who left more than STAFF_RETENTION_YEARS ago and hours
    older than STAFF_RECORDS_YEARS (staff/gdpr.py)."""
    from .models import AuditEvent

    anonymised = 0
    for owner in owners_past_retention():
        anonymise_owner(owner, reason=f'Retention: {settings.OWNER_RETENTION_YEARS} years after the last invoice')
        anonymised += 1
    event_cutoff = timezone.now() - timedelta(days=settings.AUDIT_EVENT_RETENTION_DAYS)
    events, _ = AuditEvent.objects.filter(created_at__lt=event_cutoff).delete()
    from staff.gdpr import apply_hours_retention
    from staff.gdpr import apply_retention as apply_staff_retention
    result = {
        'owners_anonymised': anonymised, 'audit_events_deleted': events,
        'staff_deleted': apply_staff_retention(),
        'staff_hours_deleted': apply_hours_retention(),
    }
    logger.info('Retention: %s', result)
    return result
