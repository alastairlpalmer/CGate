from django.apps import AppConfig


class OwnerUpdatesConfig(AppConfig):
    """Updates to owners about their horses (docs/OWNER_UPDATES.md)."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'owner_updates'
    verbose_name = 'Owner updates'
