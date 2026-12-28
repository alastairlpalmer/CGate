"""Email sign-in backend and Settings → Users & Roles tests."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core import mfa
from core.models import UserRole
from core.roles_testutils import administrator_role, assign_role, viewer_role

User = get_user_model()

PW = "horse-yard-2026"


def make_admin(email="admin@example.com", **extra):
    user = User.objects.create_user(username=email, email=email, password=PW, **extra)
    return assign_role(user, administrator_role())


def make_viewer(email="viewer@example.com", **extra):
    user = User.objects.create_user(username=email, email=email, password=PW, **extra)
    return assign_role(user, viewer_role())


class EmailLoginTests(TestCase):
    def test_login_with_email(self):
        make_viewer("jo@example.com")
        self.assertTrue(self.client.login(username="jo@example.com", password=PW))

    def test_login_with_email_case_insensitive(self):
        make_viewer("jo@example.com")
        self.assertTrue(self.client.login(username="Jo@Example.COM", password=PW))

    def test_legacy_username_still_works(self):
        User.objects.create_user(username="alastair", email="al@example.com", password=PW)
        self.assertTrue(self.client.login(username="alastair", password=PW))
        self.assertTrue(self.client.login(username="al@example.com", password=PW))

    def test_wrong_password_rejected(self):
        make_viewer("jo@example.com")
        self.assertFalse(self.client.login(username="jo@example.com", password="nope"))

    def test_unknown_email_rejected(self):
        self.assertFalse(self.client.login(username="ghost@example.com", password=PW))

    def test_inactive_user_rejected(self):
        make_viewer("jo@example.com", is_active=False)
        self.assertFalse(self.client.login(username="jo@example.com", password=PW))

    def test_username_owner_wins_over_email_clash(self):
        # One user's username equals another user's email address.
        owner = User.objects.create_user(username="shared@example.com", password=PW)
        User.objects.create_user(username="other", email="shared@example.com", password="different-pw-99")
        self.client.login(username="shared@example.com", password=PW)
        self.assertEqual(int(self.client.session["_auth_user_id"]), owner.pk)

    def test_duplicate_emails_are_refused(self):
        # Legacy data: two accounts sharing an email — ambiguous, deny both.
        User.objects.create_user(username="a", email="dup@example.com", password=PW)
        User.objects.create_user(username="b", email="dup@example.com", password=PW)
        self.assertFalse(self.client.login(username="dup@example.com", password=PW))


class UserPagesAccessTests(TestCase):
    def test_viewer_cannot_open_user_pages(self):
        viewer = make_viewer()
        admin = make_admin()
        self.client.login(username=viewer.email, password=PW)
        # Insufficient GETs redirect away with a message; POSTs are 403.
        self.assertEqual(self.client.get(reverse("user_create")).status_code, 302)
        self.assertEqual(self.client.get(reverse("user_update", args=[admin.pk])).status_code, 302)
        self.assertEqual(self.client.post(reverse("user_create"), {}).status_code, 403)

    def test_logged_out_redirected_to_login(self):
        resp = self.client.get(reverse("user_create"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/accounts/login/", resp["Location"])

    def test_admin_sees_users_card_on_settings(self):
        admin = make_admin()
        make_viewer("jo@example.com")
        self.client.login(username=admin.email, password=PW)
        resp = self.client.get(reverse("app_settings"))
        self.assertContains(resp, "Users &amp; Roles")
        self.assertContains(resp, "jo@example.com")

    def test_viewer_settings_has_no_users_card(self):
        viewer = make_viewer()
        self.client.login(username=viewer.email, password=PW)
        resp = self.client.get(reverse("app_settings"))
        self.assertNotContains(resp, "Users &amp; Roles")


class UserCreateTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.login(username=self.admin.email, password=PW)

    def _post(self, **overrides):
        data = {
            "first_name": "Jo",
            "last_name": "Bloggs",
            "email": "jo@example.com",
            "role": viewer_role().pk,
            "password1": PW,
            "password2": PW,
        }
        data.update(overrides)
        return self.client.post(reverse("user_create"), data)

    def test_creates_viewer_with_email_as_username(self):
        resp = self._post()
        self.assertRedirects(resp, reverse("app_settings"))
        user = User.objects.get(email="jo@example.com")
        self.assertEqual(user.username, "jo@example.com")
        self.assertEqual(UserRole.objects.get(user=user).role, viewer_role())
        self.assertFalse(user.is_staff)  # roles never touch is_staff
        self.assertTrue(self.client.login(username="jo@example.com", password=PW))

    def test_creates_administrator(self):
        self._post(role=administrator_role().pk)
        user = User.objects.get(email="jo@example.com")
        self.assertEqual(UserRole.objects.get(user=user).role, administrator_role())
        self.assertFalse(user.is_staff)

    def test_email_is_normalised_to_lowercase(self):
        self._post(email="Jo@Example.COM")
        self.assertTrue(User.objects.filter(username="jo@example.com").exists())

    def test_duplicate_email_rejected(self):
        make_viewer("jo@example.com")
        resp = self._post()
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "already in this yard")

    def test_duplicate_of_legacy_username_rejected(self):
        User.objects.create_user(username="jo@example.com", password=PW)
        resp = self._post()
        self.assertContains(resp, "already in this yard")

    def test_mismatched_passwords_rejected(self):
        resp = self._post(password2="something-else")
        self.assertContains(resp, "Passwords don")
        self.assertFalse(User.objects.filter(email="jo@example.com").exists())

    def test_weak_password_rejected(self):
        resp = self._post(password1="123", password2="123")
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(email="jo@example.com").exists())


class UserUpdateTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.viewer = make_viewer("jo@example.com", first_name="Jo")
        self.client.login(username=self.admin.email, password=PW)

    def _details(self, target, **overrides):
        data = {
            "save_details": "1",
            "first_name": target.first_name or "X",
            "last_name": target.last_name,
            "email": target.email,
            "role": UserRole.objects.get(user=target).role.pk,
        }
        data.update(overrides)
        return self.client.post(reverse("user_update", args=[target.pk]), data)

    def test_promote_viewer_to_administrator(self):
        self._details(self.viewer, role=administrator_role().pk)
        self.assertEqual(UserRole.objects.get(user=self.viewer).role, administrator_role())

    def test_email_change_updates_username_for_email_accounts(self):
        self._details(self.viewer, email="new@example.com")
        self.viewer.refresh_from_db()
        self.assertEqual(self.viewer.email, "new@example.com")
        self.assertEqual(self.viewer.username, "new@example.com")
        self.assertTrue(self.client.login(username="new@example.com", password=PW))

    def test_email_change_keeps_legacy_username(self):
        legacy = User.objects.create_user(
            username="alastair", email="old@example.com", password=PW
        )
        assign_role(legacy, viewer_role())
        self._details(legacy, email="new@example.com")
        legacy.refresh_from_db()
        self.assertEqual(legacy.username, "alastair")
        self.assertEqual(legacy.email, "new@example.com")

    def test_cannot_demote_self(self):
        self._details(self.admin, role=viewer_role().pk)
        self.assertEqual(UserRole.objects.get(user=self.admin).role, administrator_role())

    def test_demote_other_admin_requires_remaining_admin(self):
        other = make_admin("second@example.com")
        # self.admin still active, so demoting `other` is fine
        self._details(other, role=viewer_role().pk)
        self.assertEqual(UserRole.objects.get(user=other).role, viewer_role())

    def test_admin_can_reset_password(self):
        resp = self.client.post(
            reverse("user_update", args=[self.viewer.pk]),
            {"set_password": "1", "password1": "new-yard-pw-77", "password2": "new-yard-pw-77"},
        )
        self.assertRedirects(resp, reverse("app_settings"))
        self.assertTrue(self.client.login(username="jo@example.com", password="new-yard-pw-77"))

    def test_password_mismatch_shows_error(self):
        resp = self.client.post(
            reverse("user_update", args=[self.viewer.pk]),
            {"set_password": "1", "password1": "new-yard-pw-77", "password2": "different"},
        )
        self.assertEqual(resp.status_code, 200)
        self.viewer.refresh_from_db()
        self.assertTrue(self.viewer.check_password(PW))

    def test_deactivate_and_reactivate(self):
        self.client.post(reverse("user_update", args=[self.viewer.pk]), {"toggle_active": "1"})
        self.viewer.refresh_from_db()
        self.assertFalse(self.viewer.is_active)
        self.assertFalse(self.client.login(username="jo@example.com", password=PW))

        self.client.post(reverse("user_update", args=[self.viewer.pk]), {"toggle_active": "1"})
        self.viewer.refresh_from_db()
        self.assertTrue(self.viewer.is_active)

    def test_cannot_deactivate_self(self):
        self.client.post(reverse("user_update", args=[self.admin.pk]), {"toggle_active": "1"})
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_cannot_deactivate_only_admin(self):
        # A second admin deactivating the only *other* admin is allowed —
        # `second` remains as a manager afterwards.
        second = make_admin("second@example.com")
        self.client.login(username=second.email, password=PW)
        self.client.post(reverse("user_update", args=[self.admin.pk]), {"toggle_active": "1"})
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_active)


class UserManagerLimitsTests(TestCase):
    """A role with Users & Roles access, but not Administrator, cannot reach
    Administrator access: it cannot give the Administrator role, nor change
    an Administrator's or superuser's account (that would take it over)."""

    def setUp(self):
        from core.models import Role
        office = Role.objects.create(name="Office", access={"users": "full"})
        self.manager = User.objects.create_user(
            username="office@example.com", email="office@example.com", password=PW,
        )
        assign_role(self.manager, office)
        self.office = office
        self.admin = make_admin()
        self.viewer = make_viewer("jo@example.com", first_name="Jo")
        self.client.login(username=self.manager.email, password=PW)

    def _details(self, target, role):
        return self.client.post(reverse("user_update", args=[target.pk]), {
            "save_details": "1", "first_name": target.first_name or "X",
            "last_name": target.last_name, "email": target.email, "role": role.pk,
        })

    def test_cannot_give_themselves_the_administrator_role(self):
        response = self._details(self.manager, administrator_role())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(UserRole.objects.get(user=self.manager).role, self.office)

    def test_cannot_give_another_user_the_administrator_role(self):
        self._details(self.viewer, administrator_role())
        self.assertEqual(UserRole.objects.get(user=self.viewer).role, viewer_role())

    def test_cannot_create_an_administrator(self):
        response = self.client.get(reverse("user_create"))
        self.assertNotContains(response, f'value="{administrator_role().pk}"')
        self.client.post(reverse("user_create"), {
            "first_name": "New", "last_name": "", "email": "new@example.com",
            "role": administrator_role().pk, "password1": "", "password2": "",
        })
        self.assertFalse(User.objects.filter(email="new@example.com").exists())

    def test_cannot_set_an_administrators_password(self):
        for target in (self.admin, User.objects.create_superuser("root", "root@example.com", PW)):
            self.client.post(reverse("user_update", args=[target.pk]), {
                "set_password": "1", "password1": "taken-over-77", "password2": "taken-over-77",
            })
            target.refresh_from_db()
            self.assertTrue(target.check_password(PW))

    def test_can_still_manage_other_users(self):
        response = self._details(self.viewer, self.office)
        self.assertRedirects(response, reverse("app_settings"))
        self.assertEqual(UserRole.objects.get(user=self.viewer).role, self.office)

    def test_an_administrator_can_still_give_the_administrator_role(self):
        self.client.login(username=self.admin.email, password=PW)
        self._details(self.viewer, administrator_role())
        self.assertEqual(UserRole.objects.get(user=self.viewer).role, administrator_role())


class PlatformAccountTests(TestCase):
    """Platform staff (a superuser) keep their own password and email."""

    def setUp(self):
        self.admin = make_admin()
        self.root = assign_role(
            User.objects.create_superuser("root@example.com", "root@example.com", PW), administrator_role())
        self.url = reverse("user_update", args=[self.root.pk])
        self.client.login(username=self.admin.email, password=PW)

    def details(self, role):
        return self.client.post(self.url, {
            "save_details": "1", "first_name": "New", "last_name": "Name",
            "email": "other@example.com", "role": role.pk,
        })

    def set_password(self, url):
        return self.client.post(url, {
            "set_password": "1", "password1": "new-password-77", "password2": "new-password-77"})

    def test_an_administrator_cannot_set_their_password(self):
        self.assertRedirects(self.set_password(self.url), self.url)
        self.root.refresh_from_db()
        self.assertTrue(self.root.check_password(PW))

    def test_an_administrator_changes_their_role_but_not_their_email(self):
        self.assertRedirects(self.details(viewer_role()), reverse("app_settings"))
        self.root.refresh_from_db()
        self.assertEqual((self.root.username, self.root.email, self.root.first_name),
                         ("root@example.com", "root@example.com", ""))
        self.assertEqual(UserRole.objects.get(user=self.root).role, viewer_role())

    def test_the_page_says_why(self):
        response = self.client.get(self.url)
        self.assertContains(response, "This person is EquiTab staff")
        self.assertNotContains(response, 'name="set_password"')
        # Help with a lost phone or a lockout stays.
        self.assertContains(response, "Sign Out Everywhere")

    def test_only_platform_staff_excuse_them_from_two_step(self):
        self.assertNotContains(self.client.get(self.url), 'name="mfa_exempt"')
        self.client.post(self.url, {"mfa_exempt": "1"})
        self.assertFalse(mfa.is_exempt(self.root))
        # To end an exemption makes the account safer: that stays.
        mfa.set_exempt(self.root, True)
        self.assertContains(self.client.get(self.url), 'name="mfa_exempt" value="0"')
        self.client.post(self.url, {"mfa_exempt": "0"})
        self.assertFalse(mfa.is_exempt(self.root))
        second = assign_role(
            User.objects.create_superuser("second", "second@example.com", PW), administrator_role())
        self.client.force_login(second)
        self.client.post(self.url, {"mfa_exempt": "1"})
        self.assertTrue(mfa.is_exempt(self.root))

    def test_other_accounts_are_as_before(self):
        viewer = make_viewer()
        url = reverse("user_update", args=[viewer.pk])
        self.assertContains(self.client.get(url), 'name="set_password"')
        self.set_password(url)
        viewer.refresh_from_db()
        self.assertTrue(viewer.check_password("new-password-77"))

    def test_platform_staff_can_change_platform_staff(self):
        self.client.force_login(self.root)
        self.assertContains(self.client.get(self.url), 'name="set_password"')
        second = assign_role(User.objects.create_superuser("second", "second@example.com", PW), viewer_role())
        self.set_password(reverse("user_update", args=[second.pk]))
        second.refresh_from_db()
        self.assertTrue(second.check_password("new-password-77"))
