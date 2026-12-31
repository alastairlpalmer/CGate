"""
User management views (Settings → Users & Roles).

Users with Full access on the "Users & Roles" feature create accounts,
assign roles, reset passwords, and deactivate accounts — no Django admin
or CLI needed.
"""

import logging

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404, redirect, render

from organisations.people import members
from organisations.roles import role_in_yard, with_role

from .. import audit, mfa
from ..account_security import clear_lockout, is_locked_out, sign_out_everywhere
from ..forms import AdminSetPasswordForm, UserCreateForm, UserUpdateForm
from ..models import AppleIdentity, AuditEvent, GoogleIdentity
from ..permissions import (
    LEVEL_FULL,
    LEVEL_ORDER,
    feature_required,
    has_feature_access,
)

User = get_user_model()
logger = logging.getLogger(__name__)


def _above_own_access(user, access):
    """Names of the areas where ``access`` is higher than ``user``'s own.

    A user manager who is not an Administrator may not make or change a
    role to reach more than they reach themselves. Without this, they
    could give their own role Full on every area: Administrator in all
    but name, and with no two-step sign-in (that is required only of the
    Administrator role).
    """
    from ..features import FEATURES, LEVEL_ORDER
    from ..permissions import access_map

    if mfa.is_administrator(user):
        return []
    own = access_map(user)
    return [
        feature['label'] for feature in FEATURES
        if LEVEL_ORDER.get(access.get(feature['key']), 0) > LEVEL_ORDER.get(own.get(feature['key']), 0)
    ]


def _role_above_own(request, form, role):
    """Add a form error and return True if ``role`` reaches above the user."""
    above = _above_own_access(request.user, role.resolved_access()) if role else []
    if above:
        form.add_error('role', (
            "You can only give a role with access you have yourself. Too high for you: "
            + ", ".join(above) + ". Ask an Administrator."
        ))
    return bool(above)


def _reaches_above(user, target):
    """True if ``target`` has access in this yard that ``user`` does not.

    Whoever sets a person's password or email address can sign in as them.
    So a user manager does that only for a person with no more access than
    their own; for the others it is a job for an Administrator, or for the
    person themselves (the password reset).
    """
    role = role_in_yard(target)
    return bool(role and _above_own_access(user, role.resolved_access()))


def _grants_user_management(role):
    return LEVEL_ORDER[role.resolved_access()['users']] >= LEVEL_ORDER[LEVEL_FULL]


def _managers_excluding(user_pks):
    """Active users outside ``user_pks`` who can manage users & roles.

    The single definition of "manager" behind every last-manager lockout
    guard (user demotion/deactivation here, role demotion/deletion in
    roles.py): anyone whose role in this yard resolves to Full on the
    ``users`` feature. A superuser counts only through their role. The
    roles table is tiny, so resolving each role in Python is fine.
    """
    from ..models import Role

    manager_role_ids = [r.pk for r in Role.objects.all() if _grants_user_management(r)]
    return with_role(
        members(User.objects.filter(is_active=True)).exclude(pk__in=user_pks),
        pk__in=manager_role_ids,
    )


def _other_administrators(user):
    """Active Administrators (the system role in this yard) other than ``user``."""
    return with_role(
        members(User.objects.filter(is_active=True)).exclude(pk=user.pk),
        is_system=True,
    )


def _is_last_administrator(user):
    """True when ``user`` is the only active Administrator.

    With none left, no form offers the Administrator role any more, and the
    audit log and two-step resets are closed to everyone.
    """
    from .. import mfa

    return mfa.is_administrator(user) and not _other_administrators(user).exists()


def _in_another_yard(user):
    """True if ``user`` is also a member of a yard that is not the current one.

    Their sign-in is then their own, not this yard's: this yard changes
    only their role here, or removes them from here (wave 2, step 5).
    Without this rule, yard B could set the password of yard A's
    Administrator and sign in as them.
    """
    from organisations.fields import yard_or_default_id
    from organisations.models import Membership

    return (
        Membership.objects.filter(user_id=user.pk)
        .exclude(organisation_id=yard_or_default_id())
        .exists()
    )


def _is_platform_account(user, by):
    """True if ``user`` is platform staff and ``by``, who edits them, is not.

    A superuser reaches every yard (support login, the Django admin), so
    an Administrator of one yard sets neither their password nor their
    email address, which receives the password reset, and does not excuse
    them from two-step sign-in. Their role in the yard, a lockout and a
    lost phone are still the yard's to help with.
    """
    return user.is_superuser and not by.is_superuser


