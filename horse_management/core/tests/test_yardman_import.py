"""Import from Yardman (core/yardman_import.py). The files here are made up,
in the formats of the Yardman reports."""

from datetime import date, timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core import yardman_import as y
from core.models import (
    AuditEvent, Horse, HorseNote, Location, Owner, OwnershipShare, Placement, RateType, YardmanImport,
)
from core.roles_testutils import make_admin, make_viewer

BY_NAME = (
    'HorseName,CurrentOwnership,CurrentKeepStatus\n'
    '" Comet, 13yo grey gelding, ",Ms Amy Cole since 01/09/2025,Grass Livery incl hay @£5.5 per day since 23/09/2025\n'
    '"Dot - no passport, 126yo bay/brown mare, By Starlight out of Moonbeam (Sunny)",'
    '"Cole, Ms Amy since 05/10/2024",*Away (temp) since 14/01/2025\n'
    '"Ember, Fern and Flint, 9yo chesnut horse, ",Mr Ben Hart 3.50 since 24/09/2024,'
    'Mare at grass and feed daily @£9day since 01/10/2025\n'
    '"Bella, 20yo black mare, ",Mr Ben Hart since 16/12/2024,Horse in stable @£26 per day since 01/02/2025\n'
    '"Bella, 8yo bay mare, ",Mrs Cara Lee since 16/12/2024,Grass livery Including Hay £3.5 pd since 01/02/2025\n'
    '"Ghost, 5yo roan colt, ", since 20/04/2023,*Away (temp)\n'
)
BY_LOCATION = (
    'SinceDate,Location,Box,Horse,Owners,Description,Breeding\n'
    '23-Sep-25,Hill Farm - Top Field,,Comet, Ms Amy Cole, 13yo grey gelding, \n'
    '24-Feb-25,Hill Farm - Top Field,,Dot - no passport," Cole, Ms Amy", 126yo bay mare, \n'
    '4-Nov-25,Brook Bottom field,,"Ember, Fern and Flint", Mr Ben Hart, 9yo chesnut horse, \n'
    '1-Feb-25,Brook Stables,B4,Bella, Mr Ben Hart, 20yo black mare, \n'
    '1-Feb-25,Brook Bottom field,,Bella, Mrs Cara Lee, 8yo bay mare, \n'
    '20-Apr-23,(unspecified),,Ghost, , 5yo roan colt, \n'
    '20-Apr-23,Brook Bottom field,,Stranger, Mr Nobody, 5yo bay mare, \n'
)
HOLDINGS = (
    'OwnerName,HorseName,SexColour,Owned,TrainingFee\n'
    '"Cole, Ms Amy",Comet,13yo gr g,60.00,5.50 perDay\n'
    ',Dot - no passport,126yo b m,100.00,\n'
    '"Hart, Mr Ben",Comet,13yo gr g,40.00,\n'
    ',"Ember, Fern and Flint",9yo ch h,100.00,\n'
    ',Bella,20yo bl m,100.00,\n'
    '"Lee, Mrs Cara",Bella,8yo b m,100.00,\n'
)
KEEP_HISTORY = (
    'Horse,KeepDates,Keep,Comments\n'
    'Comet,Since 23/09/2025,Grass Livery incl hay @£5.5 per day (83 days),\n'
    ',24/02/2025 to 22/09/2025,*Away (temp) (210 days),in for handling\n'
    'Old Timer,Since 01/01/2024,Grass Livery incl hay £4.725 per day (5 days),\n'
)
INVOICE_PERIOD = (
    'Yard,KeepRatesFrom,DateRun,Horse,InvoiceHorse,ArrivalDate,DepartureDate,KeepStatus,From,To,KeepRate,NoDays,NetAmount,Owner\n'
    'HILL FARM,01/11/25 : 31/12/25,15/12/25,"Ember, Fern and Flint",No,09/09/25,,Mare at grass and feed daily @£9day,'
    '01/10/25,31/12/25,9,92,828,Mr Ben Hart\n'
    'HILL FARM,01/11/25 : 31/12/25,15/12/25,Gone Girl,Yes,09/09/25,,Grass Livery incl hay @£5.5 per day,'
    '09/09/25,23/02/25,5.5,115,632.5,Ms Amy Cole\n'
    'HILL FARM,01/11/25 : 31/12/25,15/12/25, ,Yes, ,24/02/25,*Gone,24/02/25,,,,,Ms Amy Cole\n'
)

ALL = [
    ('horses-by-name-simple.csv', BY_NAME.encode('cp1252')),
    ('horses-by-location.csv', BY_LOCATION.encode()),
    ('ownerholdings-by-owner.csv', HOLDINGS.encode()),
    ('horses-keep-history.csv', KEEP_HISTORY.encode('cp1252')),
    ('horses-keep-history-by-invoice-period.csv', INVOICE_PERIOD.encode('cp1252')),
]


def horse(data, name, owner=None):
    found = [h for h in data['horses'] if h['name'] == name
             and (owner is None or h['owners'][0][0] == owner)]
    assert len(found) == 1, found
    return found[0]


