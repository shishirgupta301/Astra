# Custom exception classes + global DRF exception handler.
#
# Raise AppException subclasses anywhere in views/serializers/services:
#   raise NotFound('User profile not found.')
# The handler converts every failure (DRF, Django, or unhandled) into the
# standard error envelope defined in common.responses.
import logging

from django.conf import settings
from rest_framework import status
from rest_framework.views import exception_handler as drf_exception_handler

from .responses import error_response

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base class for all application-raised API errors."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'An unexpected application error occurred.'
    default_code = 'app_error'

    def __init__(self, message=None, *, code=None, errors=None, status_code=None):
        self.message = message or self.default_message
        self.code = code or self.default_code
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code
        super().__init__(self.message)


class BadRequest(AppException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'Invalid request.'
    default_code = 'bad_request'


class AuthenticationFailed(AppException):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_message = 'Authentication credentials were invalid or missing.'
    default_code = 'authentication_failed'


class Forbidden(AppException):
    status_code = status.HTTP_403_FORBIDDEN
    default_message = 'You do not have permission to perform this action.'
    default_code = 'forbidden'


class NotFound(AppException):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = 'The requested resource was not found.'
    default_code = 'not_found'


class Conflict(AppException):
    status_code = status.HTTP_409_CONFLICT
    default_message = 'The request conflicts with the current state of the resource.'
    default_code = 'conflict'


class ServiceUnavailable(AppException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_message = 'Service temporarily unavailable. Please try again later.'
    default_code = 'service_unavailable'


# Fallback messages when the exception payload has no usable "detail".
_STATUS_MESSAGES = {
    status.HTTP_400_BAD_REQUEST: 'Validation failed.',
    status.HTTP_401_UNAUTHORIZED: 'Authentication required.',
    status.HTTP_403_FORBIDDEN: 'Permission denied.',
    status.HTTP_404_NOT_FOUND: 'Not found.',
    status.HTTP_405_METHOD_NOT_ALLOWED: 'Method not allowed.',
    status.HTTP_406_NOT_ACCEPTABLE: 'Not acceptable.',
    status.HTTP_409_CONFLICT: 'Conflict.',
    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: 'Unsupported media type.',
    status.HTTP_429_TOO_MANY_REQUESTS: 'Too many requests.',
    status.HTTP_500_INTERNAL_SERVER_ERROR: 'Internal server error.',
}


def _message_from_data(data):
    """Pull a human-readable message out of a DRF error payload."""
    if isinstance(data, dict):
        detail = data.get('detail')
        if isinstance(detail, str):
            return detail
    elif isinstance(data, list) and data and isinstance(data[0], str):
        return data[0]
    return None


def custom_exception_handler(exc, context):
    """
    Global exception handler — formats every API failure into the standard
    envelope:

        { "success": false, "message": "...", "data": null, "errors": {...} }
    """
    # 1) Application exceptions raised explicitly in our code.
    if isinstance(exc, AppException):
        logger.warning('AppException [%s]: %s', exc.code, exc.message)
        return error_response(
            message=exc.message,
            errors=exc.errors,
            status_code=exc.status_code,
        )

    # 2) DRF-handled exceptions (validation, auth, throttling, Http404,
    #    PermissionDenied, ...) — re-wrap into the envelope.
    response = drf_exception_handler(exc, context)
    if response is not None:
        errors = response.data
        message = (
            _message_from_data(errors)
            or _STATUS_MESSAGES.get(response.status_code, 'Request failed.')
        )
        if response.status_code >= 500:
            logger.error('API error %s: %s | %s', response.status_code, message, errors)
        else:
            logger.info('API rejection %s: %s', response.status_code, message)
        return error_response(
            message=message,
            errors=errors,
            status_code=response.status_code,
        )

    # 3) Anything else — an unhandled server error.
    logger.exception('Unhandled exception in API view')
    if settings.DEBUG:
        return error_response(
            message='Internal server error.',
            errors={'exception': repr(exc)},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    return error_response(
        message='Internal server error.',
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
