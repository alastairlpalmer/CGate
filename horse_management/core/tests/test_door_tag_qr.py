"""The QR code on a door tag (docs/DOOR_TAG_QR_PLAN.md): the secret
address ``/t/<key>/``, the scan, the page for visitors, the EquiTab code
and the Quick log card."""

import re
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core import tag_links
from core.models import BusinessSettings, Horse, HorseTagLink, Role
from core.roles_testutils import make_admin, make_user_with_access
from organisations.context import organisation_context
from organisations.middleware import SESSION_KEY
from organisations.models import Organisation
from organisations.roles import set_role

User = get_user_model()


def _jpeg():
    import io

    from PIL import Image

    out = io.BytesIO()
    Image.new('RGB', (40, 30), '#14805A').save(out, 'JPEG')
    return out.getvalue()


class TagLinkTests(TestCase):
    def setUp(self):
        self.horse = Horse.objects.create(name='Hedgerow Star')

    def test_a_key_is_made_once(self):
        key = tag_links.key_for(self.horse)
        self.assertEqual(len(key), 16)
        self.assertEqual(tag_links.key_for(self.horse), key)
        self.assertEqual(HorseTagLink.objects.count(), 1)

    def test_keys_for_many_horses_in_few_queries(self):
        horses = [Horse.objects.create(name=f'Horse {i}') for i in range(5)]
        with self.assertNumQueries(4):  # read, savepoint, insert, release
            keys = tag_links.keys_for(horses)
        self.assertEqual(len(set(keys.values())), 5)
        with self.assertNumQueries(1):
            self.assertEqual(tag_links.keys_for(horses), keys)

    def test_a_new_key_stops_the_old_one(self):
        old = tag_links.key_for(self.horse)
        new = tag_links.new_key(self.horse)
        self.assertNotEqual(old, new)
        self.assertIsNone(tag_links.find(old))
        self.assertEqual(tag_links.find(new).horse, self.horse)

    def test_find_refuses_nonsense(self):
        for key in ('', 'x' * 33, 'nothing-here'):
            self.assertIsNone(tag_links.find(key))

    def test_a_paused_yard_s_codes_stop(self):
        key = tag_links.key_for(self.horse)
        Organisation.objects.filter(pk=self.horse.organisation_id).update(status=Organisation.Status.SUSPENDED)
        self.assertIsNone(tag_links.find(key))


class BrandedCodeTests(SimpleTestCase):
    url = 'https://yard.example/t/AbCdEfGhIjKlMnOp/'

    def test_error_correction_h_and_a_small_hole(self):
        from racing import qr_brand

        n, cells, (c0, r0, w, h) = qr_brand.squares(self.url)
        self.assertLess(w * h / (n * n), 0.10)
        # In the exact middle.
        self.assertEqual(c0 * 2 + w, n)
        self.assertEqual(r0 * 2 + h, n)
        self.assertFalse(any(c0 <= c < c0 + w and r0 <= r < r0 + h for c, r in cells))

    def test_the_screen_code_is_teal_with_the_mark(self):
        from racing.templatetags.racing_tags import qr_svg

        svg = qr_svg(self.url + '?a=<b>')
        self.assertIn('#1C4A4A', svg)
        self.assertIn('#88B4A5', svg)
        self.assertIn('fill="#FFFFFF"', svg)
        self.assertNotIn('yard.example', svg)
        self.assertNotIn('<b>', svg)

    def test_the_mark_path_is_read(self):
        from racing import qr_brand

        self.assertEqual(len(qr_brand.mark_paths()), 2)
        letters = set(re.findall('[A-Za-z]', ''.join(qr_brand.mark_paths())))
        self.assertLessEqual(letters, {'M', 'L', 'C', 'Z'})
        self.assertIn('C', letters)

    def test_a_phone_can_read_the_printed_code(self):
        try:
            import fitz  # noqa: F401
            import zxingcpp  # noqa: F401
        except ImportError:
            self.skipTest('zxing-cpp and pymupdf are not installed')
        import io

        import fitz
        import zxingcpp
        from PIL import Image

        from racing.door_tag_pdf import TagContent, render

        pdf = render([TagContent(name='Hedgerow Star', qr_url=self.url)], 'A6', 'tag')
        page = fitz.open(stream=pdf)[0]
        image = Image.open(io.BytesIO(page.get_pixmap(dpi=150).tobytes('png')))
        self.assertEqual([code.text for code in zxingcpp.read_barcodes(image)], [self.url])


