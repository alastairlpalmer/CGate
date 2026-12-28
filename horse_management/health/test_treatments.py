"""A treatment: care that the yard gives a horse itself, not the vet
(docs/INJURY_CARE_PLAN.md, 2.2).

The owner asked (6 Dec 2026) for a way to record a change of bandage,
walking in hand or stretches for an injury. Before, the only records of
care were a vet visit (which has a vet and a cost) and photos.
"""

import json
import io
import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, HorsePhoto
from core.photos import photo_time
from core.roles_testutils import make_user_with_access

from . import injury_photos, treatments
from .models import MedicalCondition, Treatment, TreatmentPhoto
from .treatments import TreatmentForm

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


def _photo(name='snap.jpg', colour='red'):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new('RGB', (64, 64), colour).save(buffer, format='JPEG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


def _not_a_photo(name='notes.jpg'):
    return SimpleUploadedFile(name, b'this is text, not a photo', content_type='image/jpeg')


@override_settings(TRAINING_ENABLED=False)
class Base(TestCase):
    """Each class has its own media folder: in a parallel run the classes
    finish at different times, and one must not delete another's files."""

    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix='cgate-treatment-tests-')
        cls._media_setting = override_settings(MEDIA_ROOT=cls._media)
        cls._media_setting.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_setting.disable()
        shutil.rmtree(cls._media, ignore_errors=True)

    def setUp(self):
        self.today = timezone.localdate()
        self.otis = Horse.objects.create(name='Otis')
        self.wren = Horse.objects.create(name='Wren')
        self.user = make_user_with_access('groom', health='full', horses='view')
        self.client.force_login(self.user)
        self.add_url = reverse('treatment_create', args=[self.otis.pk])
        self.page = reverse('horse_detail', args=[self.otis.pk])

    def day(self, back):
        return self.today - timedelta(days=back)

    def injury(self, horse=None, name='Cut on the knee', back=5, **more):
        values = {'kind': 'injury', 'body_part': 'near_fore', 'diagnosed_date': self.day(back), **more}
        return MedicalCondition.objects.create(horse=horse or self.otis, name=name, **values)

    def treatment(self, horse=None, back=0, what='Changed the bandage', **more):
        return Treatment.objects.create(horse=horse or self.otis, date=self.day(back), what=what, **more)

    def data(self, **more):
        data = {'date': self.today.isoformat(), 'what': 'Changed the bandage', 'minutes': '', 'notes': ''}
        data.update(more)
        return data

    def messages_after(self):
        return [str(m) for m in self.client.get(self.page).context['messages']]


class ModelTests(Base):
    def test_a_treatment_is_for_a_horse_and_can_be_for_an_injury(self):
        cut = self.injury()
        for_cut = self.treatment(condition=cut)
        self.treatment(what='Stretches')                     # for nothing
        self.assertEqual(list(cut.treatments.all()), [for_cut])
        self.assertEqual(self.otis.treatments.count(), 2)

    def test_newest_first(self):
        old = self.treatment(back=3)
        new = self.treatment(back=1)
        same_day = self.treatment(back=1, what='Cold hosed')
        self.assertEqual(list(Treatment.objects.all()), [same_day, new, old])

    def test_a_treatment_stays_when_its_injury_is_deleted(self):
        cut = self.injury()
        treatment = self.treatment(condition=cut)
        cut.delete()
        treatment.refresh_from_db()
        self.assertIsNone(treatment.condition)