def _other_role_managers(user):
    return _managers_excluding([user.pk])


def _user_history(user):
    """Account events for ``user`` plus changes to their role, that this
    yard sees (``audit.yard_events``, ``audit.tracked_history``)."""
    return audit.merge(
        audit.events_for_user(user),
        *(
            audit.history_of(audit.tracked_history(path).filter(user_id=user.pk), 'Role assignment')
            for path in ('core.UserRole', 'organisations.Membership')
        ),
    )


def _is_manager(user):
    # Same resolution the permission layer uses everywhere else.
    return has_feature_access(user, 'users', LEVEL_FULL)


def _can_be_invited(user):
    """True when an invitation is the way in for ``user``.

    That is an active account with an email address, no password, no
    Google account and no Apple ID: a new user who has not accepted yet, or
    whose link has expired, or whose Google account or Apple ID an
    Administrator disconnected. The
    password reset email is no help to them, because Django sends none to
    an account without a password.
    """
    return bool(
        user.is_active
        and user.email
        and not user.has_usable_password()
        and not GoogleIdentity.objects.filter(user=user).exists()
        and not AppleIdentity.objects.filter(user=user).exists()
    )


def _invite_added_person(request, user):
    """The invitation of a person who was added to this yard before they
    accepted the invitation of another yard."""
    from .account import send_invite

    try:
        send_invite(request, user)
    except Exception:
        logger.exception('Invitation email to user %s failed.', user.pk)
        messages.warning(
            request,
            f"{user.email} added, but the invitation email could not be sent. "
            "Check the email settings, then send the invitation again below.",
        )
        return redirect('user_update', pk=user.pk)
    messages.success(request, f"{user.email} added to this yard. An invitation is on its way.")
    return redirect('app_settings')


@feature_required('users')
def user_create(request):
    """Create a login account. The email address is the sign-in identifier."""
    if request.method == 'POST':
        form = UserCreateForm(request.POST, can_grant_admin=mfa.is_administrator(request.user))
        if form.is_valid() and _role_above_own(request, form, form.cleaned_data['role']):
            pass
        elif form.is_valid():
            user = form.save()
            if form.existing_user is not None:
                audit.record(
                    AuditEvent.Action.USER_CREATED, request=request, target=user,
                    detail=f"Already had a EquiTab sign-in: added to this yard. Role: {form.cleaned_data['role']}",
                )
                if _can_be_invited(user):
                    # Another yard invited them and they have not accepted
                    # yet, so they have no way to sign in. That invitation
                    # still works too.
                    return _invite_added_person(request, user)
                messages.success(
                    request,
                    f"{user.email} already has a EquiTab sign-in, so they use it for this yard too. "
                    "They choose this yard from their account menu.",
                )
                return redirect('app_settings')
            audit.record(
                AuditEvent.Action.USER_INVITED if form.sends_invite else AuditEvent.Action.USER_CREATED,
                request=request, target=user, detail=f"Role: {form.cleaned_data['role']}",
            )
            if form.sends_invite:
                from .account import send_invite
                try:
                    send_invite(request, user)
                except Exception:
                    logger.exception('Invitation email to new user %s failed.', user.pk)
                    messages.warning(
                        request,
                        f"User {user.email} created, but the invitation email could not be sent. "
                        "Check the email settings, then set a password for them below.",
                    )
                    return redirect('user_update', pk=user.pk)
                messages.success(request, f"User {user.email} created. An invitation is on its way.")
            else:
                messages.success(request, f"User {user.email} created.")
            return redirect('app_settings')
    else:
        form = UserCreateForm(can_grant_admin=mfa.is_administrator(request.user))
    return render(request, 'settings/user_form.html', {'form': form})


