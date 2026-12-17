"""Shared caches and two yards (multi-tenancy wave 1, step 4).

The cache is shared by all yards. A value that comes from one yard's data
needs a key for that yard, or must always be counted for the same yard.
"""

from django.core.cache import cache
from django.test import TestCase

from core.models import BusinessSettings, Horse
from core.templatetags.ui_extras import business_name
from marketing.stats import about_stats
from organisations.context import organisation_context
from organisations.models import Organisation


class SharedCacheTests(TestCase):

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        for yard, name in ((self.yard_a, 'Hill Farm'), (self.yard_b, 'Vale Stud')):
            with organisation_context(yard):
                row = BusinessSettings.get_settings()
                row.business_name = name
                row.save()

    def test_each_yard_sees_its_own_name(self):
        with organisation_context(self.yard_a):
            self.assertEqual(business_name(), 'Hill Farm')  # now in the cache
        with organisation_context(self.yard_b):
            self.assertEqual(business_name(), 'Vale Stud')

    def test_a_saved_name_clears_only_that_yard_s_cache(self):
        with organisation_context(self.yard_a):
            business_name()
        with organisation_context(self.yard_b):
            business_name()
            row = BusinessSettings.get_settings()
            row.business_name = 'Vale Stud Two'
            row.save()
            self.assertEqual(business_name(), 'Vale Stud Two')
        with organisation_context(self.yard_a):
            self.assertEqual(business_name(), 'Hill Farm')

    def test_the_about_page_numbers_are_always_our_own_yard(self):
        with organisation_context(self.yard_b):
            Horse.objects.create(name='Yard B horse one')
            Horse.objects.create(name='Yard B horse two')
        with organisation_context(self.yard_a):
            Horse.objects.create(name='Our horse')
        # Yard B opens the page first, so its request fills the cache.
        with organisation_context(self.yard_b):
            stats = dict((words, number) for number, words in about_stats())
        self.assertEqual(stats.get('horse on EquiTab'), 1)
        self.assertNotIn('horses on EquiTab', stats)