@override_settings(RACING_ENABLED=True)
class ScanTests(TestCase):
    def setUp(self):
        cache.clear()
        from racing.models import DoorTagSettings

        self.yard = Organisation.objects.default()
        Organisation.objects.filter(pk=self.yard.pk).update(racing_enabled=True)
        DoorTagSettings(show_qr=True).save()
        settings_row = BusinessSettings.get_settings()
        settings_row.business_name = 'Hill Yard'
        settings_row.phone = '01234 567 890'
        settings_row.save()
        self.horse = Horse.objects.create(name='Hedgerow Star')
        self.key = tag_links.key_for(self.horse)
        self.url = reverse('horse_scan', args=[self.key])

    def test_the_tag_holds_the_scan_address_not_the_id(self):
        admin = make_admin()
        self.client.force_login(admin)
        response = self.client.get(reverse('racing:door_tag_pdf', args=[self.horse.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.url, f'/t/{self.key}/')

    def test_the_preview_makes_no_key(self):
        other = Horse.objects.create(name='Zest')
        self.client.force_login(make_admin())
        response = self.client.get(reverse('racing:door_tag_edit', args=[other.pk]))
        self.assertContains(response, 'data-testid="tag-qr"')
        self.assertContains(response, 'Scan me')
        self.assertFalse(HorseTagLink.objects.filter(horse=other).exists())
        self.assertNotContains(response, 'data-testid="new-qr-code"')

    def test_staff_go_to_the_horse_page_with_quick_log(self):
        self.client.force_login(make_admin())
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('horse_detail', args=[self.horse.pk]) + '?scan=1',
                             fetch_redirect_response=False)

    def test_staff_view_access_is_enough(self):
        self.client.force_login(make_user_with_access('viewer', horses='view', dashboard='view'))
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_a_visitor_sees_the_tag_facts_and_the_yard_phone(self):
        from racing.door_tags import tag_of

        tag = tag_of(self.horse)
        tag.notes = 'Kicks. No hay nets.'
        tag.save()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Hedgerow Star')
        self.assertContains(response, 'Kicks. No hay nets.')
        self.assertContains(response, 'href="tel:01234567890"')
        self.assertContains(response, 'Hill Yard runs on EquiTab')
        self.assertContains(response, 'utm_source=door-tag')
        self.assertContains(response, 'css/marketing.css')
        self.assertContains(response, f'next=%2Ft%2F{self.key}%2F')
        self.assertNotContains(response, 'data-testid="tag-guest-photo"')
        self.assertEqual(response['Cache-Control'], 'private, no-store')
        self.assertEqual(response['Referrer-Policy'], 'no-referrer')
        self.assertIn('noindex', response['X-Robots-Tag'])

    def test_a_visitor_never_sees_the_owners(self):
        from core.models import Owner, OwnershipShare

        owner = Owner.objects.create(name='Lady Secret')
        OwnershipShare.objects.create(horse=self.horse, owner=owner, share_percentage=Decimal("100"))
        response = self.client.get(self.url)
        self.assertNotContains(response, 'Lady Secret')

    def test_the_yard_can_turn_the_page_off(self):
        from racing.models import DoorTagSettings

        row = DoorTagSettings.objects.get()
        row.guest_page = False
        row.save()
        response = self.client.get(self.url)
        self.assertNotContains(response, 'data-testid="tag-guest-name"')
        self.assertContains(response, 'data-testid="tag-call-yard"')

    def test_the_photo_only_when_the_yard_turns_it_on(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from racing.models import DoorTagSettings

        photo_url = reverse('horse_scan_photo', args=[self.key])
        self.horse.photo = SimpleUploadedFile('star.jpg', _jpeg(), content_type='image/jpeg')
        self.horse.save()
        self.assertEqual(self.client.get(photo_url).status_code, 404)
        row = DoorTagSettings.objects.get()
        row.guest_photo = True
        row.save()
        self.assertContains(self.client.get(self.url), 'data-testid="tag-guest-photo"')
        response = self.client.get(photo_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Cache-Control'], 'private, no-store')

    def test_a_departed_horse(self):
        Horse.objects.filter(pk=self.horse.pk).update(is_active=False)
        response = self.client.get(self.url)
        self.assertContains(response, 'This horse is no longer at Hill Yard')
        self.assertNotContains(response, 'data-testid="tag-guest-name"')
        # Staff still get the horse's page.
        self.client.force_login(make_admin())
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_an_old_code_says_it_no_longer_works(self):
        tag_links.new_key(self.horse)
        response = self.client.get(self.url)
        self.assertContains(response, 'This code no longer works', status_code=404)

    @override_settings(TAG_SCAN_WRONG_LIMIT_PER_IP=3)
    def test_wrong_keys_are_limited(self):
        for _ in range(3):
            self.assertEqual(self.client.get('/t/wrong-key-here/').status_code, 404)
        self.assertEqual(self.client.get('/t/wrong-key-here/').status_code, 429)

    @override_settings(TAG_SCAN_GUEST_LIMIT_PER_IP=2)
    def test_visitor_pages_are_limited_but_staff_are_not(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.get(self.url).status_code, 429)
        self.client.force_login(make_admin())
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_a_farrier_login_sees_the_visitor_page(self):
        farrier = make_user_with_access('farrier', farrier_portal='full')
        self.client.force_login(farrier)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-testid="tag-guest-name"')

    def test_a_vet_login_sees_the_visitor_page(self):
        vet = make_user_with_access('vet', cvet='full')
        self.client.force_login(vet)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-testid="tag-guest-name"')

    def test_a_person_with_no_horse_access_sees_the_visitor_page(self):
        self.client.force_login(make_user_with_access('feed', feed='full', dashboard='view'))
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_new_code_buttons(self):
        self.client.force_login(make_admin())
        edit = reverse('racing:door_tag_edit', args=[self.horse.pk])
        self.assertContains(self.client.get(edit), 'data-testid="new-qr-code"')
        response = self.client.post(reverse('racing:door_tag_new_code', args=[self.horse.pk]))
        self.assertRedirects(response, edit, fetch_redirect_response=False)
        self.assertIsNone(tag_links.find(self.key))
        other = Horse.objects.create(name='Zest')
        keys = tag_links.keys_for([self.horse, other])
        response = self.client.post(reverse('racing:door_tags_new_codes'))
        self.assertEqual(response.status_code, 302)
        for key in keys.values():
            self.assertIsNone(tag_links.find(key))

    def test_new_codes_need_full_access(self):
        self.client.force_login(make_user_with_access('viewer', horses='view', dashboard='view'))
        response = self.client.post(reverse('racing:door_tag_new_code', args=[self.horse.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(tag_links.find(self.key).horse, self.horse)


@override_settings(RACING_ENABLED=True)
class TwoYardScanTests(TestCase):
    def setUp(self):
        cache.clear()
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b', racing_enabled=True)
        with organisation_context(self.yard_b):
            from racing.models import DoorTagSettings

            DoorTagSettings(show_qr=True).save()
            row = BusinessSettings.get_settings()
            row.business_name = 'Yard B'
            row.save()
            self.horse = Horse.objects.create(name='Far Away')
            self.key = tag_links.key_for(self.horse)
            self.admin_b = Role.objects.get_or_create(name='Administrator', defaults={'is_system': True})[0]
        self.url = reverse('horse_scan', args=[self.key])

    def test_a_member_of_both_yards_changes_yard(self):
        ann = make_admin('ann')  # Administrator in yard A
        set_role(ann, self.admin_b)
        self.client.force_login(ann)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('horse_detail', args=[self.horse.pk]) + '?scan=1',
                             fetch_redirect_response=False)
        self.assertEqual(self.client.session[SESSION_KEY], self.yard_b.pk)
        page = self.client.get(response['Location'])
        self.assertContains(page, 'Far Away')
        self.assertContains(page, 'data-testid="quick-log-card"')

    def test_staff_of_another_yard_see_the_visitor_page(self):
        self.client.force_login(make_admin('bob'))  # yard A only
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Far Away')
        self.assertContains(response, 'Yard B runs on EquiTab')
        self.assertNotIn(SESSION_KEY, self.client.session)


@override_settings(RACING_ENABLED=True)
class QuickLogTests(TestCase):
    def setUp(self):
        from billing.models import ServiceItem

        self.horse = Horse.objects.create(name='Hedgerow Star')
        self.items = [
            ServiceItem.objects.create(name=name, price=Decimal(price), sort_order=i)
            for i, (name, price) in enumerate(
                [('Clip', '45'), ('Rug change', '5'), ('Turnout', '8'), ('Bath', '10'),
                 ('Lunge', '15'), ('Walker', '6'), ('Plaiting', '20')])
        ]
        self.page = reverse('horse_detail', args=[self.horse.pk])

    def test_the_most_used_first_then_the_price_list(self):
        from billing import quick_log
        from billing.models import ExtraCharge
        from django.utils import timezone

        from core.models import Owner

        owner = Owner.objects.create(name='Ann')
        for _ in range(2):
            ExtraCharge.objects.create(horse=self.horse, owner=owner, description='Plaiting', amount=Decimal('20'),
                                       date=timezone.localdate(), charge_type='other')
        names = [item.name for item in quick_log.services()]
        self.assertEqual(names, ['Plaiting', 'Clip', 'Rug change', 'Turnout', 'Bath', 'Lunge'])

    def test_health_services_have_their_own_forms(self):
        from billing import quick_log
        from billing.models import ServiceItem

        ServiceItem.objects.create(name='Flu jab', price=Decimal('60'), category='vaccination')
        ServiceItem.objects.create(name='Box to Newbury', price=Decimal('90'), category='transport', sort_order=0)
        names = [item.name for item in quick_log.services()]
        self.assertNotIn('Flu jab', names)
        self.assertIn('Box to Newbury', names)

    def test_the_card_shows_only_after_a_scan(self):
        self.client.force_login(make_admin())
        self.assertNotContains(self.client.get(self.page), 'data-testid="quick-log-card"')
        response = self.client.get(self.page + '?scan=1')
        self.assertContains(response, 'data-testid="quick-log-card"')
        self.assertContains(response, 'data-testid="quick-log-service"', count=6)
        self.assertContains(response, f'{reverse("charge_create")}?horse={self.horse.pk}&amp;service={self.items[0].pk}')

    def test_the_charge_popup_is_filled_in(self):
        self.client.force_login(make_admin())
        item = self.items[0]
        response = self.client.get(
            reverse('charge_create'), {'horse': self.horse.pk, 'service': item.pk},
            HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')
        form = response.context['form']
        self.assertEqual(form.initial['description'], 'Clip')
        self.assertEqual(form.initial['amount'], Decimal('45'))
        self.assertEqual(str(form.initial['service_item']), str(item.pk))
        # The sheet shows the page's form, with the horse ticked.
        self.assertEqual(form.initial['horses'], [str(self.horse.pk)])
        self.assertContains(response, 'value="Clip"')

    def test_a_requester_gets_the_request_popup_filled_in(self):
        user = make_user_with_access('groom', horses='view', charge_requests='full', dashboard='view')
        self.client.force_login(user)
        response = self.client.get(self.page + '?scan=1')
        self.assertContains(response, f'{reverse("charge_request_create")}?horse={self.horse.pk}&amp;service=')
        response = self.client.get(
            reverse('charge_request_create'), {'horse': self.horse.pk, 'service': self.items[1].pk},
            HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')
        self.assertEqual(response.context['form'].initial['description'], 'Rug change')

    def test_a_biller_sent_to_charges_keeps_the_service(self):
        self.client.force_login(make_admin())
        response = self.client.get(reverse('charge_request_create'),
                                   {'horse': self.horse.pk, 'service': self.items[1].pk})
        self.assertEqual(response.status_code, 302)
        self.assertIn(f'service={self.items[1].pk}', response['Location'])
        self.assertIn(f'horse={self.horse.pk}', response['Location'])

    def test_no_charge_access_still_gets_add_note(self):
        self.client.force_login(make_user_with_access('viewer', horses='full', dashboard='view'))
        response = self.client.get(self.page + '?scan=1')
        self.assertContains(response, 'data-testid="quick-log-note"')
        self.assertNotContains(response, 'data-testid="quick-log-service"')
