# Request-ID middleware + logging filter.
#
# - Accepts an incoming X-Request-ID header or generates a UUID per request.
# - Exposes it as request.request_id and echoes it on the response.
# - RequestIDFilter injects it into every log record so errors can be traced
#   across log lines (and correlated with the client's response header).
import logging
import uuid
from contextvars import ContextVar

REQUEST_ID_HEADER = 'X-Request-ID'

request_id_var = ContextVar('request_id', default=None)


class RequestIDMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex
        token = request_id_var.set(request_id)
        request.request_id = request_id
        try:
            response = self.get_response(request)
        finally:
            request_id_var.reset(token)
        response[REQUEST_ID_HEADER] = request_id
        return response


class RequestIDFilter(logging.Filter):
    """Logging filter that adds the current request_id to every record."""

    def filter(self, record):
        record.request_id = request_id_var.get() or '-'
        return True
