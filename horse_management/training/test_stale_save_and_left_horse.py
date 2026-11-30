"""Training records: a save on top of a newer change, and Done for a horse that has left.

Pre-launch review, money and records:

* The record sheet posts every field. A sheet opened while the row was
  Planned, then saved after someone tapped Done on the board, put Planned
  back and removed the charge, with no warning. Now the sheet carries the
  record's version, and a save with an old version is refused.
* A row stays on the board when its horse leaves the yard. Done on one
  such row made a charge for work that did not take place. Now Done is
  refused for work dated after the horse's last day. Work on or before
  that day can still be Done (plan 5.5: the trainer marks the row).
"""

from datetime import timedelta
from decimal import Decimal

from django.urls import reverse

from billing.models import ExtraCharge
from core.models import Placement
from core.services import PlacementService

from . import board, services
from .models import Activity, Lot
from .test_charges import Base
from .views import record_version


class StaleSheetTests(Base):
    def setUp(self):
        super().setUp()
        self.bramble = self.horse('Bramble')
        self.row = Activity.objects.create(
            horse=self.bramble, date=self.today, work_type=self.schooling, status=Activity.Status.PLANNED,
        )
        self.url = reverse('training_activity_update', args=[self.row.pk])

    def sheet_data(self, **changes):
        """What the sheet posts: every field, as it was when the sheet opened."""
        opened = self.client.get(self.url)
        return {
            'horse': self.bramble.pk, 'date': self.today.isoformat(), 'work_type': self.schooling.pk,
            'status': 'planned', 'reason': '', 'gear': '', 'notes': '',
            'instructions': '', 'version': opened.context['record_version'], **changes,
        }

    def test_the_sheet_carries_the_version(self):
        response = self.client.get(self.url)
        self.assertEqual(response.context['record_version'], record_version(self.row))
        self.assertContains(response, f'name="version" value="{record_version(self.row)}"')

    def test_a_new_record_has_no_version(self):
        response = self.client.get(reverse('training_activity_create'))
        self.assertNotContains(response, 'name="version"')

    def test_a_save_with_the_current_version_works(self):
        self.client.post(self.url, self.sheet_data(instructions='Canter work'))
        self.row.refresh_from_db()
        self.assertEqual(self.row.instructions, 'Canter work')

    def test_a_save_after_someone_marked_done_changes_nothing(self):
        data = self.sheet_data(instructions='Canter work')          # A opens the sheet
        services.mark_done([self.row], user=self.user, today=self.today)    # B taps Done
        self.assertEqual(ExtraCharge.objects.count(), 1)
        response = self.client.post(self.url, data)                 # A saves
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, Activity.Status.DONE)
        self.assertEqual(self.row.cost, Decimal('25.00'))
        self.assertEqual(self.row.instructions, '')
        self.assertEqual(ExtraCharge.objects.count(), 1)
        self.assertContains(response, 'data-changed-notice')
        self.assertContains(response, 'Nothing was saved')

    def test_the_refused_save_shows_the_record_as_it_is_now(self):
        data = self.sheet_data(instructions='Canter work')
        services.mark_done([self.row], user=self.user, today=self.today)
        response = self.client.post(self.url, data)
        self.row.refresh_from_db()
        self.assertEqual(response.context['form']['status'].value(), 'done')
        self.assertEqual(response.context['record_version'], record_version(self.row))
        # The person makes the change again on the current record.
        again = {**data, 'status': 'done', 'version': response.context['record_version']}
        self.client.post(self.url, again)
        self.row.refresh_from_db()
        self.assertEqual((self.row.status, self.row.instructions), ('done', 'Canter work'))
        self.assertEqual(ExtraCharge.objects.count(), 1)

    def test_the_pop_up_refuses_the_same_way(self):
        data = self.sheet_data(instructions='Canter work')
        services.mark_done([self.row], user=self.user, today=self.today)
        response = self.client.post(self.url, data, HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')
        self.assertEqual(response.status_code, 200)       # the sheet stays open
        self.assertContains(response, 'data-changed-notice')
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, Activity.Status.DONE)

    def test_a_post_with_no_version_still_saves(self):
        """A page that was open before this change has no version to send."""
        data = self.sheet_data(instructions='Canter work')
        del data['version']
        self.client.post(self.url, data)
        self.row.refresh_from_db()
        self.assertEqual(self.row.instructions, 'Canter work')


