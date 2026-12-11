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
        from django.db.models.signals import post_migrate

        # Keeps Membership in step with core.UserRole until wave 2 moves
        # the role onto Membership.
        from organisations import signals

        # Organisation 1 exists after migrate and flush (each test needs it).
        post_migrate.connect(
            signals.ensure_default_organisation,
            sender=self,
            dispatch_uid='organisations_ensure_default_organisation',
        )
