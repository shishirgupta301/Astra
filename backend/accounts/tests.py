# End-to-end API tests for the accounts app:
# registration, JWT login/refresh, and profile management.
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import UserProfile
from common.captcha import generate_captcha


@override_settings(AUTH_THROTTLE_RATE='1000/min')
class AuthAPITestBase(APITestCase):
    REGISTER_URL = '/api/v1/auth/register/'
    LOGIN_URL = '/api/v1/auth/jwt/create/'
    REFRESH_URL = '/api/v1/auth/jwt/refresh/'
    PROFILE_URL = '/api/v1/auth/profile/'

    EMAIL = 'test@example.com'
    USERNAME = 'testuser'
    PASSWORD = 'S3curePass!x'

    def register_payload(self, **overrides):
        payload = {
            'email': self.EMAIL,
            'username': self.USERNAME,
            'password': self.PASSWORD,
            'first_name': 'Test',
            'last_name': 'User',
        }
        payload.update(overrides)
        return payload

    def register(self, **overrides):
        return self.client.post(self.REGISTER_URL, self.register_payload(**overrides))

    def login(self, email=None, password=None):
        challenge = generate_captcha()
        return self.client.post(self.LOGIN_URL, {
            'email': email or self.EMAIL,
            'password': password or self.PASSWORD,
            'captcha_id': challenge['id'],
            'captcha_answer': challenge['answer'],
        })

    def captcha_fields(self, challenge=None):
        """Fresh captcha fields for direct client.post calls."""
        challenge = challenge or generate_captcha()
        return {'captcha_id': challenge['id'], 'captcha_answer': challenge['answer']}

    def auth_client(self):
        """Register + login, then attach the Bearer token to the client."""
        self.register()
        res = self.login()
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.client.credentials(
            HTTP_AUTHORIZATION='Bearer ' + res.data['data']['access']
        )
        return res.data['data']


class RegisterAPITests(AuthAPITestBase):
    def test_register_creates_user_and_profile(self):
        res = self.register()
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        user = User.objects.get(email=self.EMAIL)
        self.assertEqual(user.username, self.USERNAME)
        self.assertTrue(user.check_password(self.PASSWORD))
        # Signal must have auto-created the profile.
        self.assertTrue(UserProfile.objects.filter(user=user).exists())

    def test_register_response_contains_user_data_not_password(self):
        res = self.register()
        data = res.data['data']
        self.assertEqual(data['email'], self.EMAIL)
        self.assertEqual(data['username'], self.USERNAME)
        self.assertNotIn('password', data)

    def test_duplicate_email_case_insensitive_rejected(self):
        self.register()
        res = self.register(username='otheruser', email='TEST@EXAMPLE.COM')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', res.data['errors'])
        self.assertEqual(User.objects.count(), 1)

    def test_missing_required_fields_rejected(self):
        res = self.client.post(self.REGISTER_URL, {})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        for field in ('email', 'username', 'password'):
            self.assertIn(field, res.data['errors'])

    def test_short_password_rejected(self):
        res = self.register(password='Sh0rt!')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', res.data['errors'])

    def test_common_password_rejected(self):
        res = self.register(password='password123')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', res.data['errors'])

    def test_email_normalized_to_lowercase(self):
        res = self.register(email='Test.User@EXAMPLE.COM')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['data']['email'], 'test.user@example.com')

    def test_email_whitespace_stripped(self):
        res = self.register(email='  spaced@example.com  ')
        self.assertEqual(res.data['data']['email'], 'spaced@example.com')


