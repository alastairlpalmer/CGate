"""
Utility functions for invoice formatting and grouping.
"""

import csv
import re
from collections import OrderedDict
from datetime import date
from decimal import Decimal, InvalidOperation

from django.utils import timezone


def _format_date_win(d, include_year=False):
    """Windows-compatible date formatting (no %-d support)."""
    day = d.day
    month_abbr = d.strftime('%b')
    if include_year:
        return f"{day} {month_abbr} {d.year}"
    return f"{day} {month_abbr}"


def format_date_short(d):
    """Format date as '6 Nov' (no leading zero, no year)."""
    if not hasattr(d, 'strftime'):
        return str(d)
    return _format_date_win(d, include_year=False)


def format_date_short_year(d):
    """Format date as '3 Jan 2026' (no leading zero, with year)."""
    if not hasattr(d, 'strftime'):
        return str(d)
    return _format_date_win(d, include_year=True)


def group_line_items_by_horse(line_items):
    """Group InvoiceLineItem queryset by horse.

    Returns list of dicts:
        {
            'horse': Horse instance (or None),
            'horse_name': str,
            'items': [item, ...] (livery first, then extras sorted by date),
            'subtotal': Decimal,
        }
    """
    groups = OrderedDict()

    for item in line_items:
        horse_id = item.horse_id
        if horse_id not in groups:
            groups[horse_id] = {
                'horse': item.horse,
                'horse_name': item.horse.name if item.horse else 'Other Charges',
                'items': [],
                'subtotal': Decimal('0.00'),
            }
        groups[horse_id]['items'].append(item)
        groups[horse_id]['subtotal'] += item.line_total

    # Sort items within each group: livery first, then extras by charge date
    for group in groups.values():
        livery = [i for i in group['items'] if i.line_type == 'livery']
        extras = [i for i in group['items'] if i.line_type != 'livery']
        # Sort extras by charge date if available. The key must be
        # type-stable: a line whose charge was deleted (charge=None) used to
        # sort by pk, and comparing int with date raised TypeError — a 500
        # on the invoice page and its PDF.
        extras.sort(key=lambda i: (i.charge.date if i.charge else date.min, i.pk))
        group['items'] = livery + extras
        # Group-level share label only when every line carries the same
        # fractional share — mixed groups (50% livery + 100% direct charge)
        # rely on per-line share notes instead of a misleading header.
        shares = {i.share_percentage for i in group['items']}
        group['share_label'] = (
            f"({next(iter(shares)):g}% share)"
            if len(shares) == 1 and next(iter(shares)) < 100 else ''
        )

    # Horses in name order, so the reader finds a horse where they expect
    # it (UX plan C5). Numbers sort as numbers ("Star 2" before "Star 10"),
    # and the lines with no horse come last.
    return sorted(groups.values(), key=_horse_group_key)


def _horse_group_key(group):
    if group['horse'] is None:
        return (1, [])
    parts = re.split(r'(\d+)', group['horse_name'].casefold())
    return (0, [(0, int(p), '') if p.isdigit() else (1, 0, p) for p in parts])


def group_preview_charges_by_horse(all_charges):
    """Group preview charge dicts by horse for preview template.

    Returns list of dicts:
        {
            'horse': Horse instance,
            'horse_name': str,
            'charges': [charge_dict, ...],
            'subtotal': Decimal,
        }
    """
    groups = OrderedDict()

    for charge in all_charges:
        horse = charge.get('horse')
        horse_id = horse.pk if horse else None
        if horse_id not in groups:
            groups[horse_id] = {
                'horse': horse,
                'horse_name': horse.name if horse else 'Other Charges',
                'charges': [],
                'subtotal': Decimal('0.00'),
            }
        groups[horse_id]['charges'].append(charge)
        groups[horse_id]['subtotal'] += charge['amount']

    return list(groups.values())