class CellTests(TestCase):

    def test_owner_names(self):
        self.assertEqual(y.owner_name('Hine, Mr  Andrew'), 'Mr Andrew Hine')
        self.assertEqual(y.owner_name('Mr Mikey Howe 3.50'), 'Mr Mikey Howe')
        self.assertEqual(y.owner_name('Mr Antonino Menard 4.72 incl vat'), 'Mr Antonino Menard')
        self.assertEqual(y.owner_name('Bliss, mrs Sarah'), 'Mrs Sarah Bliss')
        self.assertEqual(y.owner_name('Clarkin, Nina and JP'), 'Nina and JP Clarkin')
        self.assertEqual(y.owner_name(' '), '')
        self.assertEqual(y.owner_key('Mr Andrew Hine'), y.owner_key('Hine, Andrew'))

    def test_keeps(self):
        cases = {
            'Grass Livery incl hay @£5.5 per day': ('Grass Livery incl hay', '5.50'),
            'Horse grazing incl hay@ £6 per day': ('Horse grazing incl hay', '6.00'),
            'Mare at grass and feed daily @£9day': ('Mare at grass and feed daily', '9.00'),
            'Grass livery Including Hay £3.5 pd': ('Grass livery Including Hay', '3.50'),
            'Mare and Foal in stable @ £26.25/day': ('Mare and Foal in stable', '26.25'),
            'Mare and foal at grass including feed @£11': ('Mare and foal at grass including feed', '11.00'),
            'Grass Livery incl hay £4.725 per day (43 days)': ('Grass Livery incl hay', '4.73'),
            'Yearling in stable incl handling@ £26/day': ('Yearling in stable incl handling', '26.00'),
        }
        for text, (name, rate) in cases.items():
            keep = y.parse_keep(text)
            self.assertEqual((keep['name'], keep['rate']), (name, rate), text)
        self.assertTrue(y.parse_keep('*Away (temp) (210 days)')['away'])
        self.assertTrue(y.parse_keep('*Gone')['gone'])

    def test_descriptions(self):
        self.assertEqual(y.parse_description('13yo grey gelding'), {'age': 13, 'color': 'grey', 'sex': 'gelding'})
        self.assertEqual(y.parse_description('126yo b/br h'), {'age': None, 'color': 'bay', 'sex': 'stallion'})
        self.assertEqual(y.parse_description('chesnut gelding'), {'age': None, 'color': 'chestnut', 'sex': 'gelding'})
        self.assertEqual(y.parse_description('4yo unknown colt')['sex'], 'colt')
        self.assertIsNone(y.parse_description('Fern and Flint'))

    def test_horse_cell_with_a_comma_in_the_name(self):
        cell = y.parse_horse_cell('Heidi and Jubilee, now just heidi, 23yo bay mare, By X out of Y')
        self.assertEqual(cell['raw_name'], 'Heidi and Jubilee, now just heidi')
        self.assertEqual(cell['breeding'], 'By X out of Y')
        self.assertEqual(y.parse_breeding('By jaguar mail out of herah (heraldik)'), ('jaguar mail', 'herah'))
        self.assertEqual(y.parse_breeding('Out of JESS'), ('', 'JESS'))

    def test_locations(self):
        split = y.split_locations([
            'Somerford - The Banks', 'Colgate The Big Field', 'Colgate Bottom field', ' Pegglesworth',
            'Somerford Barn',
        ])
        self.assertEqual(split['Somerford - The Banks'], ('Somerford', 'The Banks'))
        self.assertEqual(split['Colgate The Big Field'], ('Colgate', 'The Big Field'))
        self.assertEqual(split['Pegglesworth'], ('Pegglesworth', 'Pegglesworth'))
        self.assertEqual(split['Somerford Barn'], ('Somerford', 'Barn'))

    def test_dates(self):
        self.assertEqual(y.parse_date('23/09/2026'), date(2026, 9, 23))
        self.assertEqual(y.parse_date('23/09/26'), date(2026, 9, 23))
        self.assertEqual(y.parse_date('4-Nov-24'), date(2024, 11, 4))
        self.assertIsNone(y.parse_date('soon'))


