"""Report the legacy dated ownership table (core.models.HorseOwnership).

Nothing in the app reads or writes this table now, and its rows were
never copied into the ownership shares. Run this before any change to it
(docs/OWNERSHIP_WITH_DATES_PLAN.md): it says how many rows there are,
which agree with the shares as they are now, and which are the only
record of an ownership.

    python manage.py check_legacy_ownership
    python manage.py check_legacy_ownership --csv legacy-ownership.csv

It reads only. Nothing is changed.
"""

import csv

from django.core.management.base import BaseCommand

from core.models import HorseOwnership, OwnershipShare
from organisations.commands import YardCommandMixin

# What a row says about the shares as they are now.
SAME = 'Same as the current share'
DIFFERENT_SHARE = 'Owner has a current share, at a different percentage'
ENDED = 'Ended: history only'
ONLY_RECORD = 'Not in the current shares: only record'


def classify(row, current):
    """``current`` is {(horse id, owner id): share %} for every share."""
    share = current.get((row.horse_id, row.owner_id))
    if row.effective_to is not None:
        return ENDED
    if share is None:
        return ONLY_RECORD
    return SAME if share == row.share_percentage else DIFFERENT_SHARE


class Command(YardCommandMixin, BaseCommand):
    help = 'Report the legacy dated ownership rows (HorseOwnership). Reads only.'

    def add_arguments(self, parser):
        parser.add_argument('--csv', metavar='FILE', help='Also write every row to this CSV file.')

    def handle(self, *args, **options):
        rows = list(
            HorseOwnership.objects.select_related('horse', 'owner')
            .order_by('horse__name', 'effective_from', 'pk')
        )
        if not rows:
            self.stdout.write('The legacy ownership table is empty. Nothing to keep or move.')
            return
        current = {
            (s.horse_id, s.owner_id): s.share_percentage
            for s in OwnershipShare.objects.all()
        }
        counts = {}
        lines = []
        for row in rows:
            verdict = classify(row, current)
            counts[verdict] = counts.get(verdict, 0) + 1
            lines.append([
                row.pk, row.horse.name, row.owner.name, row.share_percentage,
                row.effective_from, row.effective_to or '', row.is_billing_contact, verdict,
            ])

        self.stdout.write(f'{len(rows)} legacy ownership row{"s" if len(rows) != 1 else ""}:')
        for verdict in (SAME, DIFFERENT_SHARE, ENDED, ONLY_RECORD):
            if counts.get(verdict):
                self.stdout.write(f'  {counts[verdict]:5d}  {verdict}')
        for line in lines:
            if line[-1] in (DIFFERENT_SHARE, ONLY_RECORD):
                self.stdout.write(
                    f'  #{line[0]} {line[1]}: {line[2]} {line[3]}% from {line[4]} — {line[-1]}')

        if options.get('csv'):
            with open(options['csv'], 'w', newline='', encoding='utf-8') as handle:
                writer = csv.writer(handle)
                writer.writerow(['Row', 'Horse', 'Owner', 'Share %', 'From', 'To',
                                 'Billing contact', 'Compared with the current shares'])
                writer.writerows(lines)
            self.stdout.write(f'Wrote {len(lines)} rows to {options["csv"]}.')
