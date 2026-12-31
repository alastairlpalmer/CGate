"""Sign in with a mobile number and the password (core/sign_in_name.py)."""

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.models import AuditEvent, UserProfile
from core.roles_testutils import make_admin, make_user_with_access
from core.sign_in_name import mobile_number

PASSWORD = 'grey-mare-82-gate'
PW = 'correct-horse-battery-staple'
NUMBER = '+447700900123'


class MobileNumberTests(SimpleTestCase):

    def test_ways_to_write_one_number(self):
        for typed in ('07700900123', '07700 900 123', ' 07700-900123 ', '+447700900123',
                      '+44 7700 900123', '+44 (0)7700 900123', '00447700900123', '(07700) 900123',
                      '07700\u00a0900123'):
            self.assertEqual(mobile_number(typed), NUMBER, typed)

    def test_a_number_of_another_country(self):
        self.assertEqual(mobile_number('+353 85 123 4567'), '+353851234567')

    def test_not_a_mobile_number(self):
        for typed in ('', None, '01638 555123', '0770090012', '077009001234', '12345', 'jo@yard.co',
                      '+44 1638 555123', '07700900123 ext 4', '+', '٠٧٧٠٠٩٠٠١٢٣'):
            self.assertEqual(mobile_number(typed), '', typed)


class Base(TestCase):

    def setUp(self):
        self.user = make_user_with_access('jo@example.com', horses='view')
        self.user.email = 'jo@example.com'
        self.user.set_password(PASSWORD)
        self.user.save()

    def give_number(self, user=None, number=NUMBER):
        UserProfile.objects.update_or_create(user=user or self.user, defaults={'sign_in_phone': number})

    def sign_in(self, name, password=PASSWORD):
        self.client.logout()
        response = self.client.post(reverse('login'), {'username': name, 'password': password})
        return response, self.client.session.get('_auth_user_id') == str(self.user.pk)


class SignInTests(Base):

    def test_both_the_email_address_and_the_number_sign_in(self):
        self.give_number()
        for name in ('jo@example.com', '07700 900123', '+447700900123'):
            self.assertTrue(self.sign_in(name)[1], name)

    def test_the_number_needs_the_password(self):
        self.give_number()
        self.assertFalse(self.sign_in('07700900123', 'wrong')[1])

    def test_a_contact_number_that_was_not_chosen_does_not_sign_in(self):
        UserProfile.objects.create(user=self.user, phone='07700 900123')
        self.assertFalse(self.sign_in('07700900123')[1])

    def test_a_deactivated_person_does_not_sign_in(self):
        self.give_number()
        get_user_model().objects.filter(pk=self.user.pk).update(is_active=False)
        self.assertFalse(self.sign_in('07700900123')[1])

    def test_a_username_comes_before_a_number(self):
        self.give_number()
        other = get_user_model().objects.create_user('07700900123', password=PW)
        self.assertFalse(self.sign_in('07700900123')[1])
        self.sign_in('07700900123', PW)
        self.assertEqual(self.client.session.get('_auth_user_id'), str(other.pk))

    @override_settings(AXES_ENABLED=True, AXES_FAILURE_LIMIT=5)
    def test_the_number_and_the_email_address_share_one_lockout(self):
        self.give_number()
        for name in ('07700900123', '+447700900123', 'jo@example.com', '07700 900 123', 'JO@example.com'):
            response, _ = self.sign_in(name, 'wrong')
        self.assertEqual(response.status_code, 429)
        self.assertFalse(self.sign_in('07700900123')[1])
        self.assertFalse(self.sign_in('jo@example.com')[1])

    def test_the_page_offers_both(self):
        self.assertContains(self.client.get(reverse('login')), 'Email or mobile number')


