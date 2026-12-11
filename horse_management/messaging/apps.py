from django.apps import AppConfig


class MessagingConfig(AppConfig):
    """Photos and notes from a messaging app (docs/MESSAGING_CAPTURE_PLAN.md)."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'messaging'
    verbose_name = 'Messaging capture'

    # Multi-tenancy (organisations/registry.py): the group of each model.
    organisation_groups = {
        'ChatLink': 'yard_data',
        'LinkCode': 'yard_data',
        'Capture': 'yard_data',
    }
