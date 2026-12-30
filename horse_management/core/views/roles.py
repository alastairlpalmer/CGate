"""
Role Suite views (Settings → Users & Roles): create, edit and delete roles.
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from organisations.roles import set_role

from ..forms import RoleForm
from ..models import Role, UserRole
from .. import mfa
from ..permissions import feature_required
from .users import _above_own_access, _grants_user_management, _managers_excluding


def _demotion_locks_out(role, new_access_grants_users):
    """True if taking users-access away from ``role`` leaves nobody in charge.

    Only bites when the role currently grants Users & Roles access, the new
    matrix doesn't, the role has active members, and no active manager
    exists outside those members.
    """
    if not _grants_user_management(role) or new_access_grants_users:
        return False
    members = list(role.memberships.filter(user__is_active=True).values_list('user_id', flat=True))
    if not members:
        return False
    return not _managers_excluding(members).exists()


def _refuse_above_own(request, form):
    """Add a form error and return True if the role reaches above the user."""
    above = _above_own_access(request.user, form.access_value())
    if above:
        form.add_error(None, (
            "You can only give a role access you have yourself. Too high for you: "
            + ", ".join(above) + ". Ask an Administrator to make this change."
        ))
    return bool(above)


@feature_required('users')
def role_create(request):
    if request.method == 'POST':
        form = RoleForm(request.POST)
        if form.is_valid() and not _refuse_above_own(request, form):
            role = form.save()
            messages.success(request, f"Role “{role.name}” created. Assign it to users from their edit page.")
            return redirect('app_settings')
    else:
        form = RoleForm()
    return render(request, 'settings/role_form.html', {'form': form})


@feature_required('users')
def role_update(request, pk):
    role = get_object_or_404(Role, pk=pk)
    if request.method == 'POST':
        form = RoleForm(request.POST, instance=role)
        if form.is_valid() and not _refuse_above_own(request, form):
            from ..features import LEVEL_FULL
            new_grants_users = (
                role.is_system
                or form.access_value().get('users') == LEVEL_FULL
            )
            if _demotion_locks_out(role, new_grants_users):
                messages.error(
                    request,
                    "This change would leave nobody able to manage users and roles. "
                    "Give another user a role with Users & Roles access first.",
                )
            else:
                form.save()
                messages.success(request, "Role saved.")
                return redirect('app_settings')
    else:
        form = RoleForm(instance=role)

    member_count = role.memberships.count()
    # Only the roles that role_delete accepts from this user.
    reassign_targets = [
        other for other in Role.objects.exclude(pk=role.pk).order_by('-is_system', 'name')
        if not _above_own_access(request.user, other.resolved_access())
        and (not other.is_system or mfa.is_administrator(request.user))
    ]
    return render(request, 'settings/role_form.html', {
        'form': form,
        'object': role,
        'member_count': member_count,
        'reassign_targets': reassign_targets,
    })


@feature_required('users')
@require_POST
def role_delete(request, pk):
    role = get_object_or_404(Role, pk=pk)
    if role.is_system:
        messages.error(request, "The Administrator role can't be deleted.")
        return redirect('role_update', pk=pk)

    members = role.memberships.count()
    target = None
    if members:
        try:
            reassign_pk = int(request.POST.get('reassign_to') or 0)
        except (TypeError, ValueError):
            reassign_pk = 0
        target = Role.objects.exclude(pk=role.pk).filter(pk=reassign_pk).first()
        if target is None:
            messages.error(request, "Choose a role to move this role's members to.")
            return redirect('role_update', pk=pk)
        # Moving members into the Administrator role grants it: only an
        # Administrator may do that (the same rule as the user form).
        # Without it, a user manager could put themselves in a throwaway
        # role, delete it, and land in Administrator.
        if target.is_system and not mfa.is_administrator(request.user):
            messages.error(request, "Only an Administrator can move members into the Administrator role.")
            return redirect('role_update', pk=pk)
        # The same rule for each other role: only access they have themselves.
        above = _above_own_access(request.user, target.resolved_access())
        if above:
            messages.error(request, (
                "You can only move members to a role with access you have yourself. Too high for you: "
                + ", ".join(above) + ". Ask an Administrator."
            ))
            return redirect('role_update', pk=pk)
        # Reassignment must not strand user management with nobody.
        if _demotion_locks_out(role, _grants_user_management(target)):
            messages.error(
                request,
                "Moving these members to that role would leave nobody able to "
                "manage users and roles. Pick a role with Users & Roles access.",
            )
            return redirect('role_update', pk=pk)
        # One save per member, so each move is in the membership history
        # (a bulk update() writes nothing there).
        for membership in role.memberships.select_related('user'):
            set_role(membership.user, target)
        # The copy of before step 4 (organisations/roles.py) must not keep
        # the role from being deleted.
        UserRole.objects.filter(role=role).update(role=target)

    name = role.name
    role.delete()
    if members and target is not None:
        messages.success(request, f"Role “{name}” deleted; {members} member{'s' if members != 1 else ''} moved to {target.name}.")
    else:
        messages.success(request, f"Role “{name}” deleted.")
    return redirect('app_settings')
