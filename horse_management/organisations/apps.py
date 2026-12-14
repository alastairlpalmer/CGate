from django.apps import AppConfig


class OrganisationsConfig(AppConfig):
    """The yards (organisations) that one platform serves.

    Multi-tenancy (docs/MULTI_TENANCY_PLAN.md, section 7.6). Today the
    install serves one yard: organisation 1. The yard manager
    (organisations/managers.py) and the save guard (organisations/guards.py)
    keep each query and each save inside the current yard; Postgres
    row-level security (organisations/rls.py) is the guard under them.
    """

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'organisations'
    verbose_name = 'Organisations'

    def ready(self):
        from django.db.models.signals import post_migrate

        # Makes a membership for each new person, and copies a UserRole
        # row written directly onto the membership (organisations/roles.py).
        from organisations import signals

        # Organisation 1 exists after migrate and flush (each test needs it).
        post_migrate.connect(
            signals.ensure_default_organisation,
            sender=self,
            dispatch_uid='organisations_ensure_default_organisation',
        )

        # A yard's row is saved only in its own yard.
        from organisations import guards, registry

        guards.connect(registry.project_models())

        # Postgres row-level security, when ORGANISATION_RLS is on: the
        # policies after migrate and flush, and the yard set in front of
        # each statement (organisations/rls.py).
        from django.db.backends.signals import connection_created

        from organisations import rls

        connection_created.connect(rls.install, dispatch_uid='organisations_rls_install')
        post_migrate.connect(
            rls.ensure_policies_after_migrate,
            sender=self,
            dispatch_uid='organisations_rls_policies',
        )

        # A queued task carries the current yard (organisations/background.py).
        from celery.signals import before_task_publish

        from organisations import background

        before_task_publish.connect(
            background.add_yard_header, weak=False, dispatch_uid='organisations_yard_header',
        )
