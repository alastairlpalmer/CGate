"""A person deletes their own account (Account Security, "Delete Your Account").

Apple asks for this in each app with accounts (App Review Guideline
5.1.1(v)): the person can start the deletion in the app, and the account
and its personal data go. To make an account unusable is not enough.

What goes (``delete_account``):

- the sign-in: the username and the email address become
  "deleted-person-<id>" and empty, the name "Deleted person #<id>", the
  password cannot be used, and the account is off;
- every membership of a yard, and the role in it;
- two-step sign-in (the authenticator and the recovery codes), the Google
  account link, the Apple ID link (and Apple is told to end it, as Apple
  asks), the profile (phone, photo, sizes), the excusal from two-step
  sign-in, the dashboard layout;
- the notifications to the person, their choices, the phones and browsers
  that get their push notifications, the links to Telegram (photos and
  notes that are saved stay);
- every session, and the record of failed sign-ins;
- the person's email address in the yards' account events: the events
  name "Deleted person #<id>".

What stays: each yard's own records. An owner, a staff member, a rider or
a farrier that the yard has on file keeps the yard's details (an invoice
must be kept for 6 years), without the link to the sign-in. A record that
the person made or changed says "Deleted person #<id>". The row of the
account stays with no personal data, so that the history of each record
still has one "who". The text on the page says this, and tells the person
to ask the yard about the yard's own records.

The deletion reads and changes the rows of every yard of the person
(``all_organisations``): a person can be in more than one yard, and
row-level security must not leave a link in a yard that is not the
current one.
"""

from __future__ import annotations

import logging

from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


def deleted_name(user) -> str:
    return f'Deleted person #{user.pk}'


def deleted_username(user) -> str:
    return f'deleted-person-{user.pk}'


def blockers(user) -> list[str]:
    """Why ``user`` cannot delete their account now, or [] when they can.

    - Platform staff (a superuser): another person of the platform removes
      the account, so that the platform always has one.
    - The only Administrator of an open yard: the yard then has nobody who
      can add people or give roles. They give the role to another person
      first.
    - A member of a vet practice (C-vet): the practice removes them first.
    """
    from organisations.context import organisation_context
    from organisations.models import Membership, Organisation

    found = []
    if user.is_superuser:
        found.append(
            'You are platform staff (superuser). Ask another platform administrator to remove your account.'
        )
    yards = (
        Organisation.objects.filter(memberships__user=user, status__in=Organisation.OPEN_STATUSES)
        .order_by('name').distinct()
    )
    for yard in yards:
        # In the yard's own context: with row-level security, the roles of
        # a yard are found only there.
        with organisation_context(yard):
            mine = Membership.objects.filter(user=user, organisation=yard, role__is_system=True).exists()
            others = (
                Membership.objects.filter(organisation=yard, role__is_system=True, user__is_active=True)
                .exclude(user=user).exists()
            )
        if mine and not others:
            found.append(
                f'You are the only Administrator of {yard.name}. Give the Administrator role to another '
                'person first (Settings, Users), so that the yard can still add people.'
            )
    if _in_a_vet_practice(user):
        found.append('You are a member of a vet practice on C-vet. Ask the practice to remove you first.')
    return found


def _in_a_vet_practice(user):
    """Through the link on the person: code outside the cvet app does not
    import it (cvet/tests_ownership.py)."""
    from django.core.exceptions import ObjectDoesNotExist

    try:
        return user.practice_membership is not None
    except ObjectDoesNotExist:
        return False


class DeletionRefused(Exception):
    pass


def delete_account(user, *, request=None) -> None:
    """Delete the account of ``user`` (see the module docstring).

    Refused with ``DeletionRefused`` when ``blockers`` finds a reason. The
    caller signs the request out after this.
    """
    from organisations.context import all_organisations
    from organisations.models import Membership, Organisation

    with transaction.atomic(), all_organisations():
        # The person's yards are locked first: two Administrators of one
        # yard who delete at the same time do not both pass the check.
        yard_ids = list(Membership.objects.filter(user=user).values_list('organisation_id', flat=True))
        list(Organisation.objects.select_for_update().filter(pk__in=yard_ids).order_by('pk'))
        found = blockers(user)
        if found:
            raise DeletionRefused(' '.join(found))
        old_email = (user.email or '').strip()
        identities = _sign_in_names(user)
        _record(user, request)
        _keep_the_yards_records(user)
        _delete_personal_rows(user)
        _anonymise(user)
        _rename_in_account_events(user, old_email)
        _end_sessions(user)
        _forget_failed_sign_ins(identities)
    logger.info('Account %s deleted by its owner.', user.pk)


def _sign_in_names(user):
    from .account_security import lockout_identities

    return lockout_identities(user)


def _record(user, request):
    """One "Account deleted" event in each yard of the person, before the
    memberships go."""
    from organisations.context import organisation_context
    from organisations.models import Membership

    from . import audit
    from .models import AuditEvent

    for yard_id in Membership.objects.filter(user=user).values_list('organisation_id', flat=True):
        with organisation_context(yard_id):
            audit.record(
                AuditEvent.Action.ACCOUNT_DELETED, request=request, actor=user, target=user,
                detail='The person deleted their own account',
            )