XERO_CSV_HEADERS = [
    '*ContactName', 'EmailAddress',
    'POAddressLine1', 'POAddressLine2', 'POAddressLine3', 'POAddressLine4',
    'POCity', 'PORegion', 'POPostalCode', 'POCountry',
    '*InvoiceNumber', 'Reference',
    '*InvoiceDate', '*DueDate', 'Total',
    'InventoryItemCode', '*Description', '*Quantity', '*UnitAmount',
    'Discount', '*AccountCode', '*TaxType', 'TaxAmount',
    'TrackingName1', 'TrackingOption1', 'TrackingName2', 'TrackingOption2',
    'Currency', 'BrandingTheme',
]


class UnsupportedVatRateError(ValueError):
    """An invoice whose VAT rate has no Xero tax code, so it cannot export."""


# The only two rates that map. Decimal compares and hashes by value, so
# 20.00 and 20 are the same key.
XERO_TAX_TYPES = {
    Decimal('0'): 'No VAT',
    Decimal('20'): '20% (VAT on Income)',
}


def xero_tax_type(invoice):
    """The Xero tax code for an invoice's snapshotted VAT rate.

    Anything else is refused rather than labelled. Calling a 5% invoice
    '20% (VAT on Income)' makes Xero raise a receivable for a VAT figure the
    owner was never sent. ``BusinessSettingsForm.clean_vat_rate`` blocks
    other rates at the settings page and
    ``xero_integration.services.build_xero_invoice_payload`` refuses them on
    the API path; the Django admin can still write one, and an invoice
    created before that validator existed keeps its own snapshot — so the
    CSV export checks for itself rather than trusting the setting.
    """
    try:
        return XERO_TAX_TYPES[Decimal(invoice.vat_rate)]
    except (KeyError, InvalidOperation, TypeError, ValueError):
        raise UnsupportedVatRateError(
            f"Invoice {invoice.invoice_number} has VAT rate "
            f"{invoice.vat_rate}% — only 0% and 20% map to Xero tax codes, "
            "so it cannot be exported. Correct the rate first."
        )


# Columns holding text a person typed. A spreadsheet treats a cell starting
# with one of CSV_FORMULA_PREFIXES as a formula, so an owner named
# '=HYPERLINK("http://elsewhere","click")' runs when the accountant opens
# the export in Excel or Sheets on the way to Xero. Numeric columns are
# deliberately not in this set: a credit's '-5.00' must stay a number.
CSV_TEXT_HEADERS = frozenset({
    '*ContactName', 'EmailAddress',
    'POAddressLine1', 'POAddressLine2', 'POAddressLine3', 'POAddressLine4',
    'POCity', 'PORegion', 'POPostalCode', 'POCountry',
    '*InvoiceNumber', 'Reference', '*Description',
    'InventoryItemCode', 'TrackingName1', 'TrackingOption1',
    'TrackingName2', 'TrackingOption2', 'BrandingTheme',
})
CSV_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def _csv_safe(value):
    """Stop a text cell being read as a formula.

    A leading apostrophe is the usual fix: spreadsheets show the rest as
    plain text. It stays visible in the exported value, which is the right
    trade — a name that needed it is worth someone looking at.
    """
    text = '' if value is None else str(value)
    if text.startswith(CSV_FORMULA_PREFIXES):
        return "'" + text
    return text


def _parse_address_lines(address_text):
    """Split an address into up to 4 lines."""
    if not address_text:
        return ['', '', '', '']
    lines = [l.strip() for l in address_text.strip().split('\n') if l.strip()]
    while len(lines) < 4:
        lines.append('')
    return lines[:4]


def sales_account_code(invoice):
    """The Xero account that the invoice's sales go to."""
    return invoice.business.sales_account_code if invoice.business else '200'


