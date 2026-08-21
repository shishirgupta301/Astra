# Standard API response envelope helpers.
#
# Every endpoint returns:
#   {
#     "success": true|false,
#     "message": "human-readable summary",
#     "data":    <payload or null>,
#     "errors":  <field/detail errors or null>,
#     "meta":    { ... }   # only present on paginated responses
#   }
from rest_framework import status
from rest_framework.response import Response


def success_response(data=None, message='Success', status_code=status.HTTP_200_OK, meta=None):
    """Build a standardized success response."""
    payload = {
        'success': True,
        'message': message,
        'data': data,
        'errors': None,
    }
    if meta is not None:
        payload['meta'] = meta
    return Response(payload, status=status_code)


def error_response(message='Error', errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Build a standardized error response."""
    return Response(
        {
            'success': False,
            'message': message,
            'data': None,
            'errors': errors,
        },
        status=status_code,
    )