class FormTests(Base):
    def form(self, horse=None, asked=None, **data):
        return TreatmentForm(self.data(**data) if data else None, horse=horse or self.otis, condition=asked)

    def test_no_condition_box_for_a_horse_with_no_condition(self):
        self.assertNotIn('condition', self.form().fields)

    def test_the_box_has_the_conditions_of_this_horse_only(self):
        cut = self.injury()
        self.injury(horse=self.wren, name='Sore back')
        field = self.form().fields['condition']
        self.assertEqual(list(field.queryset), [cut])
        self.assertEqual(field.empty_label, 'Not for an injury or condition')

    def test_one_open_condition_is_chosen_at_the_start(self):
        cut = self.injury()
        self.injury(name='Old strain', status='resolved')
        self.assertEqual(self.form().fields['condition'].initial, cut.pk)

    def test_two_open_conditions_choose_nothing(self):
        self.injury()
        self.injury(name='Sore back')
        self.assertIsNone(self.form().fields['condition'].initial)

    def test_the_condition_that_was_asked_for_is_chosen(self):
        self.injury()
        back = self.injury(name='Sore back')
        self.assertEqual(self.form(asked=back).fields['condition'].initial, back.pk)

    def test_the_date_is_today_at_the_start(self):
        self.assertEqual(self.form().fields['date'].initial, self.today)

    def test_the_text_is_needed(self):
        form = self.form(what='   ')
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['what'], ['Say what you did.'])

    def test_spaces_in_the_text_are_made_tidy(self):
        form = self.form(what='  Walked   in hand ')
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['what'], 'Walked in hand')

    def test_no_date_after_today(self):
        form = self.form(date=(self.today + timedelta(days=1)).isoformat())
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['date'], ['A treatment cannot have a date after today.'])

    def test_no_date_before_the_injury(self):
        cut = self.injury(back=5)
        form = self.form(condition=cut.pk, date=self.day(6).isoformat())
        self.assertFalse(form.is_valid())
        self.assertIn('cannot be before the date of Cut on the knee', form.errors['date'][0])

    def test_the_minutes_are_from_1_to_one_day(self):
        self.assertFalse(self.form(minutes='0').is_valid())
        self.assertFalse(self.form(minutes=str(24 * 60 + 1)).is_valid())
        self.assertTrue(self.form(minutes='20').is_valid())

    def test_a_condition_of_another_horse_is_refused(self):
        self.injury()
        other = self.injury(horse=self.wren, name='Sore back')
        form = self.form(condition=other.pk)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['condition'], ['Choose an injury or condition of this horse.'])