class ReadTests(TestCase):

    def test_each_file_is_known_from_its_columns(self):
        data = y.read_files(ALL)
        self.assertEqual(
            [f['kind'] for f in data['files']],
            ['by_name', 'by_location', 'holdings', 'keep_history', 'invoice_period'],
        )

    def test_the_files_make_one_list_of_horses(self):
        data = y.read_files(ALL)
        self.assertEqual(len(data['horses']), 6)  # "Stranger" is in one file only
        comet = horse(data, 'Comet')
        self.assertEqual(comet['owners'], [['Ms Amy Cole', '60.00'], ['Mr Ben Hart', '40.00']])
        self.assertEqual(comet['location'], 'Hill Farm - Top Field')
        self.assertEqual(comet['keep']['rate'], '5.50')
        self.assertIn('in for handling', comet['history'][1])
        dot = horse(data, 'Dot')
        self.assertFalse(dot['has_passport'])
        self.assertEqual((dot['sire'], dot['dam'], dot['age']), ('Starlight', 'Moonbeam', None))
        ember = horse(data, 'Ember, Fern and Flint')
        self.assertEqual((ember['sex'], ember['color']), ('stallion', 'chestnut'))
        self.assertTrue(ember['not_invoiced'])
        self.assertEqual(ember['history'][0], '01/10/25 to 31/12/25: Mare at grass and feed daily @£9day (Mr Ben Hart)')
        self.assertEqual(horse(data, 'Bella', 'Mr Ben Hart')['box'], 'B4')
        self.assertEqual(horse(data, 'Bella', 'Mrs Cara Lee')['location'], 'Brook Bottom field')
        self.assertTrue(any('Stranger' in note for note in data['notes']))
        self.assertEqual(data['gone'], 2)

    def test_the_location_file_alone_is_enough(self):
        data = y.read_files([('loc.csv', BY_LOCATION.encode())])
        self.assertEqual(len(data['horses']), 7)

    def test_the_holdings_file_alone_keeps_two_horses_of_one_name(self):
        data = y.read_files([('holdings.csv', HOLDINGS.encode())])
        self.assertEqual(sorted(h['name'] for h in data['horses']),
                         ['Bella', 'Bella', 'Comet', 'Dot', 'Ember, Fern and Flint'])

    def test_files_that_cannot_be_used_are_refused(self):
        for files in (
            [],
            [('a.csv', b'Name,Email\nA,a@example.com\n')],
            [('keep.csv', KEEP_HISTORY.encode())],
            [('a.csv', BY_NAME.encode()), ('b.csv', BY_NAME.encode())],
            [('a.csv', b'')],
        ):
            with self.assertRaises(y.ImportError_):
                y.read_files(files)


class BuildTests(TestCase):

    def test_the_plan(self):
        plan = y.build(y.read_files(ALL))
        counts = plan.counts
        self.assertEqual(counts['horses'], 6)
        self.assertEqual(counts['owners'], 4)  # Amy, Ben, Cara, "Owner not known"
        self.assertEqual(counts['stays'], 6)
        ghost = next(h for h in plan.horses if h.name == 'Ghost')
        self.assertEqual(ghost.location, (y.NOT_KNOWN_SITE, y.NOT_KNOWN_LOCATION))
        self.assertEqual(ghost.rate, (y.AWAY_RATE, '0.00'))
        self.assertTrue(any('No owner' in p for p in ghost.problems))
        comet = next(h for h in plan.horses if h.name == 'Comet')
        self.assertEqual(comet.start, date(2025, 9, 23))
        self.assertEqual([p for _k, p, _m in comet.owners], [Decimal('60.00'), Decimal('40.00')])

    def test_records_in_the_yard_are_used_or_left_out(self):
        amy = Owner.objects.create(name='Amy Cole')
        Owner.objects.create(name='Cara Lee')
        comet = Horse.objects.create(name='Comet')
        OwnershipShare.objects.create(horse=comet, owner=amy, share_percentage=100)
        Horse.objects.create(name='Bella')  # two Bellas in the file: it needs the owner
        plan = y.build(y.read_files(ALL))
        statuses = {(h.name, h.owner_labels[0]): h.status for h in plan.horses}
        # In the yard, with no stay: Yardman's stay is the change.
        self.assertEqual(statuses[('Comet', 'Ms Amy Cole (60.00%)')], 'update')
        comet_plan = next(h for h in plan.horses if h.name == 'Comet')
        self.assertEqual([c[0] for c in comet_plan.changes], ['Stay'])
        self.assertEqual(statuses[('Bella', 'Mr Ben Hart')], 'new')
        self.assertEqual(plan.owners[y.owner_key('Ms Amy Cole')]['existing'], amy)

    def test_away_horses_can_be_added_as_left(self):
        plan = y.build(y.read_files(ALL), {'away': y.AWAY_LEFT})
        dot = next(h for h in plan.horses if h.name == 'Dot')
        self.assertTrue(dot.leaves)
        self.assertEqual(plan.counts['stays'], 4)

    def test_corrections(self):
        plan = y.build(y.read_files(ALL), {
            'locations': {'Brook Bottom field': ['Brook Farm', 'Bottom']},
            'rates': {'grass livery incl hay|5.50': ['Grass livery', '6']},
        })
        ember = next(h for h in plan.horses if h.name.startswith('Ember'))
        self.assertEqual(ember.location, ('Brook Farm', 'Bottom'))
        comet = next(h for h in plan.horses if h.name == 'Comet')
        self.assertEqual(comet.rate, ('Grass livery', '6.00'))


