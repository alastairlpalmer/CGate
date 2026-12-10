from django.apps import AppConfig


class OrganisationsConfig(AppConfig):
    """The yards (organisations) that one platform serves.

    Multi-tenancy, wave 0 (docs/MULTI_TENANCY_PLAN.md, section 7.6). Today
    the install serves one yard: organisation 1. Nothing reads the current
    organisation yet; wave 1 makes the queries use it.
    """

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'organisations'
    verbose_name = 'Organisations'

    def ready(self):
        # Keeps Membership in step with core.UserRole until wave 2 moves
        # the role onto Membership.
        from organisations import signals  # noqa: F401