class AddTests(Base):
    def test_the_form_opens_in_the_sheet(self):
        response = self.client.get(self.add_url, **POPUP)
        self.assertContains(response, 'data-testid="treatment-form"')
        self.assertContains(response, 'Record the treatment')
        for words in treatments.QUICK_WHAT:
            self.assertContains(response, words)
        self.assertNotContains(response, '<html')

    def test_the_form_opens_as_a_page(self):
        response = self.client.get(self.add_url)
        self.assertContains(response, 'data-testid="treatment-form"')
        self.assertContains(response, '<html')

    def test_add_from_the_sheet(self):
        cut = self.injury()
        response = self.client.post(self.add_url, self.data(condition=cut.pk, minutes='15', notes='Less swelling'), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Trigger'], 'popup:saved')
        treatment = Treatment.objects.get()
        self.assertEqual((treatment.horse, treatment.condition, treatment.minutes), (self.otis, cut, 15))
        self.assertEqual(treatment.recorded_by, self.user)
        self.assertIn('Treatment recorded for Otis: Changed the bandage.', self.messages_after())

    def test_add_as_a_page_goes_back_to_the_horse(self):
        response = self.client.post(self.add_url, self.data())
        self.assertRedirects(response, self.page, fetch_redirect_response=False)
        self.assertIsNone(Treatment.objects.get().condition)

    def test_next_must_be_on_this_site(self):
        response = self.client.post(self.add_url, self.data(next='https://example.com/'))
        self.assertRedirects(response, self.page, fetch_redirect_response=False)

    def test_a_fault_shows_the_form_again(self):
        response = self.client.post(self.add_url, self.data(what=''), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Say what you did.')
        self.assertFalse(Treatment.objects.exists())

    def test_an_unknown_horse(self):
        self.assertEqual(self.client.get(reverse('treatment_create', args=[9999])).status_code, 404)


class PhotoTests(Base):
    def add(self, *files, **more):
        return self.client.post(self.add_url, self.data(images=list(files), **more), **POPUP)

    def test_the_photos_are_injury_photos_with_the_date_of_the_treatment(self):
        cut = self.injury(back=5)
        self.add(_photo('a.jpg'), _photo('b.jpg'), condition=cut.pk, date=self.day(2).isoformat())
        treatment = Treatment.objects.get()
        photos = list(HorsePhoto.objects.filter(treatment_link__treatment=treatment))
        self.assertEqual(len(photos), 2)
        for photo in photos:
            self.assertEqual(photo.horse, self.otis)
            self.assertEqual(photo.category, HorsePhoto.Category.INJURY)
            self.assertEqual(photo.caption, 'Changed the bandage')
            self.assertEqual(photo.taken_on, self.day(2))
            self.assertEqual(photo.uploaded_by, self.user)
        self.assertIn('2 photos saved with the treatment.', self.messages_after())

    def test_one_bad_file_does_not_stop_the_treatment(self):
        self.add(_photo('good.jpg'), _not_a_photo('bad.jpg'))
        self.assertEqual(Treatment.objects.count(), 1)
        self.assertEqual(TreatmentPhoto.objects.count(), 1)
        messages = self.messages_after()
        self.assertIn('1 photo saved with the treatment.', messages)
        self.assertTrue(any(m.startswith('The photo bad.jpg was not saved') for m in messages))

    def test_the_injury_shows_the_photos_of_its_treatments(self):
        cut = self.injury(back=5)
        self.add(_photo(), condition=cut.pk, date=self.day(1).isoformat())
        photos = injury_photos.condition_photos(cut)
        self.assertEqual(len(photos), 1)
        groups = injury_photos.day_groups(cut, photos)
        self.assertEqual(groups[0].label, 'Day 4')
        self.assertTrue(photos[0].from_treatment)
        self.assertIn(' · treatment: Changed the bandage', photos[0].viewer_caption)
        rows = {row['label']: row['value'] for row in json.loads(photos[0].viewer_details)}
        self.assertEqual((rows['Day'], rows['From'], rows['Note']), ('Day 4', 'Treatment', 'Changed the bandage'))

    def test_a_treatment_for_nothing_adds_no_photos_to_an_injury(self):
        cut = self.injury()
        self.add(_photo())
        self.assertEqual(injury_photos.condition_photos(cut), [])

    def test_a_deleted_photo_is_not_shown(self):
        self.add(_photo('a.jpg'), _photo('b.jpg'))
        treatment = Treatment.objects.get()
        first = HorsePhoto.objects.filter(treatment_link__treatment=treatment).first()
        first.deleted_at = timezone.now()
        first.save(update_fields=['deleted_at'])
        self.assertEqual(len(treatments.photos_of(treatment)), 1)

    def test_the_photos_follow_a_new_date_and_a_new_text(self):
        self.add(_photo(), date=self.day(3).isoformat())
        treatment = Treatment.objects.get()
        self.client.post(reverse('treatment_update', args=[treatment.pk]),
                         self.data(date=self.day(1).isoformat(), what='Cold hosed'), **POPUP)
        photo = HorsePhoto.objects.get(treatment_link__treatment=treatment)
        self.assertEqual(photo.taken_at, photo_time(self.day(1)))
        self.assertEqual(photo.caption, 'Cold hosed')

    def test_the_viewer_caption_of_a_treatment_photo(self):
        treatment = self.treatment(back=0)
        self.assertEqual(
            treatments.treatment_caption(treatment),
            f"Treatment · {self.today:%a} {self.today.day} {self.today:%b %Y}: Changed the bandage")

    def test_the_viewer_details_of_a_treatment_photo(self):
        self.add(_photo())
        treatment = treatments.with_photos(Treatment.objects.all())[0]
        rows = json.loads(treatment.photos[0].viewer_details)
        self.assertEqual(rows[0], {'label': 'Type', 'value': 'Treatment'})
        self.assertIn({'label': 'What was done', 'value': 'Changed the bandage'}, rows)

    def test_the_edit_form_shows_the_saved_photos(self):
        self.add(_photo())
        treatment = Treatment.objects.get()
        response = self.client.get(reverse('treatment_update', args=[treatment.pk]), **POPUP)
        self.assertContains(response, 'data-testid="treatment-photos-saved"')
        self.assertContains(response, '1 photo with this treatment.')


class EditAndDeleteTests(Base):
    def test_edit(self):
        treatment = self.treatment(back=2)
        response = self.client.get(reverse('treatment_update', args=[treatment.pk]), **POPUP)
        self.assertContains(response, 'Save changes')
        self.assertContains(response, 'data-testid="treatment-delete"')
        response = self.client.post(reverse('treatment_update', args=[treatment.pk]),
                                    self.data(what='Walked in hand', minutes='20'), **POPUP)
        self.assertEqual(response.status_code, 204)
        treatment.refresh_from_db()
        self.assertEqual((treatment.what, treatment.minutes, treatment.date), ('Walked in hand', 20, self.today))
        self.assertIn('Treatment saved.', self.messages_after())

    def test_delete_keeps_the_photos(self):
        treatment = self.treatment()
        photos, _ = treatments.attach_photos(treatment, [_photo()], user=self.user)
        response = self.client.post(reverse('treatment_delete', args=[treatment.pk]), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Treatment.objects.exists())
        self.assertTrue(HorsePhoto.objects.filter(pk=photos[0].pk).exists())
        self.assertIn('Treatment deleted: Changed the bandage.', self.messages_after())

    def test_the_viewer_has_its_actions_in_the_timeline_and_not_in_the_form(self):
        import json
        import re
        from html import unescape
        treatment = self.treatment()
        photo, = treatments.attach_photos(treatment, [_photo()], user=self.user)[0]
        url = reverse('treatment_update', args=[treatment.pk])

        def actions(response):
            return [json.loads(unescape(raw)) for raw in
                    re.findall(r'data-lightbox-actions="([^"]*)"', response.content.decode())]

        # Full on Health, View on Horses: no actions.
        self.assertEqual(actions(self.client.get(self.page)), [])
        self.client.force_login(make_user_with_access('yard', health='full', horses='full'))
        # The Timeline row of the treatment has them.
        strip = [a for a in actions(self.client.get(self.page)) if a.get('next') == self.page]
        # Delete only: a photo of a treatment has the Injury category.
        self.assertEqual(strip, [{
            'delete': reverse('horse_photo_delete', args=[photo.pk]),
            'next': self.page,
        }])
        # The form has none: an action loads the page again, and text
        # that is not saved would be lost.
        form = self.client.get(url)
        self.assertContains(form, f'data-lightbox-group="form-treatment-{treatment.pk}"')
        self.assertEqual(actions(form), [])

    def test_delete_needs_post(self):
        treatment = self.treatment()
        self.assertEqual(self.client.get(reverse('treatment_delete', args=[treatment.pk])).status_code, 405)
        self.assertTrue(Treatment.objects.exists())


class InjuryPopOutTests(Base):
    """"Add treatment" in the injury pop-out: after the save the pop-out
    shows again, with the new treatment."""

    def test_the_pop_out_has_add_treatment_and_lists_the_treatments(self):
        cut = self.injury()
        self.treatment(condition=cut, minutes=10)
        response = self.client.get(reverse('injury_detail', args=[cut.pk]), **POPUP)
        self.assertContains(response, 'data-testid="injury-add-treatment"')
        self.assertContains(response, f"{reverse('treatment_create', args=[self.otis.pk])}?injury={cut.pk}")
        self.assertContains(response, 'data-testid="injury-treatment"', count=1)
        self.assertContains(response, 'Changed the bandage')

    def test_no_treatments_yet(self):
        cut = self.injury()
        response = self.client.get(reverse('injury_detail', args=[cut.pk]), **POPUP)
        self.assertContains(response, 'data-testid="injury-treatments"')
        self.assertNotContains(response, 'data-testid="injury-treatment"')

    def test_the_form_from_the_pop_out_chooses_the_injury_and_goes_back_to_it(self):
        self.injury(name='Sore back')
        cut = self.injury()
        url = f'{self.add_url}?injury={cut.pk}'
        response = self.client.get(url, **POPUP)
        self.assertEqual(response.context['form'].fields['condition'].initial, cut.pk)
        self.assertContains(response, f'hx-get="{reverse("injury_detail", args=[cut.pk])}"')   # Cancel
        response = self.client.post(url, self.data(condition=cut.pk, images=[_photo()]), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['HX-Trigger'], injury_photos.CHANGED_TRIGGER)
        self.assertContains(response, 'Treatment recorded for Otis: Changed the bandage, with 1 photo.')
        self.assertContains(response, 'data-testid="injury-treatment"', count=1)

    def test_a_treatment_for_another_condition_closes_the_sheet(self):
        cut = self.injury()
        back = self.injury(name='Sore back')
        response = self.client.post(f'{self.add_url}?injury={cut.pk}', self.data(condition=back.pk), **POPUP)
        self.assertEqual(response.status_code, 204)

    def test_an_injury_of_another_horse_is_not_used(self):
        other = self.injury(horse=self.wren, name='Sore back')
        response = self.client.get(f'{self.add_url}?injury={other.pk}', **POPUP)
        self.assertIsNone(response.context['injury'])

    def test_edit_and_delete_from_the_pop_out_go_back_to_it(self):
        cut = self.injury()
        treatment = self.treatment(condition=cut)
        response = self.client.post(f"{reverse('treatment_update', args=[treatment.pk])}?injury={cut.pk}",
                                    self.data(condition=cut.pk, what='Cold hosed'), **POPUP)
        self.assertEqual(response['HX-Trigger'], injury_photos.CHANGED_TRIGGER)
        self.assertContains(response, 'Treatment saved.')
        response = self.client.post(f"{reverse('treatment_delete', args=[treatment.pk])}?injury={cut.pk}", **POPUP)
        self.assertEqual(response['HX-Trigger'], injury_photos.CHANGED_TRIGGER)
        self.assertContains(response, 'Treatment deleted: Cold hosed.')

    def test_a_viewer_does_not_get_add_treatment(self):
        cut = self.injury()
        self.client.force_login(make_user_with_access('watcher', health='view', horses='view'))
        response = self.client.get(reverse('injury_detail', args=[cut.pk]), **POPUP)
        self.assertNotContains(response, 'data-testid="injury-add-treatment"')


class ConditionMovesTests(Base):
    def test_a_condition_that_goes_to_another_horse(self):
        """It was recorded for the wrong horse. The treatments stay with
        the horse that got them, and leave the condition. The photos of the
        condition are of the correct horse, so they go with it."""
        cut = self.injury()
        treatment = self.treatment(condition=cut)
        treatment_photo = treatments.attach_photos(treatment, [_photo()], user=self.user)[0][0]
        shown, deleted = injury_photos.attach_photos(cut, [_photo('1.jpg'), _photo('2.jpg')], user=self.user)[0]
        deleted.soft_delete(self.user)

        response = self.client.post(reverse('condition_update', args=[cut.pk]), {
            'horse': self.wren.pk, 'name': cut.name, 'kind': 'injury', 'status': 'active',
            'diagnosed_date': cut.diagnosed_date.isoformat(),
        })

        self.assertEqual(response.status_code, 302)
        treatment.refresh_from_db()
        self.assertEqual((treatment.horse, treatment.condition), (self.otis, None))
        horse_of = dict(HorsePhoto.all_objects.values_list('pk', 'horse__name'))
        self.assertEqual(horse_of, {treatment_photo.pk: 'Otis', shown.pk: 'Wren', deleted.pk: 'Wren'})


class AccessTests(Base):
    def test_view_on_health_cannot_add_edit_or_delete(self):
        treatment = self.treatment()
        self.client.force_login(make_user_with_access('watcher', health='view', horses='view'))
        self.assertNotEqual(self.client.get(self.add_url).status_code, 200)
        self.assertNotEqual(self.client.post(self.add_url, self.data()).status_code, 302)
        self.client.post(reverse('treatment_update', args=[treatment.pk]), self.data(what='Changed'))
        self.client.post(reverse('treatment_delete', args=[treatment.pk]))
        treatment.refresh_from_db()
        self.assertEqual(treatment.what, 'Changed the bandage')
        self.assertEqual(Treatment.objects.count(), 1)

    def test_the_record_tile_needs_full_on_health(self):
        response = self.client.get(self.page)
        self.assertContains(response, 'data-testid="record-treatment-tile"')
        self.client.force_login(make_user_with_access('watcher', health='view', horses='view'))
        response = self.client.get(self.page)
        self.assertNotContains(response, 'data-testid="record-treatment-tile"')
