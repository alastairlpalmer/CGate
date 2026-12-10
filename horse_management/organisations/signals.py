"""Keeps Membership in step with core.UserRole until wave 2.

Each person with a role belongs to organisation 1, and only they do. Then
when wave 2 moves the role onto Membership, no one loses access and no one
gains it.
"""

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import DEFAULT_ORGANISATION_ID, Membership, Organisation


@receiver(post_save, sender='core.UserRole', dispatch_uid='organisations_membership_for_role')
def add_membership_for_role(sender, instance, created, raw=False, **kwargs):
    # raw: a fixture is being loaded; it carries its own rows.
    if raw or not created:
        return
    Membership.objects.get_or_create(
        user_id=instance.user_id,
        organisation=Organisation.objects.default(),
    )


@receiver(post_delete, sender='core.UserRole', dispatch_uid='organisations_membership_end_with_role')
def remove_membership_with_role(sender, instance, **kwargs):
    Membership.objects.filter(
        user_id=instance.user_id,
        organisation_id=DEFAULT_ORGANISATION_ID,
    ).delete()