class SaveTests(TestCase):

    def setUp(self):
        self.admin = make_admin('admin')

    def batch(self, corrections=None):
        data = y.read_files(ALL)
        return YardmanImport.objects.create(created_by=self.admin, files=data['files'], data=data,
                                            corrections=corrections or {})

    def test_save_makes_the_records(self):
        batch = self.batch()
        y.save(batch, user=self.admin)
        self.assertEqual(Horse.objects.count(), 6)
        self.assertEqual(Placement.objects.filter(end_date__isnull=True).count(), 6)
        comet = Horse.objects.get(name='Comet')
        self.assertEqual(comet.color, 'grey')
        self.assertEqual(sorted(comet.ownership_shares.values_list('share_percentage', flat=True)),
                         [Decimal('40.00'), Decimal('60.00')])
        stay = comet.placements.get()
        self.assertEqual(stay.owner.name, 'Ms Amy Cole')
        self.assertEqual((stay.location.site, stay.location.name), ('Hill Farm', 'Top Field'))
        self.assertEqual((stay.rate_type.name, stay.rate_type.daily_rate), ('Grass Livery incl hay', Decimal('5.50')))
        self.assertEqual(stay.start_date, date(2025, 9, 23))
        self.assertIn('Keep history from Yardman', HorseNote.objects.get(horse=comet).text)
        stables = Location.objects.get(name='Stables')
        self.assertEqual(stables.location_type, Location.LocationType.BARN)
        self.assertEqual(RateType.objects.get(name=y.AWAY_RATE).daily_rate, Decimal('0'))
        batch.refresh_from_db()
        self.assertEqual(batch.status, YardmanImport.Status.IMPORTED)
        self.assertEqual(batch.data, {})
        self.assertEqual(batch.counts['horses'], 6)

    def test_away_as_left(self):
        y.save(self.batch({'away': y.AWAY_LEFT}), user=self.admin)
        dot = Horse.objects.get(name='Dot')
        self.assertFalse(dot.is_active)
        self.assertFalse(dot.placements.exists())
        self.assertTrue(dot.ownership_shares.exists())

    def test_a_second_import_of_the_same_files_adds_nothing(self):
        y.save(self.batch(), user=self.admin)
        plan = y.save(self.batch(), user=self.admin)
        self.assertEqual(plan.count('new'), 0)
        self.assertEqual(Horse.objects.count(), 6)
        self.assertEqual(Owner.objects.count(), 4)

    def test_undo_deletes_the_batch(self):
        existing = Owner.objects.create(name='Amy Cole')
        batch = self.batch()
        y.save(batch, user=self.admin)
        deleted, kept = y.undo(batch)
        self.assertEqual(kept, [])
        self.assertEqual(deleted['horses'], 6)
        self.assertEqual(Horse.objects.count(), 0)
        self.assertEqual(Placement.objects.count(), 0)
        self.assertEqual(list(Owner.objects.all()), [existing])  # it was in the yard before
        self.assertEqual(Location.objects.count(), 0)
        self.assertEqual(RateType.objects.count(), 0)
        self.assertFalse(y.can_undo(batch))

    def test_undo_keeps_a_horse_with_later_records(self):
        batch = self.batch()
        y.save(batch, user=self.admin)
        comet = Horse.objects.get(name='Comet')
        HorseNote.objects.create(horse=comet, text='Lost a shoe')
        _deleted, kept = y.undo(batch)
        self.assertIn('Comet', kept)
        self.assertTrue(Horse.objects.filter(name='Comet').exists())
        self.assertTrue(Owner.objects.filter(name='Ms Amy Cole').exists())  # it still has Comet
        self.assertFalse(Horse.objects.filter(name='Dot').exists())

    def test_undo_only_in_the_first_days(self):
        batch = self.batch()
        y.save(batch, user=self.admin)
        self.assertFalse(y.can_undo(batch, now=timezone.now() + timedelta(days=y.UNDO_DAYS + 1)))


class PageTests(TestCase):

    def setUp(self):
        self.admin = make_admin('admin')
        self.client.force_login(self.admin)

    def upload(self, files=ALL):
        return self.client.post(reverse('yardman_import'), {
            'files': [SimpleUploadedFile(name, raw, content_type='text/csv') for name, raw in files],
        }, follow=True)

    def test_check_correct_import_undo(self):
        response = self.upload()
        self.assertContains(response, 'data-testid="yardman-import-check"')
        self.assertContains(response, 'Hill Farm')
        self.assertEqual(Horse.objects.count(), 0)
        response = self.client.post(reverse('yardman_import_correct'), {
            'away': y.AWAY_STAY,
            'location': ['Hill Farm - Top Field'],
            'site:Hill Farm - Top Field': 'Hill',
            'name:Hill Farm - Top Field': 'Top',
            'rate': ['horse in stable|26.00'],
            'rate_name:horse in stable|26.00': 'Stable livery',
            'rate_value:horse in stable|26.00': '27.50',
        }, follow=True)
        self.assertContains(response, 'Changes saved')
        self.assertContains(response, 'Stable livery')
        self.client.post(reverse('yardman_import_save'))
        self.assertEqual(Horse.objects.count(), 6)
        self.assertTrue(Location.objects.filter(site='Hill', name='Top').exists())
        self.assertTrue(RateType.objects.filter(name='Stable livery', daily_rate=Decimal('27.50')).exists())
        self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.YARDMAN_IMPORTED).exists())
        self.assertNotIn('cgate_yardman_import', self.client.session)
        batch = YardmanImport.objects.get()
        response = self.client.get(reverse('yardman_import'))
        self.assertContains(response, 'data-testid="yardman-import-undo"')
        self.client.post(reverse('yardman_import_undo', args=[batch.pk]))
        self.assertEqual(Horse.objects.count(), 0)
        self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.YARDMAN_IMPORT_UNDONE).exists())

    def test_a_bad_rate_is_refused(self):
        self.upload()
        response = self.client.post(reverse('yardman_import_correct'), {
            'rate': ['horse in stable|26.00'],
            'rate_name:horse in stable|26.00': 'Stable',
            'rate_value:horse in stable|26.00': 'lots',
        }, follow=True)
        self.assertContains(response, 'not a number')

    def test_cancel_deletes_the_checked_data(self):
        self.upload()
        self.assertEqual(YardmanImport.objects.count(), 1)
        self.client.post(reverse('yardman_import_cancel'))
        self.assertEqual(YardmanImport.objects.count(), 0)

    def test_a_file_that_is_not_yardman(self):
        response = self.upload([('x.csv', b'Name,Email\nA,a@example.com\n')])
        self.assertContains(response, 'not a Yardman report')

    def test_only_administrators(self):
        self.client.force_login(make_viewer('viewer'))
        self.assertEqual(self.client.get(reverse('yardman_import')).status_code, 404)
        self.assertEqual(self.client.post(reverse('yardman_import_save')).status_code, 404)

    def test_another_persons_checked_files_are_not_imported(self):
        self.upload()
        other = make_admin('other')
        self.client.force_login(other)
        self.client.post(reverse('yardman_import_save'))
        self.assertEqual(Horse.objects.count(), 0)


