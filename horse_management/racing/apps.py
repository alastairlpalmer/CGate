from django.apps import AppConfig


class RacingConfig(AppConfig):
    """Racing yards (docs/MODULES_PLAN.md, section 6a). First part: racing
    colours and door tags (docs/DOOR_TAGS_PLAN.md)."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'racing'
    verbose_name = 'Racing'

    # Multi-tenancy (organisations/registry.py): the group of each model of
    # this app, kept with the module (docs/MODULES_PLAN.md).
    organisation_groups = {
        'RacingColours': 'yard_data',
        'DoorTag': 'yard_data',
        'DoorTagSettings': 'yard_settings',
    }