def invoice_to_xero_rows(invoice, account_code=None):
    """Convert an invoice to Xero-compatible CSV rows.

    Returns a list of dicts, one per line item. Contact/invoice metadata
    appears on the first row only.
    """
    # Tax type follows the invoice's snapshotted VAT rate, so what Xero adds
    # on import always matches what the PDF/detail page showed the owner.
    # Line totals are net; Xero applies the VAT itself. A rate with no Xero
    # code raises UnsupportedVatRateError rather than exporting a wrong one.
    tax_type = xero_tax_type(invoice)
    account_code = account_code or sales_account_code(invoice)

    address_lines = _parse_address_lines(invoice.owner.address)

    # Prefetched by the CSV export (one query for every invoice instead of
    # one per invoice); fetched here otherwise.
    prefetched = getattr(invoice, '_prefetched_objects_cache', {}).get('line_items')
    if prefetched is not None:
        line_items = list(prefetched)
    else:
        line_items = list(
            invoice.line_items.select_related('horse', 'charge')
            .order_by('line_type', 'description')
        )

    # Xero rounds VAT per line on import; the app computes it once on the
    # subtotal, so multi-line invoices with odd pennies can disagree with the
    # stated Total by 1p (and Xero flags the row). Export explicit per-line
    # TaxAmounts that sum exactly to the invoice's VAT.
    tax_amounts = {}
    if invoice.vat_rate > 0 and line_items:
        rate = invoice.vat_rate / Decimal('100')
        allocated = Decimal('0.00')
        for item in line_items[:-1]:
            net = item.line_total
            if net is None:
                net = (item.quantity * item.unit_price).quantize(Decimal('0.01'))
            tax = (net * rate).quantize(Decimal('0.01'))
            tax_amounts[item.pk] = tax
            allocated += tax
        tax_amounts[line_items[-1].pk] = invoice.vat_amount - allocated

    rows = []

    for idx, item in enumerate(line_items):
        row = {h: '' for h in XERO_CSV_HEADERS}

        # Xero groups an invoice's lines by these columns, and its import
        # needs the starred ones on every line: on the first line only, a
        # second line (vet after livery) had no invoice to belong to.
        row['*ContactName'] = invoice.owner.name
        row['*InvoiceNumber'] = invoice.invoice_number
        row['Reference'] = invoice.accounting_reference
        row['*InvoiceDate'] = timezone.localtime(invoice.created_at).strftime('%d/%m/%Y')
        row['*DueDate'] = invoice.due_date_if_sent_today().strftime('%d/%m/%Y')
        if idx == 0:
            row['EmailAddress'] = invoice.owner.billing_email or ''
            row['POAddressLine1'] = address_lines[0]
            row['POAddressLine2'] = address_lines[1]
            row['POAddressLine3'] = address_lines[2]
            row['POAddressLine4'] = address_lines[3]
            row['Total'] = str(invoice.total)

        # With the horse's name: Xero lists the lines without the horse
        # headings the invoice PDF has.
        row['*Description'] = item.description_with_horse
        # Xero derives each line's amount as Quantity x UnitAmount. For livery
        # lines, quantity/unit_price are days/full-daily-rate, whose product is
        # the FULL charge — not this owner's (possibly fractional) share. The
        # correct amount owed is the already-split line_total, so export it as a
        # single unit to guarantee the exported figure matches the invoice.
        line_total = item.line_total
        if line_total is None:
            line_total = (item.quantity * item.unit_price).quantize(Decimal('0.01'))
        row['*Quantity'] = '1'
        row['*UnitAmount'] = str(line_total)
        row['*AccountCode'] = account_code
        row['*TaxType'] = tax_type
        if item.pk in tax_amounts:
            row['TaxAmount'] = str(tax_amounts[item.pk])
        row['Currency'] = 'GBP'

        rows.append({
            key: _csv_safe(value) if key in CSV_TEXT_HEADERS else value
            for key, value in row.items()
        })

    return rows


def write_xero_csv(invoices, output):
    """Write Xero-compatible CSV for one or more invoices to a file-like object."""
    writer = csv.DictWriter(output, fieldnames=XERO_CSV_HEADERS)
    writer.writeheader()

    if not hasattr(invoices, '__iter__'):
        invoices = [invoices]

    for invoice in invoices:
        rows = invoice_to_xero_rows(invoice)
        for row in rows:
            writer.writerow(row)