def _keep_the_yards_records(user):
    """The yard's records of the person stay, without the sign-in."""
    from billing.models import ServiceProvider
    from staff.models import StaffMember
    from training.models import Rider

    from .models import Owner

    for model in (Owner, StaffMember, Rider, ServiceProvider):
        # .update: no history row that copies the record again.
        model._base_manager.filter(user=user).update(user=None)


def _delete_personal_rows(user):
    from django_otp.plugins.otp_static.models import StaticDevice
    from django_otp.plugins.otp_totp.models import TOTPDevice

    from messaging.capture import unlink
    from messaging.models import ChatLink
    from notifications.models import (
        AppPushDevice,
        Notification,
        NotificationPreference,
        NotificationTopicPreference,
        PushSettings,
        PushSubscription,
    )
    from organisations.models import Membership

    from . import apple_sign_in
    from .models import (
        AppleIdentity,
        DashboardPreference,
        GoogleIdentity,
        MFAExemption,
        UserProfile,
        UserRole,
    )

    for identity in AppleIdentity._base_manager.filter(user=user):
        # Apple is told once the deletion is saved, not before: a rollback
        # keeps the link, and Apple must then keep it too.
        apple_sign_in.revoke_after_commit(identity.client_id, identity.refresh_token)
    for link in ChatLink._base_manager.filter(user=user):
        unlink(link, by_user=user)
    for profile in UserProfile.objects.filter(user=user):
        if profile.photo:
            try:
                profile.photo.delete(save=False)
            except Exception:  # a file that is already gone: the row goes all the same
                logger.warning('Could not delete the profile photo of account %s.', user.pk, exc_info=True)
    # The memberships first, one at a time: each leaves a history row (the
    # person left the yard). Then the old copy of the role (core.UserRole),
    # whose delete signal finds no membership to change.
    for membership in Membership.objects.filter(user=user):
        membership.delete()
    for model in (
        UserRole, UserProfile, GoogleIdentity, AppleIdentity, MFAExemption, TOTPDevice, StaticDevice,
        Notification, NotificationPreference, NotificationTopicPreference, PushSettings,
        PushSubscription, AppPushDevice, DashboardPreference,
    ):
        field = 'recipient' if model is Notification else 'user'
        model._base_manager.filter(**{field: user}).delete()

    from core.permissions import forget_access

    forget_access(user)


def _anonymise(user):
    User = get_user_model()
    user.username = deleted_username(user)
    user.email = ''
    user.first_name = 'Deleted person'
    user.last_name = f'#{user.pk}'
    user.set_unusable_password()
    user.is_active = False
    user.is_staff = False
    user.last_login = None
    # Every field of the row: no old value stays in this instance.
    User._base_manager.filter(pk=user.pk).update(
        username=user.username, email='', first_name=user.first_name, last_name=user.last_name,
        password=user.password, is_active=False, is_staff=False, last_login=None,
    )


def _rename_in_account_events(user, old_email):
    """The yards' account events name the account, not the email address."""
    from django.contrib.admin.models import LogEntry
    from django.contrib.contenttypes.models import ContentType

    from .models import AuditEvent

    name = deleted_name(user)
    AuditEvent._base_manager.filter(actor=user).update(actor_label=name)
    AuditEvent._base_manager.filter(target_user=user).update(target_label=name)
    if old_email:
        for event in AuditEvent._base_manager.filter(detail__icontains=old_email):
            AuditEvent._base_manager.filter(pk=event.pk).update(
                detail=_replace_ignoring_case(event.detail, old_email, name),
            )
        # An event with no link to the account can name the address too.
        for field in ('actor_label', 'target_label'):
            AuditEvent._base_manager.filter(**{f'{field}__iexact': old_email}).update(**{field: name})
    # The Django admin's own log names the account by its old username.
    LogEntry.objects.filter(
        content_type=ContentType.objects.get_for_model(get_user_model()), object_id=str(user.pk),
    ).update(object_repr=name)


def _replace_ignoring_case(text, old, new):
    import re

    return re.sub(re.escape(old), new, text, flags=re.IGNORECASE)


def _end_sessions(user):
    """Every session of the account ends (this one too: the caller signs
    it out)."""
    for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator():
        try:
            data = session.get_decoded()
        except Exception:  # a session that cannot be read is no session of the account
            continue
        if data.get('_auth_user_id') == str(user.pk):
            session.delete()


def _forget_failed_sign_ins(identities):
    """django-axes keeps failed and good sign-ins by the name typed (the
    email address)."""
    from axes.models import AccessAttempt, AccessFailureLog, AccessLog

    if not identities:
        return
    for model in (AccessAttempt, AccessLog, AccessFailureLog):
        model.objects.filter(username__in=identities).delete()