class BilledFromTests(TestCase):
    """EquiTab does not invoice livery days that Yardman billed."""

    def setUp(self):
        self.admin = make_admin('admin')

    def test_the_default_is_the_day_after_yardmans_invoice_report(self):
        data = y.read_files(ALL)
        self.assertEqual(data['billed_until'], '2025-12-31')
        self.assertEqual(y.build(data).billed_from, date(2026, 1, 1))

    def test_with_no_invoice_report_it_is_the_first_of_next_month(self):
        data = y.read_files(ALL[:3])
        self.assertEqual(y.default_billed_from(data, today=date(2026, 12, 17)), date(2027, 1, 1))

    def test_import_sets_it_and_undo_puts_it_back(self):
        data = y.read_files(ALL)
        batch = YardmanImport.objects.create(created_by=self.admin, files=data['files'], data=data,
                                            corrections={'billed_from': '2026-02-01'})
        y.save(batch, user=self.admin)
        from core.models import BusinessSettings
        self.assertEqual(BusinessSettings.get_settings().livery_billed_from, date(2026, 2, 1))
        y.undo(batch)
        self.assertIsNone(BusinessSettings.get_settings().livery_billed_from)

    def test_invoices_leave_out_the_days_before_it(self):
        from core.models import BusinessSettings
        from invoicing.services import InvoiceService
        data = y.read_files(ALL)
        batch = YardmanImport.objects.create(created_by=self.admin, files=data['files'], data=data,
                                            corrections={'billed_from': '2026-01-15'})
        y.save(batch, user=self.admin)
        amy = Owner.objects.get(name='Ms Amy Cole')
        charges = InvoiceService.calculate_livery_charges(amy, date(2026, 1, 1), date(2026, 1, 31))
        self.assertTrue(charges)
        self.assertTrue(all(c['days'] == 17 for c in charges))
        self.assertEqual(InvoiceService.calculate_livery_charges(amy, date(2025, 12, 1), date(2025, 12, 31)), [])
        settings = BusinessSettings.get_settings()
        settings.livery_billed_from = None
        settings.save()
        self.assertTrue(InvoiceService.calculate_livery_charges(amy, date(2025, 12, 1), date(2025, 12, 31)))


def changed_files():
    """The same yard some weeks later: Comet moved, Ember has a new rate,
    Dot a new owner, and Bella (Mrs Cara Lee) moves after today."""
    by_name = (BY_NAME
               .replace('Mare at grass and feed daily @£9day since 01/10/2025',
                        'Mare at grass and feed daily @£10day since 01/12/2025')
               .replace('"Cole, Ms Amy since 05/10/2024"', 'Mr Ben Hart since 05/12/2025'))
    by_location = (BY_LOCATION
                   .replace('23-Sep-25,Hill Farm - Top Field,,Comet', '1-Dec-25,Brook Bottom field,,Comet')
                   .replace('Dot - no passport," Cole, Ms Amy"', 'Dot - no passport, Mr Ben Hart')
                   .replace('1-Feb-25,Brook Bottom field,,Bella', f'{date.today().year + 1}-01-01,Hill Farm - Top Field,,Bella'))
    return [('horses-by-name-simple.csv', by_name.encode('cp1252')),
            ('horses-by-location.csv', by_location.encode())]


