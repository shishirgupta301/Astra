# Views — register, get/update profile, custom JWT login, health
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, inline_serializer

from common.captcha import generate_captcha, validate_captcha
from common.responses import error_response, success_response

from .serializers import UserCreateSerializer, UserSerializer, UserUpdateSerializer


class AuthRateThrottle(AnonRateThrottle):
    """Brute-force protection for anonymous auth endpoints.

    Rate is configurable via AUTH_THROTTLE_RATE (e.g. '10/min');
    resolved per-request so tests can override it.
    """

    def get_rate(self):
        return getattr(settings, 'AUTH_THROTTLE_RATE', None) or super().get_rate()


@extend_schema(
    request=UserCreateSerializer,
    responses={201: UserSerializer},
    auth=[],
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def register_view(request):
    """
    POST /api/auth/register/
    Create a new user account. Returns user data on success.
    """
    serializer = UserCreateSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        return success_response(
            UserSerializer(user).data,
            message='User registered successfully.',
            status_code=status.HTTP_201_CREATED,
        )
    return error_response(
        message='Validation failed.',
        errors=serializer.errors,
        status_code=status.HTTP_400_BAD_REQUEST,
    )


@extend_schema(
    request=inline_serializer(
        'TokenCreateRequest',
        {
            'email': serializers.EmailField(),
            'password': serializers.CharField(write_only=True),
            'captcha_id': serializers.CharField(),
            'captcha_answer': serializers.CharField(),
        },
    ),
    responses={
        200: inline_serializer(
            'TokenCreateResponse',
            {
                'access': serializers.CharField(),
                'refresh': serializers.CharField(),
            },
        ),
    },
    auth=[],
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def custom_token_create_view(request):
    """
    POST /api/v1/auth/jwt/create/
    Custom JWT login — accepts a captcha challenge plus 'email' + 'password'.
    Authenticates by email (not username) to match LOGIN_FIELD.
    """
    email = request.data.get('email', '').strip()
    password = request.data.get('password', '')

    if not email or not password:
        return error_response(
            message='Email and password are required.',
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if not validate_captcha(
        request.data.get('captcha_id'),
        request.data.get('captcha_answer'),
    ):
        return error_response(
            message='CAPTCHA invalid or expired. Please try the new challenge.',
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # filter().first() instead of get() — the default User model allows
    # duplicate emails, and get() would raise MultipleObjectsReturned (500).
    user_obj = User.objects.filter(email__iexact=email).first()

    user = None
    if user_obj is not None:
        # Authenticate using the username (Django auth backend needs it)
        user = authenticate(username=user_obj.username, password=password)

    if user is None or not user.is_active:
        return error_response(
            message='No active account found with the given credentials',
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    refresh = RefreshToken.for_user(user)

    return success_response(
        {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        },
        message='Login successful.',
    )


@extend_schema(responses=UserSerializer)
@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def profile_view(request):
    """
    GET  /api/auth/profile/ — get current user profile
    PUT  /api/auth/profile/ — update profile (first_name, last_name, telegram_chat_id, phone_number)
    """
    user = request.user

    if request.method == 'GET':
        return success_response(
            UserSerializer(user).data,
            message='Profile retrieved.',
        )

    serializer = UserUpdateSerializer(user, data=request.data)
    if not serializer.is_valid():
        return error_response(
            message='Validation failed.',
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    serializer.save()
    return success_response(
        UserSerializer(user).data,
        message='Profile updated.',
    )


@extend_schema(
    responses=inline_serializer('HealthResponse', {'status': serializers.CharField()}),
    auth=[],
)
@api_view(['GET'])
@permission_classes([AllowAny])
def health_view(request):
    """GET /api/health/ — liveness probe."""
    return success_response({'status': 'ok'}, message='Healthy')


@extend_schema(
    responses=inline_serializer(
        'CaptchaResponse',
        {
            'id': serializers.CharField(),
            'svg': serializers.CharField(),
        },
    ),
    auth=[],
)
@api_view(['GET'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def captcha_view(request):
    """
    GET /api/v1/auth/captcha/
    Issue a login captcha challenge: { id, svg }.
    The answer never leaves the server; submit it as captcha_answer
    alongside captcha_id when calling /api/v1/auth/jwt/create/.
    """
    challenge = generate_captcha()
    return success_response(
        {'id': challenge['id'], 'svg': challenge['svg']},
        message='CAPTCHA generated.',
    )
