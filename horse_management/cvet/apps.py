from django.apps import AppConfig


class CvetConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cvet'
    verbose_name = 'C-vet'

    # Multi-tenancy (organisations/registry.py): the group of each model of
    # this app. Kept here, not in the registry, so that no code outside cvet
    # names the clinical models (tests_ownership.TripwireTests).
    organisation_groups = {
        # The practice's own data, kept for one practice by its practice key.
        'Practice': 'practice',
        'PracticeMember': 'practice',
        'Client': 'practice',
        'ClientHorse': 'practice',
        'Visit': 'practice',
        'ClinicalNote': 'practice',
        'PriceItem': 'practice',
        'NoteLine': 'practice',
        'Bill': 'practice',
        'BillLine': 'practice',
        'ClinicalFile': 'practice',
        'SyncReceipt': 'practice',
        # The link between a practice and a yard: gets the yard key.
        'PracticeYardLink': 'yard_data',
    }

    def ready(self):
        from . import signals  # noqa: F401