class UpdateTests(TestCase):
    """Run Yardman and EquiTab side by side: a second import moves the
    horses that changed in Yardman."""

    def setUp(self):
        self.admin = make_admin('admin')
        y.save(self.batch(y.read_files(ALL)), user=self.admin)

    def batch(self, data, corrections=None):
        return YardmanImport.objects.create(created_by=self.admin, files=data['files'], data=data,
                                            corrections=corrections or {})

    def plan_of(self, plan, name, status=None):
        found = [h for h in plan.horses if h.name == name and (status is None or h.status == status)]
        self.assertEqual(len(found), 1, [(h.name, h.status, h.note) for h in plan.horses])
        return found[0]

    def test_the_check_shows_each_change(self):
        plan = y.build(y.read_files(changed_files()))
        self.assertEqual(plan.count('new'), 0)
        comet = self.plan_of(plan, 'Comet')
        self.assertEqual(comet.status, 'update')
        self.assertEqual([c[0] for c in comet.changes], ['Location'])
        self.assertEqual(comet.move['day'], date(2025, 12, 1))
        ember = self.plan_of(plan, 'Ember, Fern and Flint')
        self.assertEqual([c[0] for c in ember.changes], ['Rate'])
        dot = self.plan_of(plan, 'Dot')
        self.assertEqual([c[0] for c in dot.changes], ['Owner'])
        self.assertEqual(dot.move['day'], date(2025, 12, 5))
        bellas = [h for h in plan.horses if h.name == 'Bella']
        later = [h for h in bellas if 'after today' in h.note]
        self.assertEqual(len(later), 1)
        self.assertEqual(later[0].status, 'in_yard')
        self.assertEqual(plan.counts['updates'], 3)
        self.assertEqual(plan.counts['horses'], 0)

    def test_updates_can_be_turned_off(self):
        plan = y.build(y.read_files(changed_files()), {'updates': False})
        self.assertEqual(plan.counts['updates'], 0)
        self.assertTrue(plan.has_changes)
        self.assertIn('left out', self.plan_of(plan, 'Comet').note)

    def test_save_moves_the_horses(self):
        batch = self.batch(y.read_files(changed_files()))
        y.save(batch, user=self.admin)
        comet = Horse.objects.get(name='Comet')
        stays = list(comet.placements.order_by('start_date'))
        self.assertEqual(len(stays), 2)
        self.assertEqual(stays[0].end_date, date(2025, 11, 30))
        self.assertEqual((stays[1].location.site, stays[1].location.name), ('Brook', 'Bottom field'))
        self.assertEqual(stays[1].rate_type, stays[0].rate_type)
        ember = Horse.objects.get(name='Ember, Fern and Flint')
        self.assertEqual(ember.current_placement.rate_type.daily_rate, Decimal('10.00'))
        self.assertEqual(ember.current_placement.start_date, date(2025, 12, 1))
        dot = Horse.objects.get(name='Dot')
        self.assertEqual(dot.current_placement.owner.name, 'Mr Ben Hart')
        self.assertEqual([s.owner.name for s in dot.ownership_shares.all()], ['Mr Ben Hart'])
        batch.refresh_from_db()
        self.assertEqual(batch.counts['updates'], 3)
        self.assertEqual(Horse.objects.count(), 6)

    def test_undo_puts_the_horses_back(self):
        batch = self.batch(y.read_files(changed_files()))
        y.save(batch, user=self.admin)
        deleted, kept = y.undo(batch)
        self.assertEqual(kept, [])
        self.assertEqual(deleted['moves'], 3)
        comet = Horse.objects.get(name='Comet')
        self.assertEqual(comet.placements.count(), 1)
        self.assertIsNone(comet.current_placement.end_date)
        self.assertEqual(comet.current_placement.location.name, 'Top Field')
        self.assertEqual(Horse.objects.get(name='Ember, Fern and Flint').current_placement.rate_type.daily_rate,
                         Decimal('9.00'))
        dot = Horse.objects.get(name='Dot')
        self.assertEqual([s.owner.name for s in dot.ownership_shares.all()], ['Ms Amy Cole'])
        self.assertFalse(RateType.objects.filter(daily_rate=Decimal('10.00')).exists())

    def test_the_page_shows_the_updates(self):
        self.client.force_login(self.admin)
        files = [SimpleUploadedFile(name, content, content_type='text/csv') for name, content in changed_files()]
        response = self.client.post(reverse('yardman_import'), {'files': files}, follow=True)
        self.assertContains(response, 'Update 3 horses')
        self.assertContains(response, 'data-testid="yardman-import-update"', count=3)
        self.assertContains(response, 'data-testid="yardman-import-updates"')


class SameNameRateTests(TestCase):
    """One rate name with two prices (two horses on an older price)."""

    FILES = [('horses-by-name-simple.csv', (
        'HorseName,CurrentOwnership,CurrentKeepStatus\n'
        '"Comet, 13yo grey gelding, ",Ms Amy Cole since 01/09/2025,Grass Livery incl hay @£5.5 per day since 23/09/2025\n'
        '"Dot, 9yo bay mare, ",Ms Amy Cole since 01/09/2025,Grass Livery incl hay £4.725 per day since 23/09/2024\n'
        '"Ember, 9yo bay mare, ",Ms Amy Cole since 01/09/2025,Grass Livery incl hay £4.725 per day since 23/09/2024\n'
    ).encode('cp1252'))]

    def setUp(self):
        self.admin = make_admin('admin')
        self.client.force_login(self.admin)

    def test_the_check_names_the_prices(self):
        plan = y.build(y.read_files(self.FILES))
        self.assertEqual(plan.same_name_rates, [('Grass Livery incl hay', [('4.73', 2), ('5.50', 1)])])
        merge = {row['rate']: [m['value'] for m in row['merge_into']] for row in plan.rate_rows}
        self.assertEqual(merge['4.73'], ['Grass Livery incl hay|5.50'])

    def test_merge_into_gives_one_rate(self):
        files = [SimpleUploadedFile(name, content, content_type='text/csv') for name, content in self.FILES]
        response = self.client.post(reverse('yardman_import'), {'files': files}, follow=True)
        self.assertContains(response, 'data-testid="yardman-import-same-name-rate"')
        self.assertContains(response, 'data-testid="yardman-import-rate-merge"', count=2)
        self.client.post(reverse('yardman_import_correct'), {
            'rate': ['grass livery incl hay|4.73', 'grass livery incl hay|5.50'],
            'rate_name:grass livery incl hay|4.73': 'Grass Livery incl hay',
            'rate_value:grass livery incl hay|4.73': '4.73',
            'rate_merge:grass livery incl hay|4.73': 'Grass Livery incl hay|5.50',
            'rate_name:grass livery incl hay|5.50': 'Grass Livery incl hay',
            'rate_value:grass livery incl hay|5.50': '5.50',
        })
        self.client.post(reverse('yardman_import_save'))
        self.assertEqual(list(RateType.objects.values_list('daily_rate', flat=True)), [Decimal('5.50')])
        self.assertEqual(Placement.objects.filter(rate_type__daily_rate=Decimal('5.50')).count(), 3)


