from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'payments'
    verbose_name = 'Online payments'

    # Multi-tenancy (organisations/registry.py): the group of each model of
    # this app, kept with the app as C-vet does (cvet/apps.py).
    organisation_groups = {
        # One row for each yard: its connected account with the provider.
        'PaymentAccount': 'yard_settings',
        # The yard's own data.
        'PaymentLink': 'yard_data',
        'CheckoutAttempt': 'yard_data',
        # An event from the provider. It has a yard once the app finds the
        # yard from the event's account; an event for no known account has none.
        'WebhookEvent': 'platform_with_yard',
    }
