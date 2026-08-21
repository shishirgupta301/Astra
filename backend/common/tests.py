# Tests for the common app: response envelope, global exception handling,
# pagination metadata, request-ID middleware, and AppException behavior.
from django.contrib.auth.models import User
from django.http import Http404
from django.test import TestCase, override_settings
from rest_framework import exceptions as drf_exceptions
from rest_framework import status
from rest_framework.request import Request
from rest_framework.test import APITestCase, APIRequestFactory

from common.captcha import generate_captcha
from common.exceptions import (
    AppException,
    AuthenticationFailed,
    BadRequest,
    Conflict,
    Forbidden,
    NotFound,
    ServiceUnavailable,
    custom_exception_handler,
)
from common.pagination import DefaultPagination


@override_settings(AUTH_THROTTLE_RATE='1000/min')
class ResponseEnvelopeTests(APITestCase):
    """All endpoints must return the standard envelope."""

    REGISTER_URL = '/api/v1/auth/register/'
    LOGIN_URL = '/api/v1/auth/jwt/create/'
    PROFILE_URL = '/api/v1/auth/profile/'
    HEALTH_URL = '/api/health/'

    def register_payload(self, **overrides):
        payload = {
            'email': 'test@example.com',
            'username': 'testuser',
            'password': 'S3curePass!x',
        }
        payload.update(overrides)
        return payload

    def login_payload(self, email='test@example.com', password='S3curePass!x'):
        challenge = generate_captcha()
        return {
            'email': email,
            'password': password,
            'captcha_id': challenge['id'],
            'captcha_answer': challenge['answer'],
        }

    def test_health_returns_envelope(self):
        res = self.client.get(self.HEALTH_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['success'])
        self.assertEqual(res.data['data']['status'], 'ok')
        self.assertIsNone(res.data['errors'])
        self.assertIn('message', res.data)

    def test_register_success_envelope(self):
        res = self.client.post(self.REGISTER_URL, self.register_payload())
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res.data['success'])
        self.assertEqual(res.data['data']['email'], 'test@example.com')
        self.assertIsNone(res.data['errors'])

    def test_register_validation_error_envelope(self):
        res = self.client.post(
            self.REGISTER_URL,
            self.register_payload(email='not-an-email'),
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(res.data['success'])
        self.assertIsNone(res.data['data'])
        self.assertIn('email', res.data['errors'])
        self.assertEqual(res.data['message'], 'Validation failed.')

    def test_login_success_envelope(self):
        self.client.post(self.REGISTER_URL, self.register_payload())
        res = self.client.post(self.LOGIN_URL, self.login_payload())
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['success'])
        self.assertIn('access', res.data['data'])
        self.assertIn('refresh', res.data['data'])

    def test_login_invalid_credentials_envelope(self):
        res = self.client.post(
            self.LOGIN_URL,
            self.login_payload(password='wrong-password'),
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(res.data['success'])
        self.assertIsNone(res.data['data'])
        self.assertIn('No active account', res.data['message'])

    def test_profile_requires_auth_envelope(self):
        """Unauthenticated request → JWT 401 re-wrapped into the envelope."""
        res = self.client.get(self.PROFILE_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(res.data['success'])
        self.assertIsNone(res.data['data'])
        self.assertIsNotNone(res.data['errors'])

    def test_profile_success_envelope(self):
        self.client.post(self.REGISTER_URL, self.register_payload())
        login = self.client.post(self.LOGIN_URL, self.login_payload())
        self.client.credentials(
            HTTP_AUTHORIZATION='Bearer ' + login.data['data']['access']
        )
        res = self.client.get(self.PROFILE_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['success'])
        self.assertEqual(res.data['data']['email'], 'test@example.com')


class PaginationTests(TestCase):
    """DefaultPagination emits meta.pagination inside the envelope."""

    @classmethod
    def setUpTestData(cls):
        for i in range(25):
            User.objects.create_user(username=f'user{i}', password='x')

    def _paginated(self, query=''):
        factory = APIRequestFactory()
        request = Request(factory.get(f'/api/v1/things/{query}'))
        paginator = DefaultPagination()
        queryset = User.objects.order_by('id')
        page = paginator.paginate_queryset(queryset, request)
        return paginator.get_paginated_response(page)

    def test_meta_structure(self):
        res = self._paginated()
        self.assertTrue(res.data['success'])
        self.assertEqual(len(res.data['data']), 20)
        pagination = res.data['meta']['pagination']
        self.assertEqual(pagination['count'], 25)
        self.assertEqual(pagination['page'], 1)
        self.assertEqual(pagination['page_size'], 20)
        self.assertEqual(pagination['total_pages'], 2)
        self.assertIsNotNone(pagination['next'])
        self.assertIsNone(pagination['previous'])

    def test_second_page(self):
        res = self._paginated('?page=2')
        pagination = res.data['meta']['pagination']
        self.assertEqual(pagination['page'], 2)
        self.assertEqual(len(res.data['data']), 5)
        self.assertIsNone(pagination['next'])
        self.assertIsNotNone(pagination['previous'])

    def test_page_size_clamped_to_max(self):
        res = self._paginated('?page_size=500')
        self.assertEqual(res.data['meta']['pagination']['page_size'], 100)

    def test_custom_page_size(self):
        res = self._paginated('?page_size=10')
        pagination = res.data['meta']['pagination']
        self.assertEqual(pagination['page_size'], 10)
        self.assertEqual(pagination['total_pages'], 3)


class EmptyPaginationTests(TestCase):
    """Paginating an empty queryset must not blow up."""

    def test_empty_queryset_meta(self):
        factory = APIRequestFactory()
        request = Request(factory.get('/api/v1/things/'))
        paginator = DefaultPagination()
        page = paginator.paginate_queryset(User.objects.none(), request)
        res = paginator.get_paginated_response(page)
        self.assertEqual(res.data['data'], [])
        pagination = res.data['meta']['pagination']
        self.assertEqual(pagination['count'], 0)
        self.assertEqual(pagination['total_pages'], 1)
        self.assertIsNone(pagination['next'])
        self.assertIsNone(pagination['previous'])

    def test_out_of_range_page_raises_not_found(self):
        factory = APIRequestFactory()
        request = Request(factory.get('/api/v1/things/?page=99'))
        paginator = DefaultPagination()
        with self.assertRaises(drf_exceptions.NotFound):
            paginator.paginate_queryset(User.objects.none(), request)


class RequestIDMiddlewareTests(APITestCase):
    """X-Request-ID is echoed on responses (and generated when absent)."""

    def test_request_id_generated(self):
        res = self.client.get('/api/health/')
        self.assertIn('X-Request-ID', res.headers)
        self.assertEqual(len(res.headers['X-Request-ID']), 32)

    def test_incoming_request_id_preserved(self):
        res = self.client.get(
            '/api/health/',
            headers={'X-Request-ID': 'my-trace-id-123'},
        )
        self.assertEqual(res.headers['X-Request-ID'], 'my-trace-id-123')


class AppExceptionTests(TestCase):
    """AppException subclasses carry sane defaults and accept overrides."""

    def test_defaults_are_applied(self):
        exc = BadRequest()
        self.assertEqual(exc.message, 'Invalid request.')
        self.assertEqual(exc.code, 'bad_request')
        self.assertEqual(exc.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNone(exc.errors)

    def test_all_subclass_status_codes(self):
        cases = [
            (BadRequest, 400),
            (AuthenticationFailed, 401),
            (Forbidden, 403),
            (NotFound, 404),
            (Conflict, 409),
            (ServiceUnavailable, 503),
        ]
        for cls, expected in cases:
            self.assertEqual(cls().status_code, expected, cls.__name__)

    def test_overrides(self):
        exc = NotFound(
            'User profile missing.',
            code='profile_missing',
            errors={'user': ['not found']},
        )
        self.assertEqual(exc.message, 'User profile missing.')
        self.assertEqual(exc.code, 'profile_missing')
        self.assertEqual(exc.errors, {'user': ['not found']})
        self.assertEqual(exc.status_code, status.HTTP_404_NOT_FOUND)

    def test_ad_hoc_status_code_override(self):
        exc = BadRequest('Too many attempts.', status_code=429)
        self.assertEqual(exc.status_code, 429)

    def test_str_returns_message(self):
        self.assertEqual(str(NotFound('Nothing here.')), 'Nothing here.')


class ExceptionHandlerUnitTests(TestCase):
    """custom_exception_handler converts every failure into the envelope."""

    def _handle(self, exc):
        return custom_exception_handler(exc, {'view': None, 'request': None})

    def test_app_exception_formats_envelope(self):
        res = self._handle(Conflict('Email already exists.'))
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(res.data['success'])
        self.assertEqual(res.data['message'], 'Email already exists.')
        self.assertIsNone(res.data['data'])
        self.assertIsNone(res.data['errors'])

    def test_app_exception_carries_errors(self):
        res = self._handle(BadRequest('Bad input.', errors={'qty': ['min 1']}))
        self.assertEqual(res.data['errors'], {'qty': ['min 1']})

    def test_drf_validation_error_rewrapped(self):
        exc = drf_exceptions.ValidationError({'field': ['This field is required.']})
        res = self._handle(exc)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(res.data['success'])
        self.assertEqual(res.data['message'], 'Validation failed.')
        self.assertEqual(res.data['errors'], {'field': ['This field is required.']})

    def test_drf_authentication_failed_message_extracted(self):
        exc = drf_exceptions.AuthenticationFailed('Expired token.')
        res = self._handle(exc)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res.data['message'], 'Expired token.')

    def test_http404_becomes_envelope(self):
        res = self._handle(Http404())
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res.data['message'], 'Not found.')

    def test_throttled_message_extracted(self):
        exc = drf_exceptions.Throttled(wait=30)
        res = self._handle(exc)
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn('throttled', res.data['message'].lower())

    @override_settings(DEBUG=False)
    def test_unhandled_exception_generic_500_in_production(self):
        res = self._handle(ValueError('secret internals'))
        self.assertEqual(res.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertFalse(res.data['success'])
        self.assertEqual(res.data['message'], 'Internal server error.')
        # No internals leak to the client in production mode.
        self.assertIsNone(res.data['errors'])

    @override_settings(DEBUG=True)
    def test_unhandled_exception_details_in_debug(self):
        res = self._handle(ValueError('boom'))
        self.assertEqual(res.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertIn('exception', res.data['errors'])
        self.assertIn('boom', res.data['errors']['exception'])