class ProfileTests(Base):

    def save(self, **changes):
        self.client.force_login(self.user)
        return self.client.post(reverse('profile'), {
            'action': 'details', 'first_name': 'Jo', 'last_name': '', 'email': 'jo@example.com',
            'phone': '07700 900123', 'display_size': 'medium', **changes,
        })

    def number(self):
        return UserProfile.objects.get(user=self.user).sign_in_phone

    def test_add_then_stop(self):
        self.assertEqual(self.save(phone_signs_in='on').status_code, 302)
        self.assertEqual(self.number(), NUMBER)
        self.assertEqual(UserProfile.objects.get(user=self.user).phone, '07700 900123')
        self.assertTrue(AuditEvent.objects.filter(detail='Added a mobile number to sign in with').exists())
        self.save()
        self.assertIsNone(self.number())

    def test_a_number_of_another_person_is_refused(self):
        self.give_number(make_user_with_access('sam', horses='view'))
        self.assertContains(self.save(phone_signs_in='on'), 'Another person already signs in with this number.')
        self.assertIsNone(self.number())
        # As a contact number it is accepted: two people can share a phone.
        self.assertEqual(self.save().status_code, 302)

    def test_a_landline_or_no_number_is_refused(self):
        for phone in ('01638 555123', ''):
            self.assertContains(self.save(phone=phone, phone_signs_in='on'), 'Enter a mobile number')

    def test_a_person_with_no_password_keeps_their_number(self):
        self.give_number()
        self.user.set_unusable_password()
        self.user.save()
        self.assertEqual(self.save().status_code, 302)
        self.assertEqual(self.number(), NUMBER)
        self.assertNotContains(self.client.get(reverse('profile')), 'Use this number to sign in')

    def give_two_numbers(self):
        """An Administrator set a sign-in number that is not the contact phone."""
        self.give_number()
        UserProfile.objects.filter(user=self.user).update(phone='07700 900456')

    def test_the_page_does_not_say_that_the_contact_phone_signs_in(self):
        self.give_two_numbers()
        self.client.force_login(self.user)
        response = self.client.get(reverse('profile'))
        self.assertFalse(response.context['form']['phone_signs_in'].value())
        self.assertContains(response, f'You sign in with {NUMBER} now.')

    def test_a_save_as_the_page_opened_keeps_the_other_sign_in_number(self):
        self.give_two_numbers()
        self.client.force_login(self.user)
        ticked = self.client.get(reverse('profile')).context['form']['phone_signs_in'].value()
        box = {'phone_signs_in': 'on'} if ticked else {}
        self.assertEqual(self.save(phone='07700 900456', first_name='Joanna', **box).status_code, 302)
        self.assertEqual(self.number(), NUMBER)
        self.assertFalse(AuditEvent.objects.filter(detail__contains='sign in').exists())

    def test_a_tick_changes_to_the_contact_phone_and_then_it_can_stop(self):
        self.give_two_numbers()
        self.save(phone='07700 900456', phone_signs_in='on')
        self.assertEqual(self.number(), '+447700900456')
        self.save(phone='07700 900456')
        self.assertIsNone(self.number())

    def test_the_same_number_typed_in_another_way_is_still_ticked(self):
        self.give_number()
        UserProfile.objects.filter(user=self.user).update(phone='07700 900 123')
        self.client.force_login(self.user)
        response = self.client.get(reverse('profile'))
        self.assertTrue(response.context['form']['phone_signs_in'].value())
        self.assertNotContains(response, 'You sign in with')


class UserSettingsTests(Base):

    def setUp(self):
        super().setUp()
        self.admin = make_admin('boss')
        self.client.force_login(self.admin)

    def details(self, **changes):
        from organisations.roles import role_in_yard
        return {'first_name': 'Jo', 'last_name': '', 'email': 'jo@example.com',
                'role': role_in_yard(self.user).pk, **changes}

    def update(self, **changes):
        return self.client.post(reverse('user_update', args=[self.user.pk]), {'save_details': '1', **self.details(**changes)})

    def test_an_administrator_adds_and_removes_the_number(self):
        self.update(mobile='07700 900123')
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual((profile.sign_in_phone, profile.phone), (NUMBER, NUMBER))
        self.assertFalse(AuditEvent.objects.filter(detail__contains='900123').exists())
        self.update()  # a page that was open before the field existed
        profile.refresh_from_db()
        self.assertEqual(profile.sign_in_phone, NUMBER)
        self.update(mobile='')
        profile.refresh_from_db()
        self.assertIsNone(profile.sign_in_phone)

    def test_a_new_user_can_start_with_a_number(self):
        self.client.post(reverse('user_create'), self.details(
            email='new@example.com', mobile='07700 900456', password1=PASSWORD, password2=PASSWORD))
        self.assertEqual(UserProfile.objects.get(user__email='new@example.com').sign_in_phone, '+447700900456')

    def test_a_taken_number_is_refused(self):
        self.give_number(self.admin)
        self.assertContains(self.update(mobile=NUMBER), 'Another person already signs in with this number.')

    def test_the_number_of_a_locked_account_is_not_changed(self):
        self.give_number()
        get_user_model().objects.filter(pk=self.user.pk).update(is_superuser=True)
        self.admin.is_superuser = False
        self.admin.save()
        self.update(mobile='07700 900999')
        self.assertEqual(UserProfile.objects.get(user=self.user).sign_in_phone, NUMBER)
        self.assertNotContains(self.client.get(reverse('user_update', args=[self.user.pk])), '900123')