class GoneHorseTests(TestCase):
    """Horses in the keep history that are not in the yard now."""

    def setUp(self):
        self.admin = make_admin('admin')

    def batch(self, corrections=None):
        data = y.read_files(ALL)
        return YardmanImport.objects.create(created_by=self.admin, files=data['files'], data=data,
                                            corrections=corrections or {})

    def test_read_finds_them(self):
        data = y.read_files(ALL)
        gone = {g['name']: g for g in data['gone_horses']}
        self.assertEqual(sorted(gone), ['Gone Girl', 'Old Timer'])
        self.assertEqual(gone['Gone Girl']['owner'], 'Ms Amy Cole')
        self.assertIn('Grass Livery incl hay', gone['Gone Girl']['history'][0])
        self.assertEqual(gone['Old Timer']['history'], ['Since 01/01/2024: Grass Livery incl hay £4.725 per day (5 days)'])
        self.assertEqual(gone['Old Timer']['last'], '2024-01-01')

    def test_they_are_left_out_unless_asked_for(self):
        plan = y.build(y.read_files(ALL))
        self.assertEqual(plan.counts['gone_found'], 2)
        self.assertEqual(plan.counts['gone'], 0)
        y.save(self.batch(), user=self.admin)
        self.assertFalse(Horse.objects.filter(name='Old Timer').exists())

    def test_past_horses(self):
        batch = self.batch({'gone': True})
        y.save(batch, user=self.admin)
        girl = Horse.objects.get(name='Gone Girl')
        self.assertFalse(girl.is_active)
        self.assertFalse(girl.placements.exists())
        self.assertEqual([s.owner.name for s in girl.ownership_shares.all()], ['Ms Amy Cole'])
        note = HorseNote.objects.get(horse=girl).text
        self.assertIn('Left the yard (Yardman)', note)
        self.assertFalse(Horse.objects.get(name='Old Timer').ownership_shares.exists())
        self.assertEqual(batch.counts['gone'], 2)
        self.assertEqual(Horse.objects.count(), 8)
        deleted, kept = y.undo(batch)
        self.assertEqual(kept, [])
        self.assertEqual(Horse.objects.count(), 0)

    def test_the_page_has_the_choice(self):
        self.client.force_login(self.admin)
        files = [SimpleUploadedFile(name, content, content_type='text/csv') for name, content in ALL]
        response = self.client.post(reverse('yardman_import'), {'files': files}, follow=True)
        self.assertContains(response, 'data-testid="yardman-import-gone"')
        self.client.post(reverse('yardman_import_correct'), {'gone_shown': '1', 'gone': '1'})
        response = self.client.get(reverse('yardman_import'))
        self.assertContains(response, 'Import 8 horses')


