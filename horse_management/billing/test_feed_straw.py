"""Straw is a feed type, and its cost goes to the Straw/Bedding category."""

from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase, TestCase

from core.roles_testutils import make_admin

from .models import FeedStock, FeedType, YardCost, feed_cost_category


class CostCategoryTests(SimpleTestCase):
    def test_each_feed_type_has_the_right_cost_category(self):
        self.assertEqual(feed_cost_category(FeedType.HAY), 'hay')
        self.assertEqual(feed_cost_category(FeedType.HAYLAGE), 'hay')
        self.assertEqual(feed_cost_category(FeedType.STRAW), 'straw')
        self.assertEqual(feed_cost_category(FeedType.HARD_FEED), 'feed')
        self.assertEqual(feed_cost_category(FeedType.OTHER), 'feed')


class StrawDeliveryTests(TestCase):
    def test_a_straw_delivery_is_a_straw_cost(self):
        self.client.force_login(make_admin(username='straw-admin'))
        response = self.client.post('/billing/feed-stock/add/', {
            'date': date.today().isoformat(), 'entry_type': 'delivery', 'feed_type': 'straw',
            'unit': 'small_bales', 'quantity': '40', 'cost': '160',
        })
        self.assertEqual(response.status_code, 302, getattr(response, 'context', None) and response.context['form'].errors)
        self.assertTrue(FeedStock.objects.filter(feed_type='straw', quantity=Decimal('40')).exists())
        self.assertEqual(YardCost.objects.get().category, 'straw')