class LoginAPITests(AuthAPITestBase):
    def test_login_returns_tokens(self):
        self.register()
        res = self.login()
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['success'])
        self.assertTrue(len(res.data['data']['access']) > 20)
        self.assertTrue(len(res.data['data']['refresh']) > 20)

    def test_login_email_case_insensitive(self):
        self.register()
        res = self.login(email='TEST@EXAMPLE.COM')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_wrong_password_401(self):
        self.register()
        res = self.login(password='WrongPassword1!')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(res.data['success'])

    def test_unknown_email_401(self):
        res = self.login(email='ghost@example.com')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_missing_email_400(self):
        res = self.client.post(self.LOGIN_URL, {'password': self.PASSWORD})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data['message'], 'Email and password are required.')

    def test_missing_password_400(self):
        res = self.client.post(self.LOGIN_URL, {'email': self.EMAIL})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_user_401(self):
        self.register()
        User.objects.filter(email=self.EMAIL).update(is_active=False)
        res = self.login()
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class RefreshTokenTests(AuthAPITestBase):
    def test_refresh_returns_new_access_token(self):
        tokens = self.auth_client()
        res = self.client.post(
            self.REFRESH_URL,
            {'refresh': tokens['refresh']},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)

    def test_refresh_with_garbage_token_enveloped_401(self):
        res = self.client.post(self.REFRESH_URL, {'refresh': 'not-a-token'})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(res.data['success'])
        self.assertIsNone(res.data['data'])

    def test_refresh_with_empty_body_400(self):
        res = self.client.post(self.REFRESH_URL, {})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class ProfileAPITests(AuthAPITestBase):
    def test_get_profile_authenticated(self):
        self.auth_client()
        res = self.client.get(self.PROFILE_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data['data']
        self.assertEqual(data['email'], self.EMAIL)
        self.assertEqual(data['first_name'], 'Test')
        self.assertIn('profile', data)

    def test_get_profile_unauthenticated_401(self):
        res = self.client.get(self.PROFILE_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_put_updates_user_fields(self):
        self.auth_client()
        res = self.client.put(self.PROFILE_URL, {
            'first_name': 'John',
            'last_name': 'Doe',
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['first_name'], 'John')
        self.assertEqual(res.data['data']['last_name'], 'Doe')
        user = User.objects.get(email=self.EMAIL)
        self.assertEqual(user.first_name, 'John')

    def test_put_updates_nested_profile_fields_persisted(self):
        self.auth_client()
        res = self.client.put(self.PROFILE_URL, {
            'telegram_chat_id': '123456789',
            'phone_number': '+911234567890',
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        profile = UserProfile.objects.get(user__email=self.EMAIL)
        self.assertEqual(profile.telegram_chat_id, '123456789')
        self.assertEqual(profile.phone_number, '+911234567890')

    def test_put_invalid_phone_number_400(self):
        self.auth_client()
        res = self.client.put(self.PROFILE_URL, {
            'phone_number': '1' * 25,  # max_length=20
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('phone_number', res.data['errors'])

    def test_profile_roundtrip_after_update(self):
        self.auth_client()
        self.client.put(self.PROFILE_URL, {
            'first_name': 'Jane',
            'telegram_chat_id': '42',
        })
        res = self.client.get(self.PROFILE_URL)
        self.assertEqual(res.data['data']['first_name'], 'Jane')
        self.assertEqual(res.data['data']['profile']['telegram_chat_id'], '42')


class SeedDemoDataTests(AuthAPITestBase):
    def test_seed_creates_demo_users_with_profiles(self):
        call_command('seed_demo_data', '--force')
        self.assertTrue(User.objects.filter(username='demo').exists())
        demo = User.objects.get(username='demo')
        self.assertEqual(demo.email, 'demo@astra.dev')
        self.assertTrue(demo.check_password('Demo!Pass123'))
        profile = UserProfile.objects.get(user=demo)
        self.assertEqual(profile.phone_number, '+911234567890')

    def test_seed_is_idempotent(self):
        call_command('seed_demo_data', '--force')
        call_command('seed_demo_data', '--force')
        self.assertEqual(User.objects.filter(username='demo').count(), 1)
        # Password untouched on the second run.
        demo = User.objects.get(username='demo')
        self.assertTrue(demo.check_password('Demo!Pass123'))

    def test_seeded_user_can_login(self):
        call_command('seed_demo_data', '--force')
        res = self.client.post(self.LOGIN_URL, {
            'email': 'demo@astra.dev',
            'password': 'Demo!Pass123',
            **self.captcha_fields(),
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data['data'])

    def test_seed_from_custom_file(self):
        import json
        import tempfile
        import os

        payload = [{
            'username': 'custom',
            'email': 'custom@example.com',
            'password': 'Custom!Pass123',
            'first_name': 'Custom',
            'last_name': 'Seed',
            'profile': {'telegram_chat_id': '42', 'phone_number': ''},
        }]
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as fh:
            json.dump(payload, fh)
            path = fh.name
        try:
            call_command('seed_demo_data', '--force', '--file', path)
        finally:
            os.unlink(path)

        user = User.objects.get(username='custom')
        self.assertTrue(user.check_password('Custom!Pass123'))
        self.assertEqual(user.profile.telegram_chat_id, '42')

    def test_seed_missing_file_raises_error(self):
        from django.core.management import CommandError
        with self.assertRaises(CommandError):
            call_command('seed_demo_data', '--force', '--file', 'nope.json')


class CaptchaTests(AuthAPITestBase):
    CAPTCHA_URL = '/api/v1/auth/captcha/'

    def test_captcha_endpoint_returns_id_and_svg(self):
        res = self.client.get(self.CAPTCHA_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data['data']
        self.assertTrue(len(data['id']) >= 16)
        self.assertIn('<svg', data['svg'])
        self.assertNotIn('answer', data)  # answer must never reach the client

    def test_login_without_captcha_rejected(self):
        self.register()
        res = self.client.post(self.LOGIN_URL, {
            'email': self.EMAIL,
            'password': self.PASSWORD,
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('CAPTCHA', res.data['message'])

    def test_login_with_wrong_answer_rejected(self):
        self.register()
        challenge = generate_captcha()
        res = self.client.post(self.LOGIN_URL, {
            'email': self.EMAIL,
            'password': self.PASSWORD,
            'captcha_id': challenge['id'],
            'captcha_answer': '99999',
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('CAPTCHA', res.data['message'])

    def test_login_with_unknown_captcha_id_rejected(self):
        self.register()
        res = self.client.post(self.LOGIN_URL, {
            'email': self.EMAIL,
            'password': self.PASSWORD,
            'captcha_id': 'bogus-id',
            'captcha_answer': '1',
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_captcha_is_single_use(self):
        self.register()
        challenge = generate_captcha()
        first = self.client.post(self.LOGIN_URL, {
            'email': self.EMAIL,
            'password': self.PASSWORD,
            **self.captcha_fields(challenge),
        })
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        replay = self.client.post(self.LOGIN_URL, {
            'email': self.EMAIL,
            'password': self.PASSWORD,
            **self.captcha_fields(challenge),
        })
        self.assertEqual(replay.status_code, status.HTTP_400_BAD_REQUEST)

    def test_correct_captcha_with_wrong_password_still_401(self):
        """Captcha gate passes but credentials fail → 401 (not 400)."""
        self.register()
        res = self.login(password='WrongPassword1!')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