def make_xlsx(rows, date_columns=()):
    """A small .xlsx file: shared strings, numbers, and dates (style 1)."""
    import io
    import zipfile
    from xml.sax.saxutils import escape

    strings, sheet_rows = [], []
    for r, row in enumerate(rows, start=1):
        cells = []
        for c, value in enumerate(row):
            ref = f'{chr(65 + c)}{r}'
            if isinstance(value, date):
                serial = (value - date(1899, 12, 30)).days
                cells.append(f'<c r="{ref}" s="1"><v>{serial}</v></c>')
            elif isinstance(value, (int, float)):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            elif value:
                strings.append(value)
                cells.append(f'<c r="{ref}" t="s"><v>{len(strings) - 1}</v></c>')
        sheet_rows.append(f'<row r="{r}">{"".join(cells)}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rel_ns = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as book:
        book.writestr('xl/workbook.xml', f'<workbook {ns} {rel_ns}><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>')
        book.writestr('xl/_rels/workbook.xml.rels',
                      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                      '<Relationship Id="rId1" Target="worksheets/sheet1.xml" Type="x"/></Relationships>')
        book.writestr('xl/worksheets/sheet1.xml', f'<worksheet {ns}><sheetData>{"".join(sheet_rows)}</sheetData></worksheet>')
        book.writestr('xl/sharedStrings.xml',
                      f'<sst {ns}>' + ''.join(f'<si><t>{escape(s)}</t></si>' for s in strings) + '</sst>')
        book.writestr('xl/styles.xml', f'<styleSheet {ns}><cellXfs><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>')
    return buffer.getvalue()


class ExcelTests(TestCase):

    def test_an_excel_file_reads_as_its_csv(self):
        raw = make_xlsx([
            ['SinceDate', 'Location', 'Box', 'Horse', 'Owners', 'Description', 'Breeding'],
            [date(2025, 9, 23), 'Hill Farm - Top Field', '', 'Comet', 'Ms Amy Cole', '13yo grey gelding', ''],
        ])
        kind, rows = y.read_file('horses-by-location.xlsx', raw)
        self.assertEqual(kind, 'by_location')
        self.assertEqual(rows[0]['sincedate'], '23/09/2025')
        self.assertEqual(rows[0]['horse'], 'Comet')
        data = y.read_files([('horses-by-location.xlsx', raw)])
        self.assertEqual(data['horses'][0]['location_since'], '2025-09-23')

    def test_numbers(self):
        raw = make_xlsx([['OwnerName', 'HorseName', 'SexColour', 'Owned', 'TrainingFee'],
                         ['Cole, Ms Amy', 'Comet', '13yo gr g', 60, 5.5]])
        _kind, rows = y.read_file('holdings.xlsx', raw)
        self.assertEqual((rows[0]['owned'], rows[0]['trainingfee']), ('60', '5.5'))

    def test_a_broken_excel_file(self):
        with self.assertRaises(y.ImportError_):
            y.read_file('broken.xlsx', b'PK\x03\x04 not a zip')


class AutoSaveTests(TestCase):
    """The check page saves each change (htmx) and sends back the check part."""

    def setUp(self):
        self.admin = make_admin('admin')
        self.client.force_login(self.admin)
        files = [SimpleUploadedFile(name, content, content_type='text/csv') for name, content in ALL]
        self.client.post(reverse('yardman_import'), {'files': files})

    def test_a_change_comes_back_saved(self):
        response = self.client.post(reverse('yardman_import_correct'), {'away': y.AWAY_LEFT},
                                    HTTP_HX_REQUEST='true')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="yardman-check"')
        self.assertContains(response, 'data-testid="yardman-import-correct-status"')
        self.assertEqual(YardmanImport.objects.get().corrections['away'], y.AWAY_LEFT)

    def test_a_bad_rate_is_named(self):
        response = self.client.post(reverse('yardman_import_correct'), {
            'rate': ['grass livery incl hay|5.50'],
            'rate_name:grass livery incl hay|5.50': 'Grass', 'rate_value:grass livery incl hay|5.50': 'abc',
        }, HTTP_HX_REQUEST='true')
        self.assertContains(response, 'not a number: Grass')

    def test_no_batch_reloads_the_page(self):
        self.client.post(reverse('yardman_import_cancel'))
        response = self.client.post(reverse('yardman_import_correct'), {}, HTTP_HX_REQUEST='true')
        self.assertEqual(response.headers.get('HX-Refresh'), 'true')


class BackgroundTests(TestCase):
    """A large import runs as a task (eager in the tests)."""

    def setUp(self):
        self.admin = make_admin('admin')
        self.client.force_login(self.admin)
        files = [SimpleUploadedFile(name, content, content_type='text/csv') for name, content in ALL]
        self.client.post(reverse('yardman_import'), {'files': files})

    def test_a_large_import_runs_in_the_background(self):
        from unittest import mock
        with mock.patch.object(y, 'BACKGROUND_FROM', 3):
            response = self.client.post(reverse('yardman_import_save'), follow=True)
        self.assertContains(response, 'runs in the background')
        batch = YardmanImport.objects.get()
        self.assertEqual(batch.status, YardmanImport.Status.IMPORTED)  # the task ran (eager)
        self.assertEqual(Horse.objects.count(), 6)
        self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.YARDMAN_IMPORTED).exists())

    def test_the_page_polls_while_it_runs(self):
        YardmanImport.objects.update(status=YardmanImport.Status.IMPORTING)
        response = self.client.get(reverse('yardman_import'))
        self.assertContains(response, 'data-testid="yardman-import-running"')
        self.assertContains(response, 'hx-trigger="every 3s"')

    def test_a_stopped_import_saves_nothing(self):
        from unittest import mock

        from core.tasks import run_yardman_import
        batch = YardmanImport.objects.get()
        YardmanImport.objects.update(status=YardmanImport.Status.IMPORTING)
        with mock.patch.object(y, 'history_note', side_effect=RuntimeError('disk full')):
            self.assertEqual(run_yardman_import(batch.pk, self.admin.pk), 'failed')
        batch.refresh_from_db()
        self.assertEqual(batch.status, YardmanImport.Status.FAILED)
        self.assertEqual(Horse.objects.count(), 0)
        response = self.client.get(reverse('yardman_import'))
        self.assertContains(response, 'stopped, nothing was saved: disk full')
        self.assertEqual(run_yardman_import(batch.pk, self.admin.pk), 'nothing')


class ExcelSafetyTests(TestCase):

    def test_an_entity_is_refused(self):
        import io
        import zipfile
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as book:
            book.writestr('xl/workbook.xml', '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><workbook>&a;</workbook>')
        with self.assertRaises(y.ImportError_):
            y.read_file('bomb.xlsx', buffer.getvalue())
