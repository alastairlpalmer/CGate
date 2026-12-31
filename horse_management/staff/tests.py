"""The Staff page (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase S1).

People, emergency contacts (encrypted, Full only, deleted when the person
leaves), certificates and their reminder, the Office figure and link, the
Training rider link, and the personal data tools.
"""

import io
import zipfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core import nav, sections
from core.dashboard import attention, metrics
from core.gdpr import apply_retention
from core.roles_testutils import make_admin, make_user_with_access

from . import gdpr
from .forms import StaffMemberForm
from .models import Certificate, StaffMember

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}

# A small valid PNG (1x1 pixel).
PNG = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
    b'\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
)


class StaffBase(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.office = make_admin(username='office')
        self.viewer = make_user_with_access('viewer', staff='view')
        self.nobody = make_user_with_access('nobody', horses='view')
        self.person = StaffMember.objects.create(
            name='Pat Groom', job_title='Groom', phone='07700 900123',
            emergency_name='Sam Groom', emergency_phone='07700 900456', emergency_relationship='Partner',
            notes='Prefers mornings',
        )

    def _certificate(self, days, person=None, **fields):
        fields.setdefault('kind', Certificate.Kind.FIRST_AID)
        return Certificate.objects.create(
            staff=person or self.person, expiry_date=self.today + timedelta(days=days), **fields,
        )

    def _post_person(self, data, pk=None, **extra):
        fields = {'name': 'Pat Groom', 'job_title': 'Groom', 'phone': '07700 900123', 'email': '',
                  'start_date': '', 'end_date': '', 'user': '', 'notes': '',
                  'emergency_name': '', 'emergency_phone': '', 'emergency_relationship': ''}
        fields.update(data)
        url = reverse('staff_update', args=[pk]) if pk else reverse('staff_create')
        return self.client.post(url, fields, **extra)


class AccessTests(StaffBase):
    def test_hidden_cannot_open_the_page(self):
        self.client.force_login(self.nobody)
        self.assertEqual(self.client.get(reverse('staff_list')).status_code, 302)
        self.assertEqual(self.client.get(reverse('staff_detail', args=[self.person.pk])).status_code, 302)

    def test_view_sees_names_jobs_phones_and_certificates(self):
        self._certificate(10)
        self.client.force_login(self.viewer)
        response = self.client.get(reverse('staff_list'))
        self.assertContains(response, 'Pat Groom')
        self.assertContains(response, 'Groom')
        self.assertContains(response, 'tel:07700 900123')
        self.assertContains(response, 'First aid due')
        self.assertNotContains(response, 'data-testid="add-staff"')
        self.assertNotContains(response, reverse('staff_update', args=[self.person.pk]))

    def test_full_can_edit_each_person_from_the_list(self):
        self.client.force_login(self.office)
        response = self.client.get(reverse('staff_list'))
        self.assertContains(response, 'data-testid="edit-person"')
        self.assertContains(response, 'data-testid="edit-person-card"')
        self.assertContains(response, reverse('staff_update', args=[self.person.pk]))

    def test_view_does_not_see_the_emergency_contact_or_notes(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse('staff_detail', args=[self.person.pk]))
        self.assertContains(response, 'Pat Groom')
        self.assertNotContains(response, 'Sam Groom')
        self.assertNotContains(response, '07700 900456')
        self.assertNotContains(response, 'Prefers mornings')
        self.assertNotContains(response, 'data-testid="emergency-contact"')
        self.assertNotContains(response, 'data-testid="edit-staff"')
        self.assertNotContains(response, 'data-testid="staff-export"')

    def test_view_cannot_change_export_or_delete(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(reverse('staff_create')).status_code, 302)
        self.assertEqual(self._post_person({'name': 'Someone'}).status_code, 403)
        self.assertEqual(self.client.get(reverse('staff_export', args=[self.person.pk])).status_code, 302)
        self.assertEqual(self.client.post(reverse('staff_delete', args=[self.person.pk])).status_code, 403)
        self.assertEqual(StaffMember.objects.count(), 1)

    def test_view_cannot_open_a_certificate_copy(self):
        cert = self._certificate(100, file=SimpleUploadedFile('first-aid.png', PNG, content_type='image/png'))
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(reverse('certificate_open', args=[cert.pk])).status_code, 302)
        self.assertNotContains(
            self.client.get(reverse('staff_detail', args=[self.person.pk])), 'Open the copy',
        )
        self.client.force_login(self.office)
        response = self.client.get(reverse('certificate_open', args=[cert.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn('first-aid', response['Location'])

    def test_full_sees_the_emergency_contact(self):
        self.client.force_login(self.office)
        response = self.client.get(reverse('staff_detail', args=[self.person.pk]))
        self.assertContains(response, 'Sam Groom')
        self.assertContains(response, 'tel:07700 900456')
        self.assertContains(response, 'Partner')
        self.assertContains(response, 'Prefers mornings')


class AddAndChangeTests(StaffBase):
    def test_full_adds_a_person_in_the_pop_up(self):
        self.client.force_login(self.office)
        response = self.client.get(reverse('staff_create'), **POPUP)
        self.assertTemplateUsed(response, 'includes/popup_form.html')
        response = self._post_person({'name': 'Jo Rider', 'emergency_name': 'Al Rider'}, **POPUP)
        self.assertEqual(response.status_code, 204)
        person = StaffMember.objects.get(name='Jo Rider')
        self.assertTrue(person.is_active)
        self.assertEqual(person.emergency_name, 'Al Rider')

    def test_the_emergency_contact_is_encrypted_in_the_database(self):
        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT emergency_name, emergency_phone FROM staff_staffmember WHERE id = %s', [self.person.pk],
            )
            name, phone = cursor.fetchone()
        self.assertNotIn('Sam Groom', name)
        self.assertNotIn('900456', phone)
        self.assertEqual(StaffMember.objects.get(pk=self.person.pk).emergency_name, 'Sam Groom')

    def test_sites_are_offered_when_the_yard_has_them(self):
        from core.models import Location
        Location.objects.create(name='Top Field', site='Somerford')
        Location.objects.create(name='Barn', site='Colgate')
        form = StaffMemberForm()
        self.assertEqual([value for value, _ in form.fields['sites'].choices], ['Colgate', 'Somerford'])
        self.client.force_login(self.office)
        self._post_person({'sites': ['Colgate']}, pk=self.person.pk)
        self.person.refresh_from_db()
        self.assertEqual(self.person.sites, ['Colgate'])

    def test_no_sites_box_without_sites(self):
        self.assertNotIn('sites', StaffMemberForm().fields)

    def test_a_login_can_link_to_one_person_only(self):
        self.person.user = self.viewer
        self.person.save()
        form = StaffMemberForm()
        self.assertNotIn(self.viewer, form.fields['user'].queryset)
        self.assertIn(self.viewer, StaffMemberForm(instance=self.person).fields['user'].queryset)


class LeaverTests(StaffBase):
    def test_the_day_they_left_makes_a_leaver_and_deletes_the_emergency_contact(self):
        self.client.force_login(self.office)
        self._post_person({
            'end_date': self.today.isoformat(),
            'emergency_name': 'Sam Groom', 'emergency_phone': '07700 900456',
        }, pk=self.person.pk)
        self.person.refresh_from_db()
        self.assertFalse(self.person.is_active)
        self.assertEqual(self.person.emergency_name, '')
        self.assertEqual(self.person.emergency_phone, '')
        # Not in the history either.
        self.assertFalse(self.person.history.exclude(emergency_name='').exists())
        self.assertEqual(self.client.get(reverse('staff_list')).context['people'], [])
        self.assertEqual(
            [p.name for p in self.client.get(reverse('staff_list') + '?left=1').context['people']], ['Pat Groom'],
        )

    def test_the_day_they_left_cannot_be_in_the_future(self):
        self.client.force_login(self.office)
        response = self._post_person({'end_date': (self.today + timedelta(days=1)).isoformat()}, pk=self.person.pk)
        self.assertEqual(response.status_code, 200)
        self.assertIn('end_date', response.context['form'].errors)

    def test_a_leaver_certificate_is_no_reminder(self):
        self._certificate(5)
        self.person.is_active = False
        self.person.save()
        items = attention.collect(self.office, kinds={'certificate'})
        self.assertEqual(items, [])


class CertificateTests(StaffBase):
    def test_add_a_certificate_in_the_pop_up(self):
        self.client.force_login(self.office)
        response = self.client.post(reverse('certificate_create', args=[self.person.pk]), {
            'kind': 'trailer_licence', 'title': '', 'number': 'TL-1',
            'expiry_date': (self.today + timedelta(days=400)).isoformat(),
        }, **POPUP)
        self.assertEqual(response.status_code, 204)
        cert = Certificate.objects.get()
        self.assertEqual(cert.staff, self.person)
        self.assertEqual(cert.label, 'Trailer licence')
        self.assertEqual(cert.state(self.today), 'valid')

    def test_other_needs_a_name(self):
        self.client.force_login(self.office)
        response = self.client.post(reverse('certificate_create', args=[self.person.pk]), {
            'kind': 'other', 'title': '', 'number': '', 'expiry_date': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('title', response.context['form'].errors)

    def test_delete_a_certificate(self):
        cert = self._certificate(10)
        self.client.force_login(self.office)
        self.client.post(reverse('certificate_delete', args=[cert.pk]))
        self.assertFalse(Certificate.objects.exists())


class ReminderTests(StaffBase):
    def test_a_certificate_due_in_30_days_shows_in_notifications(self):
        cert = self._certificate(30)
        self._certificate(31, kind=Certificate.Kind.TRAILER)
        items = attention.collect(self.viewer, kinds={'certificate'})
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item.kind, 'certificate')
        self.assertEqual(item.title, 'Pat Groom')
        self.assertEqual(item.detail, 'First aid expires in 30 days')
        self.assertEqual(item.severity, 'due')
        self.assertEqual(item.key, f'certificate-{cert.pk}')
        # View has no Update button.
        self.assertEqual(item.actions, [])

    def test_an_expired_certificate_is_overdue(self):
        self._certificate(-3)
        item = attention.collect(self.office, kinds={'certificate'})[0]
        self.assertEqual(item.severity, 'overdue')
        self.assertEqual(item.detail, 'First aid expired 3 days ago')
        self.assertEqual(item.actions[0].label, 'Update')

    def test_a_renewed_certificate_hides_the_old_one(self):
        self._certificate(-3)
        self._certificate(365 * 3)
        self.assertEqual(attention.collect(self.office, kinds={'certificate'}), [])

    def test_two_bhs_stages_are_two_certificates(self):
        self._certificate(10, kind=Certificate.Kind.BHS, title='Stage 2')
        self._certificate(500, kind=Certificate.Kind.BHS, title='Stage 3')
        self.assertEqual(len(attention.collect(self.office, kinds={'certificate'})), 1)

    def test_no_reminder_without_staff_access(self):
        self._certificate(5)
        self.assertEqual(attention.collect(self.nobody, kinds={'certificate'}), [])

    def test_the_reminder_is_on_the_dashboard(self):
        self._certificate(5)
        items = attention.collect(self.office)
        self.assertIn('certificate', {item.kind for item in items})


class OfficeTests(StaffBase):
    def _tiles(self, user):
        # The Dashboard's figures (docs/SECTION_DASHBOARDS_PLAN.md 11, C4).
        items = attention.collect(user)
        return {t['key']: t for t in metrics.build(user, items=items)}

    def test_the_dashboard_figure_counts_certificates(self):
        self._certificate(-1)
        self._certificate(12, kind=Certificate.Kind.TRAILER)
        tile = self._tiles(self.office)['staff']
        self.assertEqual(tile['value'], 2)
        self.assertEqual(tile['meta'], '1 expired · 1 due soon')
        self.assertEqual(tile['tone'], 'alert')
        self.assertEqual(tile['url'], reverse('staff_list') + '?certificates=due')

    def test_no_figure_when_all_are_in_date(self):
        self._certificate(200)
        self.assertNotIn('staff', self._tiles(self.office))

    def test_the_figure_link_lists_only_people_with_certificates_to_renew(self):
        self._certificate(5)
        StaffMember.objects.create(name='Al Fine')
        self.client.force_login(self.office)
        response = self.client.get(reverse('staff_list') + '?certificates=due')
        self.assertContains(response, 'Pat Groom')
        self.assertNotContains(response, 'Al Fine')

    def test_the_nav_marks_staff_under_office(self):
        self.assertEqual(nav.active_key('/staff/'), 'staff')
        self.assertEqual(nav.active_key(f'/staff/{self.person.pk}/'), 'staff')
        self.assertEqual(nav.section_of('/staff/'), 'office')

    def test_the_sidebar_has_the_staff_link(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse('staff_list'))
        self.assertContains(response, 'data-nav="staff"')
        self.client.force_login(self.nobody)
        response = self.client.get(reverse('horse_list'))
        self.assertNotContains(response, 'data-nav="staff"')

    def test_staff_only_opens_staff_from_the_office_group(self):
        user = make_user_with_access('s', dashboard='full', staff='view')
        self.assertEqual(sections.first_url(user, 'office'), reverse('staff_list'))
        self.assertEqual(sections.home_url(user), reverse('dashboard'))


@override_settings(TRAINING_ENABLED=True)
class RiderTests(StaffBase):
    def test_also_a_rider_adds_a_rider(self):
        from training.models import Rider
        self.client.force_login(self.office)
        self.assertIn('also_rider', self.client.get(reverse('staff_create')).context['form'].fields)
        self._post_person({'name': 'Jo Rider', 'also_rider': 'on'})
        person = StaffMember.objects.get(name='Jo Rider')
        rider = Rider.objects.get()
        self.assertEqual(rider.staff, person)
        self.assertEqual(rider.name, 'Jo Rider')
        response = self.client.get(reverse('staff_detail', args=[person.pk]))
        self.assertContains(response, 'Also a rider')

    @override_settings(TRAINING_ENABLED=False)
    def test_no_rider_box_with_training_off(self):
        self.client.force_login(self.office)
        self.assertNotIn('also_rider', self.client.get(reverse('staff_create')).context['form'].fields)

    def test_add_rider_offers_a_member_of_staff(self):
        from training.forms import RiderForm
        from training.models import Rider
        form = RiderForm(data={'staff': self.person.pk, 'name': '', 'user': '', 'position': 1}, show_staff=True)
        self.assertTrue(form.is_valid(), form.errors)
        rider = form.save()
        self.assertEqual(rider.name, 'Pat Groom')
        self.assertEqual(rider.staff, self.person)
        # The person is a rider now: not offered again. Nobody else is
        # on the Staff page, so there is no box.
        self.assertNotIn('staff', RiderForm(show_staff=True).fields)
        self.assertIn(self.person, RiderForm(instance=rider, show_staff=True).fields['staff'].queryset)
        self.assertEqual(Rider.objects.count(), 1)

    def test_no_staff_box_without_staff_access(self):
        from training.forms import RiderForm
        self.assertNotIn('staff', RiderForm(show_staff=False).fields)

    def test_a_rider_still_needs_a_name_without_staff(self):
        from training.forms import RiderForm
        form = RiderForm(data={'staff': '', 'name': '', 'user': '', 'position': 1}, show_staff=True)
        self.assertFalse(form.is_valid())
        self.assertIn('name', form.errors)


class PersonalDataTests(StaffBase):
    def test_export_holds_everything(self):
        self._certificate(10, number='FA-9', file=SimpleUploadedFile('fa.png', PNG, content_type='image/png'))
        self.client.force_login(self.office)
        response = self.client.get(reverse('staff_export', args=[self.person.pk]))
        self.assertEqual(response['Content-Type'], 'application/zip')
        archive = zipfile.ZipFile(io.BytesIO(response.content))
        names = archive.namelist()
        self.assertIn('person.csv', names)
        self.assertIn('certificates.csv', names)
        self.assertTrue(any(name.startswith('certificates/') for name in names))
        person_csv = archive.read('person.csv').decode('utf-8-sig')
        self.assertIn('Sam Groom', person_csv)
        self.assertIn('FA-9', archive.read('certificates.csv').decode('utf-8-sig'))

    def test_export_needs_staff_hours_and_pay(self):
        url = reverse('staff_export', args=[self.person.pk])
        detail = reverse('staff_detail', args=[self.person.pk])
        self.client.force_login(make_user_with_access('people', staff='full'))
        self.assertRedirects(self.client.get(url), detail)
        self.assertNotContains(self.client.get(detail), 'data-testid="staff-export"')
        self.client.force_login(make_user_with_access('payroll', staff='full', staff_hours='view'))
        self.assertEqual(self.client.get(url)['Content-Type'], 'application/zip')
        self.assertContains(self.client.get(detail), 'data-testid="staff-export"')

    def test_delete_removes_the_person_certificates_and_history(self):
        self._certificate(10)
        pk = self.person.pk
        history = self.person.history.model
        self.client.force_login(self.office)
        self.assertContains(self.client.get(reverse('staff_delete', args=[pk])), 'enter the day they left')
        self.client.post(reverse('staff_delete', args=[pk]))
        self.assertFalse(StaffMember.objects.filter(pk=pk).exists())
        self.assertFalse(Certificate.objects.exists())
        self.assertFalse(history.objects.filter(id=pk).exists())

    def test_retention_deletes_leavers_after_6_years(self):
        old = StaffMember.objects.create(
            name='Old Leaver', is_active=False, end_date=self.today - timedelta(days=365 * 6 + 5),
        )
        recent = StaffMember.objects.create(
            name='Recent Leaver', is_active=False, end_date=self.today - timedelta(days=365 * 5),
        )
        result = apply_retention()
        self.assertEqual(result['staff_deleted'], 1)
        self.assertFalse(StaffMember.objects.filter(pk=old.pk).exists())
        self.assertTrue(StaffMember.objects.filter(pk=recent.pk).exists())
        self.assertTrue(StaffMember.objects.filter(pk=self.person.pk).exists())
        self.assertFalse(gdpr.leavers_past_retention().exists())