@feature_required('users')
def user_update(request, pk):
    """Edit name/email/role, reset the password, or (de)activate an account.

    The three forms on the page are distinguished by a hidden POST key,
    mirroring the business-settings pattern on the settings page.
    """
    # Only a person of this yard (organisations/people.py).
    target = get_object_or_404(members(), pk=pk)
    is_self = target.pk == request.user.pk
    current_role = role_in_yard(target)
    is_admin = mfa.is_administrator(request.user)
    if (
        request.method == 'POST'
        and not is_admin
        and (target.is_superuser or mfa.is_administrator(target))
    ):
        # Changing an Administrator's details, role or password would hand
        # their access to someone who does not have it. A superuser also
        # reaches the Django admin, with or without a role.
        messages.error(request, "Only an Administrator can change an Administrator's account.")
        return redirect('user_update', pk=target.pk)

    shared = _in_another_yard(target)
    # An invitation goes to the person's own address, and only to a person
    # with no way to sign in, so each of their yards can send it again.
    if request.method == 'POST' and shared and not (
        {'save_details', 'remove_from_yard', 'mfa_exempt', 'resend_invite'} & set(request.POST)
    ):
        messages.error(
            request,
            "This person also works at another yard, so their sign-in is their own. "
            "Here you can change their role in this yard, excuse them from two-step sign-in "
            "for this yard, or remove them from this yard.",
        )
        return redirect('user_update', pk=target.pk)

    platform_account = _is_platform_account(target, request.user)
    if request.method == 'POST' and platform_account and 'set_password' in request.POST:
        messages.error(
            request,
            "This person is EquiTab staff, so only they set their password. "
            "They can use the password reset on the sign-in page.",
        )
        return redirect('user_update', pk=target.pk)
    higher_account = _reaches_above(request.user, target)
    if request.method == 'POST' and higher_account and 'set_password' in request.POST:
        messages.error(
            request,
            "This person has access that you do not have, so you cannot set their password. "
            "They can use the password reset on the sign-in page, or ask an Administrator.",
        )
        return redirect('user_update', pk=target.pk)
    locked = shared or platform_account or higher_account

    form = UserUpdateForm(instance=target, can_grant_admin=is_admin, account_locked=locked, initial={
        'first_name': target.first_name,
        'last_name': target.last_name,
        'email': target.email,
        'role': current_role,
    })
    password_form = AdminSetPasswordForm(user=target)

    if request.method == 'POST':
        if 'remove_from_yard' in request.POST:
            if not shared:
                messages.error(request, "This person works only at this yard: deactivate their account instead.")
            elif is_self:
                messages.error(request, "You can't remove yourself from this yard.")
            elif _is_last_administrator(target):
                messages.error(request, "This is the only Administrator. Make someone else an Administrator first.")
            elif _is_manager(target) and not _other_role_managers(target).exists():
                messages.error(request, "You can't remove the only user with access to Users & Roles.")
            else:
                from organisations.roles import remove_from_yard
                remove_from_yard(target)
                audit.record(
                    AuditEvent.Action.USER_DEACTIVATED, request=request, target=target,
                    detail='Removed from this yard. Their sign-in stays, for their other yard.',
                )
                messages.success(request, f"{target.email or target.username} removed from this yard.")
                return redirect('app_settings')

        elif 'save_details' in request.POST:
            form = UserUpdateForm(request.POST, instance=target, can_grant_admin=is_admin, account_locked=locked)
            if form.is_valid():
                new_role = form.cleaned_data['role']
                demoting = (
                    _is_manager(target)
                    and not _grants_user_management(new_role)
                )
                losing_admin = (
                    not getattr(new_role, 'is_system', False)
                    and _is_last_administrator(target)
                )
                if new_role != current_role and _role_above_own(request, form, new_role):
                    pass
                elif losing_admin:
                    messages.error(request, "This is the only Administrator. Make someone else an Administrator first.")
                elif demoting and is_self:
                    messages.error(request, "You can't remove your own user-management access. Ask another administrator to change your role.")
                elif demoting and not _other_role_managers(target).exists():
                    messages.error(request, "You can't demote the only user with access to Users & Roles. Give someone else a role with that access first.")
                else:
                    before = {
                        'First name': target.first_name, 'Last name': target.last_name,
                        'Email': target.email, 'Role': str(current_role or '—'),
                    }
                    form.save()
                    old_mobile, new_mobile = form.initial.get('mobile') or '', form.cleaned_data.get('mobile') or ''
                    after = {
                        'First name': target.first_name, 'Last name': target.last_name,
                        'Email': target.email, 'Role': str(new_role),
                    }
                    changed = [f"{k}: {before[k] or '—'} → {after[k] or '—'}" for k in before if before[k] != after[k]]
                    if 'mobile' in request.POST and old_mobile != new_mobile:
                        # Not the number itself: the log outlives the account.
                        changed.append('Mobile number to sign in with: ' + (
                            'removed' if not new_mobile else 'changed' if old_mobile else 'added'))
                    if changed:
                        audit.record(
                            AuditEvent.Action.USER_UPDATED, request=request, target=target,
                            detail='; '.join(changed),
                        )
                    messages.success(request, "User details saved.")
                    return redirect('app_settings')

        elif 'set_password' in request.POST:
            password_form = AdminSetPasswordForm(request.POST, user=target)
            if password_form.is_valid():
                password_form.save()
                audit.record(AuditEvent.Action.PASSWORD_SET_BY_ADMIN, request=request, target=target)
                if is_self:
                    # Changing one's own password invalidates the session
                    # auth hash — refresh it or the redirect bounces the
                    # admin to the login screen mid-save.
                    from django.contrib.auth import update_session_auth_hash
                    update_session_auth_hash(request, target)
                messages.success(request, f"Password updated for {target.email or target.username}.")
                return redirect('app_settings')

        elif 'resend_invite' in request.POST:
            if not _can_be_invited(target):
                messages.error(request, "This user has a password already, or the account is not active. No invitation was sent.")
            else:
                from .account import send_invite

                # A new unusable password changes the hash that every
                # invitation token is made from, so links sent earlier
                # stop working. Only the newest email opens the account.
                target.set_unusable_password()
                target.save(update_fields=['password'])
                try:
                    send_invite(request, target)
                except Exception:
                    logger.exception('Invitation email to user %s failed.', target.pk)
                    messages.error(
                        request,
                        "The invitation email could not be sent. Check the email settings, then try again.",
                    )
                else:
                    audit.record(
                        AuditEvent.Action.USER_INVITED, request=request, target=target,
                        detail='Invitation sent again',
                    )
                    messages.success(
                        request,
                        f"A new invitation is on its way to {target.email}. Links sent before no longer work.",
                    )
            return redirect('user_update', pk=target.pk)

        elif 'google_disconnect' in request.POST:
            identity = GoogleIdentity.objects.filter(user=target).first()
            if is_self:
                messages.error(request, "Disconnect your own Google account on your Account Security page.")
            elif identity is None:
                messages.info(request, f"{target.email or target.username} has no Google account connected.")
            else:
                # For a lost or changed Google account. Whoever holds the
                # old one may still be signed in, so end every session.
                google_email = identity.email
                identity.delete()
                ended = sign_out_everywhere(target)
                audit.record(
                    AuditEvent.Action.GOOGLE_UNLINKED, request=request, target=target,
                    detail=f"{google_email}; disconnected by an administrator; "
                           f"{ended} session{'s' if ended != 1 else ''} ended",
                )
                who = target.email or target.username
                if target.has_usable_password() or AppleIdentity.objects.filter(user=target).exists():
                    messages.success(
                        request,
                        f"Google disconnected for {who}. They have been signed out everywhere "
                        f"and can sign in with {'their password' if target.has_usable_password() else 'Apple'}.",
                    )
                else:
                    messages.success(
                        request,
                        f"Google disconnected for {who}. They have been signed out everywhere. "
                        "They have no password, so send them a new invitation.",
                    )
            return redirect('user_update', pk=target.pk)

        elif 'apple_disconnect' in request.POST:
            from .apple import unlink

            identity = AppleIdentity.objects.filter(user=target).first()
            if is_self:
                messages.error(request, "Disconnect your own Apple ID on your Account Security page.")
            elif identity is None:
                messages.info(request, f"{target.email or target.username} has no Apple ID connected.")
            else:
                # For a lost or changed Apple ID. Whoever holds the old one
                # may still be signed in, so end every session.
                unlink(identity)
                ended = sign_out_everywhere(target)
                audit.record(
                    AuditEvent.Action.APPLE_UNLINKED, request=request, target=target,
                    detail=f"Disconnected by an administrator; "
                           f"{ended} session{'s' if ended != 1 else ''} ended",
                )
                who = target.email or target.username
                if target.has_usable_password() or GoogleIdentity.objects.filter(user=target).exists():
                    messages.success(
                        request,
                        f"Apple ID disconnected for {who}. They have been signed out everywhere "
                        "and can sign in another way.",
                    )
                else:
                    messages.success(
                        request,
                        f"Apple ID disconnected for {who}. They have been signed out everywhere. "
                        "They have no password, so send them a new invitation.",
                    )
            return redirect('user_update', pk=target.pk)

        elif 'unlock' in request.POST:
            cleared = clear_lockout(target)
            if cleared:
                audit.record(AuditEvent.Action.LOCKOUT_CLEARED, request=request, target=target)
                messages.success(request, f"{target.email or target.username} can sign in again.")
            else:
                messages.info(request, f"{target.email or target.username} was not locked out.")
            return redirect('user_update', pk=target.pk)

        elif 'sign_out_everywhere' in request.POST:
            ended = sign_out_everywhere(
                target, keep_session_key=request.session.session_key if is_self else None,
            )
            audit.record(
                AuditEvent.Action.SIGNED_OUT_EVERYWHERE, request=request, target=target,
                detail=f"{ended} session{'s' if ended != 1 else ''} ended",
            )
            messages.success(request, f"Ended {ended} session{'s' if ended != 1 else ''} for {target.email or target.username}.")
            return redirect('user_update', pk=target.pk)

        elif 'mfa_reset' in request.POST:
            if is_self:
                messages.error(request, "Change your own two-step sign-in on your Account Security page.")
            elif not mfa.is_administrator(request.user):
                # Together with "Set Password" this would hand over the
                # account completely, so it is kept to Administrators.
                messages.error(request, "Only an Administrator can turn off two-step sign-in for someone else.")
            else:
                mfa.disable(target)
                # Whoever had the lost phone may also hold a signed-in session.
                sign_out_everywhere(target)
                audit.record(AuditEvent.Action.MFA_RESET, request=request, target=target)
                messages.success(
                    request,
                    f"Two-step sign-in is off for {target.email or target.username}. "
                    "They have been signed out everywhere."
                    + (" Their role needs it, so they must set it up again when they next sign in." if mfa.mfa_required(target) else ""),
                )
            return redirect('user_update', pk=target.pk)

        elif 'mfa_exempt' in request.POST:
            exempt = request.POST.get('mfa_exempt') == '1'
            if is_self:
                messages.error(request, "You can't change your own two-step sign-in exemption. Ask another Administrator.")
            elif not mfa.is_administrator(request.user):
                messages.error(request, "Only an Administrator can change who must use two-step sign-in.")
            elif exempt and platform_account:
                messages.error(request, "This person is EquiTab staff, so only EquiTab staff can excuse them from two-step sign-in.")
            elif mfa.set_exempt(target, exempt):
                audit.record(
                    AuditEvent.Action.MFA_EXEMPTED if exempt else AuditEvent.Action.MFA_EXEMPTION_REMOVED,
                    request=request, target=target,
                )
                who = target.email or target.username
                if exempt:
                    messages.success(
                        request,
                        f"{who} no longer needs two-step sign-in for this yard."
                        + (" Their other yard decides for itself." if shared else ""),
                    )
                else:
                    messages.success(
                        request,
                        f"{who} is no longer excused from two-step sign-in."
                        + (" Their role needs it, so they must set it up when they next sign in." if mfa.mfa_required(target) else ""),
                    )
            return redirect('user_update', pk=target.pk)

        elif 'toggle_active' in request.POST:
            if is_self:
                messages.error(request, "You can't deactivate your own account.")
            elif target.is_active and _is_last_administrator(target):
                messages.error(request, "You can't deactivate the only Administrator.")
            elif target.is_active and _is_manager(target) and not _other_role_managers(target).exists():
                messages.error(request, "You can't deactivate the only user with access to Users & Roles.")
            else:
                target.is_active = not target.is_active
                target.save(update_fields=['is_active'])
                if not target.is_active:
                    # End the stored sessions too. Django refuses them while
                    # the login is off, but they came back to life if it was
                    # turned on again (pre-launch review).
                    sign_out_everywhere(target)
                audit.record(
                    AuditEvent.Action.USER_ACTIVATED if target.is_active else AuditEvent.Action.USER_DEACTIVATED,
                    request=request, target=target,
                )
                verb = "reactivated" if target.is_active else "deactivated"
                messages.success(request, f"User {target.email or target.username} {verb}.")
                return redirect('app_settings')

    return render(request, 'settings/user_form.html', {
        'form': form,
        'password_form': password_form,
        'object': target,
        'is_self': is_self,
        'locked_out': is_locked_out(target),
        'can_be_invited': _can_be_invited(target),
        'google_identity': GoogleIdentity.objects.filter(user=target).first(),
        'apple_identity': AppleIdentity.objects.filter(user=target).first(),
        'has_password': target.has_usable_password(),
        'mfa': mfa.mfa_status(target),
        'can_reset_mfa': mfa.is_administrator(request.user) and not is_self,
        'history_entries': _user_history(target),
        'shared_account': shared,
        'platform_account': platform_account,
        'higher_account': higher_account,
    })
