"""Consistent JSON error envelope for the REST API.

Every error looks like: {"error": {"code": "...", "message": "...", "details": ...}}
`details` holds field-level validation errors for 400 responses.
"""
import logging

from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("landtrack.api")

CODES = {
    exceptions.ValidationError: ("validation_error", "Submitted data is invalid."),
    exceptions.NotAuthenticated: ("not_authenticated", "Authentication credentials were not provided."),
    exceptions.AuthenticationFailed: ("authentication_failed", "Authentication failed."),
    exceptions.PermissionDenied: ("permission_denied", "You do not have permission to perform this action."),
    exceptions.NotFound: ("not_found", "Not found."),
}


def _message(exc, default):
    detail = getattr(exc, "detail", None)
    if isinstance(detail, dict):
        detail = detail.get("detail", default)
    if isinstance(detail, list):
        detail = default
    return str(detail) if detail else default


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API error", exc_info=exc)
        return Response(
            {"error": {"code": "server_error", "message": "An unexpected error occurred.", "details": None}},
            status=500,
        )
    code, default = "error", "Request failed."
    for klass, (c, d) in CODES.items():
        if isinstance(exc, klass):
            code, default = c, d
            break
    details = response.data if isinstance(exc, exceptions.ValidationError) else None
    response.data = {"error": {"code": code, "message": _message(exc, default), "details": details}}
    return response
