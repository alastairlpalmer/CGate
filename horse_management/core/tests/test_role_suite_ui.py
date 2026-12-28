"""The Role Suite admin pane: role CRUD, matrix editing, lockout guards."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.features import FEATURES
from core.models import Role, UserRole
from core.roles_testutils import (
    administrator_role,
    assign_role,
    make_admin,
    make_user_with_access,
    make_viewer,
)

User = get_user_model()


def matrix_post(name, description="", **levels):
    """A full valid POST body for RoleForm (everything hidden by default)."""
    data = {"name": name, "description": description}
    for f in FEATURES:
        data[f"access_{f['key']}"] = levels.get(f["key"], "hidden")
    return data


class RoleCrudTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)

    def test_settings_page_lists_roles_with_member_counts(self):
        make_viewer()
        html = self.client.get(reverse("app_settings")).content.decode()
        self.assertIn("Users &amp; Roles", html)
        self.assertIn("Administrator", html)
        self.assertIn("Viewer", html)
        self.assertIn("1 member", html)  # one Administrator member (self)

    def test_create_role_via_matrix(self):
        resp = self.client.post(reverse("role_create"), matrix_post(
            "Bookkeeper", "Finance only",
            dashboard="full", invoices="full", charges="view",
        ))
        self.assertRedirects(resp, reverse("app_settings"))
        role = Role.objects.get(name="Bookkeeper")
        resolved = role.resolved_access()
        self.assertEqual(resolved["invoices"], "full")
        self.assertEqual(resolved["charges"], "view")
        self.assertEqual(resolved["horses"], "hidden")

    def test_duplicate_name_rejected_case_insensitively(self):
        Role.objects.create(name="Groom")
        resp = self.client.post(reverse("role_create"), matrix_post("groom"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "already exists")

    def test_edit_role_updates_matrix(self):
        role = Role.objects.create(name="Groom", access={"health": "full"})
        resp = self.client.post(
            reverse("role_update", args=[role.pk]),
            matrix_post("Groom", health="full", horses="view"),
        )
        self.assertRedirects(resp, reverse("app_settings"))
        role.refresh_from_db()
        self.assertEqual(role.resolved_access()["horses"], "view")

    def test_role_form_page_renders_all_features(self):
        html = self.client.get(reverse("role_create")).content.decode()
        for f in FEATURES:
            self.assertIn(f"access_{f['key']}", html)

    def test_binary_features_offer_no_view_option(self):
        html = self.client.get(reverse("role_create")).content.decode()
        # the settings radio group must not contain a 'view' value
        import re
        settings_radios = re.findall(r'name="access_settings"\s+value="(\w+)"', html)
        self.assertEqual(sorted(set(settings_radios)), ["full", "hidden"])
        horses_radios = re.findall(r'name="access_horses"\s+value="(\w+)"', html)
        self.assertEqual(sorted(set(horses_radios)), ["full", "hidden", "view"])

    def test_pane_requires_users_feature(self):
        outsider = make_user_with_access(username="outsider", dashboard="full")
        self.client.force_login(outsider)
        self.assertEqual(self.client.get(reverse("role_create")).status_code, 302)
        self.assertEqual(self.client.post(reverse("role_create"), matrix_post("X")).status_code, 403)


class SystemRoleProtectionTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.system = administrator_role()

    def test_system_role_matrix_is_locked_on_save(self):
        resp = self.client.post(
            reverse("role_update", args=[self.system.pk]),
            matrix_post("Administrator", "The boss role"),  # everything hidden in POST
        )
        self.assertRedirects(resp, reverse("app_settings"))
        self.system.refresh_from_db()
        self.assertEqual(self.system.resolved_access()["users"], "full")
        self.assertEqual(self.system.description, "The boss role")  # name/desc editable

    def test_system_role_cannot_be_deleted(self):
        resp = self.client.post(reverse("role_delete", args=[self.system.pk]))
        self.assertRedirects(resp, reverse("role_update", args=[self.system.pk]))
        self.assertTrue(Role.objects.filter(pk=self.system.pk).exists())


class RoleDeleteTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)

    def test_delete_empty_role_needs_no_reassignment(self):
        role = Role.objects.create(name="Unused")
        resp = self.client.post(reverse("role_delete", args=[role.pk]))
        self.assertRedirects(resp, reverse("app_settings"))
        self.assertFalse(Role.objects.filter(name="Unused").exists())

    def test_delete_with_members_requires_and_applies_reassignment(self):
        role = Role.objects.create(name="Old", access={"horses": "view"})
        target = Role.objects.create(name="New", access={"horses": "view"})
        member = User.objects.create_user("member", password="pw")
        assign_role(member, role)

        # without reassign_to → bounced back
        resp = self.client.post(reverse("role_delete", args=[role.pk]))
        self.assertRedirects(resp, reverse("role_update", args=[role.pk]))
        self.assertTrue(Role.objects.filter(pk=role.pk).exists())

        # with reassign_to → members moved, role gone
        resp = self.client.post(reverse("role_delete", args=[role.pk]), {"reassign_to": target.pk})
        self.assertRedirects(resp, reverse("app_settings"))
        self.assertEqual(UserRole.objects.get(user=member).role, target)
        self.assertFalse(Role.objects.filter(pk=role.pk).exists())


class LockoutGuardTests(TestCase):
    """Nobody can saw off the branch everyone is sitting on."""

    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)

    def _manager_role(self, name="Manager"):
        return Role.objects.create(name=name, access={"users": "full", "dashboard": "full"})

    def test_cannot_change_own_role_away_from_user_management(self):
        viewer_target = Role.objects.create(name="Plain")
        resp = self.client.post(reverse("user_update", args=[self.admin.pk]), {
            "save_details": "1",
            "first_name": "Ada", "last_name": "", "email": "ada@example.com",
            "role": viewer_target.pk,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(UserRole.objects.get(user=self.admin).role.name, "Administrator")

    def test_cannot_demote_last_manager_via_user_form(self):
        mgr_role = self._manager_role()
        other = User.objects.create_user("other", password="pw", email="other@example.com")
        assign_role(other, mgr_role)
        # admin (Administrator) exists, so demoting other IS allowed
        plain = Role.objects.create(name="Plain")
        resp = self.client.post(reverse("user_update", args=[other.pk]), {
            "save_details": "1",
            "first_name": "O", "last_name": "", "email": "other@example.com",
            "role": plain.pk,
        })
        self.assertRedirects(resp, reverse("app_settings"))
        self.assertEqual(UserRole.objects.get(user=other).role, plain)

    def test_cannot_deactivate_last_manager(self):
        # a second manager can be deactivated while admin remains
        mgr = User.objects.create_user("mgr", password="pw")
        assign_role(mgr, self._manager_role())
        resp = self.client.post(reverse("user_update", args=[mgr.pk]), {"toggle_active": "1"})
        self.assertRedirects(resp, reverse("app_settings"))
        mgr.refresh_from_db()
        self.assertFalse(mgr.is_active)

        # but the last one (self) can't deactivate themselves
        resp = self.client.post(reverse("user_update", args=[self.admin.pk]), {"toggle_active": "1"})
        self.assertEqual(resp.status_code, 200)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_matrix_demotion_blocked_when_it_strands_user_management(self):
        # Move the only admin onto a custom manager role, then try to remove
        # its users access — must be blocked.
        mgr_role = self._manager_role()
        assign_role(self.admin, mgr_role)
        administrator_role().assignments.all().delete()
        resp = self.client.post(
            reverse("role_update", args=[mgr_role.pk]),
            matrix_post("Manager", dashboard="full"),  # users → hidden
        )
        self.assertEqual(resp.status_code, 200)  # re-rendered with error message
        mgr_role.refresh_from_db()
        self.assertEqual(mgr_role.resolved_access()["users"], "full")

    def test_matrix_demotion_allowed_when_other_managers_exist(self):
        mgr_role = self._manager_role()
        other = User.objects.create_user("other2", password="pw")
        assign_role(other, mgr_role)
        # self.admin still holds Administrator, so demoting Manager is fine
        resp = self.client.post(
            reverse("role_update", args=[mgr_role.pk]),
            matrix_post("Manager", dashboard="full"),
        )
        self.assertRedirects(resp, reverse("app_settings"))
        mgr_role.refresh_from_db()
        self.assertEqual(mgr_role.resolved_access()["users"], "hidden")

    def test_delete_reassignment_cannot_strand_user_management(self):
        mgr_role = self._manager_role()
        assign_role(self.admin, mgr_role)
        administrator_role().assignments.all().delete()
        plain = Role.objects.create(name="Plain")
        resp = self.client.post(reverse("role_delete", args=[mgr_role.pk]), {"reassign_to": plain.pk})
        self.assertRedirects(resp, reverse("role_update", args=[mgr_role.pk]))
        self.assertTrue(Role.objects.filter(pk=mgr_role.pk).exists())


class UserFormRoleAssignmentTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)

    def test_create_user_assigns_selected_role(self):
        role = Role.objects.create(name="Groom", access={"health": "full", "dashboard": "full"})
        resp = self.client.post(reverse("user_create"), {
            "first_name": "Gail", "last_name": "Groom",
            "email": "gail@example.com",
            "role": role.pk,
            "password1": "horses-are-great-1", "password2": "horses-are-great-1",
        })
        self.assertRedirects(resp, reverse("app_settings"))
        user = User.objects.get(email="gail@example.com")
        self.assertEqual(UserRole.objects.get(user=user).role, role)
        self.assertFalse(user.is_staff)  # roles no longer touch is_staff


class UserManagerCannotRaiseRolesTests(TestCase):
    """Pre-launch review: a user manager could give their own role Full
    on every area, with no two-step sign-in."""

    def setUp(self):
        self.manager = make_user_with_access(username="manager", dashboard="full", users="full", horses="view")
        self.client.force_login(self.manager)
        self.own_role = self.manager.role_assignment.role

    def test_cannot_raise_their_own_role(self):
        resp = self.client.post(reverse("role_update", args=[self.own_role.pk]), matrix_post(
            self.own_role.name, dashboard="full", users="full", horses="full", invoices="full",
        ))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "You can only give a role access you have yourself")
        self.own_role.refresh_from_db()
        self.assertEqual(self.own_role.resolved_access()["invoices"], "hidden")
        self.assertEqual(self.own_role.resolved_access()["horses"], "view")

    def test_cannot_create_a_role_above_their_own(self):
        resp = self.client.post(reverse("role_create"), matrix_post("Boss", invoices="full"))
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Role.objects.filter(name="Boss").exists())

    def test_can_create_a_role_within_their_own(self):
        resp = self.client.post(reverse("role_create"), matrix_post("Looker", horses="view"))
        self.assertRedirects(resp, reverse("app_settings"))

    def test_an_administrator_can_give_any_access(self):
        self.client.force_login(make_admin("boss"))
        resp = self.client.post(reverse("role_create"), matrix_post("Bookkeeper", invoices="full"))
        self.assertRedirects(resp, reverse("app_settings"))


class UserManagerCannotGiveHigherRolesTests(TestCase):
    """The user form: a user manager could give themselves an existing
    role that reaches further than their own."""

    def setUp(self):
        self.manager = make_user_with_access(username="manager@example.com", dashboard="full", users="full")
        self.client.force_login(self.manager)
        self.boss = Role.objects.create(name="Boss", access={"dashboard": "full", "users": "full", "invoices": "full"})

    def test_cannot_give_themselves_a_higher_role(self):
        own = self.manager.role_assignment.role
        resp = self.client.post(reverse("user_update", args=[self.manager.pk]), {
            "save_details": "1", "first_name": "Man", "last_name": "Ager",
            "email": "manager@example.com", "role": self.boss.pk,
        })
        self.assertContains(resp, "You can only give a role with access you have yourself")
        self.manager.refresh_from_db()
        self.assertEqual(UserRole.objects.get(user=self.manager).role, own)

    def test_cannot_create_a_user_with_a_higher_role(self):
        resp = self.client.post(reverse("user_create"), {
            "email": "new@example.com", "first_name": "N", "last_name": "U",
            "role": self.boss.pk, "password_choice": "invite",
        })
        self.assertContains(resp, "You can only give a role with access you have yourself")
        self.assertFalse(User.objects.filter(email="new@example.com").exists())


class UserManagerAndHigherAccountsTests(TestCase):
    """A user manager who is not an Administrator, and the people and the
    roles that have more access than they have."""

    def setUp(self):
        self.manager = make_user_with_access(username="manager", dashboard="full", users="full", horses="view")
        self.office = make_user_with_access(username="office", dashboard="full", invoices="full")
        self.groom = make_user_with_access(username="groom", dashboard="full", horses="view")
        for user in (self.office, self.groom):
            user.email = f"{user.username}@example.com"
            user.save()
        self.client.force_login(self.manager)

    def _set_password(self, user):
        self.client.post(reverse("user_update", args=[user.pk]), {
            "set_password": "1", "password1": "a-new-secret-77", "password2": "a-new-secret-77",
        })
        user.refresh_from_db()
        return user.check_password("a-new-secret-77")

    def _save(self, user, role, email):
        self.client.post(reverse("user_update", args=[user.pk]), {
            "save_details": "1", "first_name": "New", "last_name": "Name", "email": email, "role": role.pk,
        })
        user.refresh_from_db()

    def test_password_of_a_person_with_more_access(self):
        self.assertFalse(self._set_password(self.office))
        self.assertTrue(self.office.check_password("pw"))

    def test_email_of_a_person_with_more_access(self):
        role = self.office.role_assignment.role
        self._save(self.office, role, "other@example.com")
        self.assertEqual(self.office.email, "office@example.com")
        self.assertEqual(UserRole.objects.get(user=self.office).role, role)

    def test_the_page_says_so_and_has_no_password_form(self):
        page = self.client.get(reverse("user_update", args=[self.office.pk]))
        self.assertContains(page, 'data-testid="higher-account"')
        self.assertNotContains(page, 'name="set_password"')

    def test_a_person_with_the_same_or_less_access_is_still_theirs_to_help(self):
        self._save(self.groom, self.groom.role_assignment.role, "new@example.com")
        self.assertEqual(self.groom.email, "new@example.com")
        self.assertTrue(self._set_password(self.groom))
        page = self.client.get(reverse("user_update", args=[self.groom.pk]))
        self.assertNotContains(page, 'data-testid="higher-account"')
        self.assertContains(page, 'name="set_password"')

    def test_their_own_password(self):
        self.assertTrue(self._set_password(self.manager))

    def test_an_administrator_helps_everyone(self):
        self.client.force_login(make_admin("boss"))
        self._save(self.office, self.office.role_assignment.role, "other@example.com")
        self.assertEqual(self.office.email, "other@example.com")
        self.assertTrue(self._set_password(self.office))

    def test_delete_does_not_move_members_to_a_higher_role(self):
        role, office = self.groom.role_assignment.role, self.office.role_assignment.role
        page = self.client.get(reverse("role_update", args=[role.pk]))
        self.assertNotIn(office, page.context["reassign_targets"])
        self.client.post(reverse("role_delete", args=[role.pk]), {"reassign_to": office.pk})
        self.assertTrue(Role.objects.filter(pk=role.pk).exists())
        self.assertEqual(UserRole.objects.get(user=self.groom).role, role)

    def test_delete_moves_members_to_a_role_within_their_own(self):
        role = self.groom.role_assignment.role
        looker = Role.objects.create(name="Looker", access={"horses": "view"})
        page = self.client.get(reverse("role_update", args=[role.pk]))
        self.assertIn(looker, page.context["reassign_targets"])
        self.client.post(reverse("role_delete", args=[role.pk]), {"reassign_to": looker.pk})
        self.assertFalse(Role.objects.filter(pk=role.pk).exists())
        self.assertEqual(UserRole.objects.get(user=self.groom).role, looker)


class DeactivateEndsSessionsTests(TestCase):
    """Pre-launch review: a deactivated user kept their stored sessions,
    which worked again if the account was turned back on."""

    def test_deactivating_deletes_the_users_sessions(self):
        from django.contrib.sessions.models import Session
        from django.test import Client

        user = make_viewer()
        theirs = Client()
        theirs.force_login(user)
        key = theirs.session.session_key
        self.client.force_login(make_admin())
        self.client.post(reverse("user_update", args=[user.pk]), {"toggle_active": "1"})
        user.refresh_from_db()
        self.assertFalse(user.is_active)
        self.assertFalse(Session.objects.filter(session_key=key).exists())