class LeftTheYardTests(Base):
    def setUp(self):
        super().setUp()
        self.bramble = self.horse('Bramble')
        self.left_on = self.today - timedelta(days=3)
        PlacementService.depart_horse(self.bramble, self.left_on)
        self.bramble.refresh_from_db()

    def row(self, day):
        return Activity.objects.create(
            horse=self.bramble, date=day, work_type=self.schooling, status=Activity.Status.PLANNED,
        )

    def test_the_last_day_is_the_end_of_the_last_stay(self):
        self.assertEqual(services.last_days_on_yard([self.bramble.pk]), {self.bramble.pk: self.left_on})
        here = self.horse('Echo')
        self.assertEqual(services.last_days_on_yard([here.pk]), {})

    def test_done_is_refused_for_work_after_the_horse_left(self):
        row = self.row(self.today)
        result = services.mark_done([row], user=self.user, today=self.today)
        row.refresh_from_db()
        self.assertEqual((result.changed, result.left), (0, 1))
        self.assertEqual(row.status, Activity.Status.PLANNED)
        self.assertFalse(ExtraCharge.objects.exists())

    def test_work_on_the_last_day_can_be_done(self):
        row = self.row(self.left_on)
        result = services.mark_done([row], user=self.user, today=self.today)
        row.refresh_from_db()
        self.assertEqual((result.changed, result.left), (1, 0))
        self.assertEqual(row.status, Activity.Status.DONE)
        self.assertEqual(ExtraCharge.objects.get().amount, Decimal('25.00'))

    def test_a_horse_with_no_stay_on_record_counts_as_left(self):
        Placement.objects.filter(horse=self.bramble).delete()
        row = self.row(self.left_on)
        self.assertEqual(services.mark_done([row], user=self.user, today=self.today).left, 1)

    def test_the_button_says_why(self):
        row = self.row(self.today)
        response = self.client.post(
            reverse('training_activity_mark', args=[row.pk]), {'action': 'done'}, follow=True,
        )
        self.assertContains(response, 'the horse left the yard before that date')
        row.refresh_from_db()
        self.assertEqual(row.status, Activity.Status.PLANNED)

    def test_did_not_work_is_still_possible(self):
        row = self.row(self.today)
        services.mark_not_done([row], 'other', user=self.user)
        row.refresh_from_db()
        self.assertEqual(row.status, Activity.Status.NOT_DONE)

    def test_the_sheet_refuses_done_after_the_horse_left(self):
        row = self.row(self.today)
        url = reverse('training_activity_update', args=[row.pk])
        response = self.client.post(url, {
            'horse': self.bramble.pk, 'date': self.today.isoformat(), 'work_type': self.schooling.pk,
            'status': 'done', 'reason': '', 'gear': '', 'notes': '', 'instructions': '',
        })
        self.assertContains(response, 'Work after that date cannot be Done')
        row.refresh_from_db()
        self.assertEqual(row.status, Activity.Status.PLANNED)
        self.assertFalse(ExtraCharge.objects.exists())

    def test_a_done_record_of_a_horse_that_left_can_still_be_corrected(self):
        row = self.row(self.left_on)
        services.mark_done([row], user=self.user, today=self.today)
        url = reverse('training_activity_update', args=[row.pk])
        self.client.post(url, {
            'horse': self.bramble.pk, 'date': self.left_on.isoformat(), 'work_type': self.schooling.pk,
            'status': 'done', 'reason': '', 'gear': '', 'notes': 'Went well', 'instructions': '',
        })
        row.refresh_from_db()
        self.assertEqual((row.status, row.notes), ('done', 'Went well'))


class BoardButtonTests(Base):
    """The board offers Done only where Done is possible."""

    def setUp(self):
        super().setUp()
        self.lot = Lot.objects.create(name='1st lot', usual_work_type=self.schooling)
        self.here = self.horse('Echo')
        self.gone = self.horse('Bramble')
        services.add_to_lot(self.lot, [self.here, self.gone])
        board.start_board(self.today, user=self.user, source='lots')

    def test_no_done_button_after_the_horse_left(self):
        PlacementService.depart_horse(self.gone, self.today - timedelta(days=1))
        response = self.client.get(reverse('training_board'))
        self.assertContains(response, 'aria-label="Mark Echo done"')
        self.assertNotContains(response, 'aria-label="Mark Bramble done"')
        self.assertContains(response, 'Left the yard')

    def test_done_button_stays_on_the_day_the_horse_leaves(self):
        PlacementService.depart_horse(self.gone, self.today)
        response = self.client.get(reverse('training_board'))
        self.assertContains(response, 'aria-label="Mark Bramble done"')
