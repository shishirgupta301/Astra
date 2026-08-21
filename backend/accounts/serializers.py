# Serializers — user registration, profile read/update, JWT response
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import UserProfile


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Registration serializer — creates new user with email as login.
    Returns user data after successful registration.
    """
    password = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'password', 'first_name', 'last_name')

    def validate_email(self, value):
        # Normalize and enforce case-insensitive uniqueness (the default
        # User model does NOT enforce unique emails).
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return email

    def validate_username(self, value):
        return value.strip()

    def validate_password(self, value):
        # create_user() does NOT run AUTH_PASSWORD_VALIDATORS — enforce them
        # here so weak/similar/common passwords are rejected at the API.
        candidate = User(
            username=self.initial_data.get('username', ''),
            email=self.initial_data.get('email', ''),
            first_name=self.initial_data.get('first_name', ''),
            last_name=self.initial_data.get('last_name', ''),
        )
        try:
            validate_password(value, user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
        )


class UserProfileSerializer(serializers.ModelSerializer):
    """Nested profile serializer for read operations."""
    class Meta:
        model = UserProfile
        fields = ('telegram_chat_id', 'phone_number')


class UserSerializer(serializers.ModelSerializer):
    """
    User profile serializer — includes nested UserProfile data.
    Used for GET /api/auth/profile/.
    """
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'first_name', 'last_name', 'profile')
        read_only_fields = ('id', 'email', 'username')


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Update serializer for PUT /api/auth/profile/ — validates user fields
    and nested profile fields before saving.
    """
    telegram_chat_id = serializers.CharField(
        source='profile.telegram_chat_id',
        required=False,
        allow_blank=True,
        max_length=50,
    )
    phone_number = serializers.CharField(
        source='profile.phone_number',
        required=False,
        allow_blank=True,
        max_length=20,
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'telegram_chat_id', 'phone_number')

    def update(self, instance, validated_data):
        profile_data = validated_data.pop('profile', {})
        instance.first_name = validated_data.get('first_name', instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.save()

        profile = instance.profile
        for attr, value in profile_data.items():
            setattr(profile, attr, value)
        profile.save()
        return instance
