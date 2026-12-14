"""Each yard keeps its own list of feed types (Settings, Feed Types)."""

from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from core.models import Location
from core.roles_testutils import make_admin
from messaging import feed
from organisations.context import organisation_context
from organisations.models import Organisation

from .forms import FeedOutForm, FeedStockForm
from .models import FeedOut, FeedStock, FeedType, YardCost


class StartingTypesTests(TestCase):
    def test_a_yard_gets_the_six_starting_types_once(self):
        FeedType.ensure_defaults()
        FeedType.ensure_defaults()
        self.assertEqual(
            sorted(FeedType.objects.values_list('name', 'cost_category')),
            [('Hard Feed', 'feed'), ('Hay', 'hay'), ('Haylage', 'hay'),
             ('Other', 'feed'), ('Straw', 'straw'), ('Supplements', 'supplements')])

    def test_each_yard_has_its_own_types(self):
        other = Organisation.objects.create(name='Vale Stud', slug='vale-stud')
        with organisation_context(other):
            FeedType.ensure_defaults()
            FeedType.objects.create(name='Chaff')
            self.assertEqual(FeedType.objects.count(), 7)
        with organisation_context(1):
            FeedType.ensure_defaults()
            self.assertEqual(FeedType.objects.count(), 6)
            self.assertIsNone(FeedType.named('Chaff'))


class SettingsTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin(username='feed-admin'))
        FeedType.ensure_defaults()

    def test_the_settings_page_lists_the_types(self):
        response = self.client.get(reverse('app_settings'))
        self.assertContains(response, 'id="set-feed-types"')
        self.assertContains(response, 'Haylage')

    def test_add_a_type(self):
        response = self.client.post(reverse('feed_type_create'), {
            'name': '  Sugar   beet ', 'cost_category': 'feed'})
        self.assertEqual(response.status_code, 302)
        added = FeedType.named('Sugar beet')
        self.assertEqual(added.cost_category, 'feed')
        self.assertTrue(added.is_active)

    def test_a_name_is_used_once_in_a_yard(self):
        response = self.client.post(reverse('feed_type_create'), {
            'name': 'hay', 'cost_category': 'hay', 'is_active': 'on'})
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], 'name', 'Your yard has a feed type with this name.')
        self.assertEqual(FeedType.objects.filter(name__iexact='hay').count(), 1)

    def test_rename_keeps_the_records(self):
        hay = FeedType.starting('hay')
        record = FeedStock.objects.create(site='Main', feed_type=hay, date=date.today(), quantity=5)
        response = self.client.post(reverse('feed_type_update', args=[hay.pk]), {
            'name': 'Meadow hay', 'cost_category': 'hay', 'is_active': 'on'})
        self.assertEqual(response.status_code, 302)
        record.refresh_from_db()
        self.assertEqual(record.feed_type.name, 'Meadow hay')

    def test_remove_deletes_a_type_with_no_records(self):
        other = FeedType.starting('other')
        self.client.post(reverse('feed_type_remove', args=[other.pk]))
        self.assertFalse(FeedType.objects.filter(pk=other.pk).exists())

    def test_remove_stops_using_a_type_with_records(self):
        hay = FeedType.starting('hay')
        FeedStock.objects.create(site='Main', feed_type=hay, date=date.today(), quantity=5)
        self.client.post(reverse('feed_type_remove', args=[hay.pk]))
        hay.refresh_from_db()
        self.assertFalse(hay.is_active)
        self.assertEqual(FeedStock.objects.count(), 1)

    def test_remove_needs_post(self):
        other = FeedType.starting('other')
        self.assertEqual(self.client.get(reverse('feed_type_remove', args=[other.pk])).status_code, 405)

    def test_a_type_of_another_yard_cannot_be_changed(self):
        yard = Organisation.objects.create(name='Vale Stud', slug='vale-stud')
        with organisation_context(yard):
            theirs = FeedType.objects.create(name='Chaff')
        self.assertEqual(self.client.post(reverse('feed_type_remove', args=[theirs.pk])).status_code, 404)
        with organisation_context(yard):
            self.assertTrue(FeedType.objects.filter(pk=theirs.pk).exists())


class FormTests(TestCase):
    def test_forms_hide_a_type_not_in_use(self):
        FeedType.ensure_defaults()
        straw = FeedType.starting('straw')
        straw.is_active = False
        straw.save()
        for form_class in (FeedOutForm, FeedStockForm):
            with self.subTest(form_class.__name__):
                self.assertNotIn(straw, form_class().fields['feed_type'].queryset)

    def test_a_record_keeps_its_own_type_when_it_is_not_in_use(self):
        straw = FeedType.starting('straw')
        record = FeedStock.objects.create(site='Main', feed_type=straw, date=date.today(), quantity=5)
        straw.is_active = False
        straw.save()
        self.assertIn(straw, FeedStockForm(instance=record).fields['feed_type'].queryset)


class CostCategoryTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin(username='straw-admin'))

    def test_a_straw_delivery_is_a_straw_cost(self):
        response = self.client.post('/billing/feed-stock/add/', {
            'date': date.today().isoformat(), 'entry_type': 'delivery',
            'feed_type': FeedType.starting('straw').pk,
            'unit': 'small_bales', 'quantity': '40', 'cost': '160',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(FeedStock.objects.filter(feed_type__name='Straw', quantity=Decimal('40')).exists())
        self.assertEqual(YardCost.objects.get().category, 'straw')

    def test_a_new_type_uses_the_category_the_yard_chose(self):
        chaff = FeedType.objects.create(name='Chaff', cost_category='supplements')
        self.client.post('/billing/feed-stock/add/', {
            'date': date.today().isoformat(), 'entry_type': 'delivery', 'feed_type': chaff.pk,
            'unit': 'bags', 'quantity': '4', 'cost': '40',
        })
        self.assertEqual(YardCost.objects.get().category, 'supplements')


class MessageTests(TestCase):
    def test_parse_finds_a_yard_type(self):
        names = ('Hay', 'Sugar Beet', 'Chaff')
        self.assertEqual(feed.parse('fed 2 bags of sugar beet top field', names)[2], 'Sugar Beet')
        self.assertEqual(feed.parse('fed 3 bags chaff top field', names)[2], 'Chaff')

    def test_a_bale_with_no_hay_type_asks_the_feed(self):
        self.assertEqual(feed.parse('fed a bale top field', ('Haylage',))[2], '')

    def test_a_message_saves_a_yard_type(self):
        from messaging import capture
        from messaging.models import ChatLink, Platform
        from messaging.tests.test_capture import data_of, no_fetch

        user = make_admin(username='chaff-admin')
        link = ChatLink.objects.create(user=user, platform=Platform.TELEGRAM, external_id='777')
        Location.objects.create(name='Top Field', site='Home')
        FeedType.ensure_defaults()
        FeedType.objects.create(name='Chaff')
        reply = capture.new_text(link, 'fed 3 bags of chaff top field', 'c1')
        capture.press(link, data_of(reply, 'Save'), no_fetch)
        self.assertEqual(FeedOut.objects.get().feed_type.name, 'Chaff')
