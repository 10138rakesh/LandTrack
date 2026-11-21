"""Error handlers: JSON for /api/ paths, custom templates for the portal."""
import logging

from django.http import JsonResponse
from django.shortcuts import render

logger = logging.getLogger("landtrack")


def _json_error(request, status, code, message):
    return JsonResponse({"error": {"code": code, "message": message, "details": None}}, status=status)


def permission_denied(request, exception=None):
    if request.path.startswith("/api/"):
        return _json_error(request, 403, "permission_denied", "You do not have permission to perform this action.")
    return render(request, "403.html", status=403)


def page_not_found(request, exception=None):
    if request.path.startswith("/api/"):
        return _json_error(request, 404, "not_found", "Not found.")
    return render(request, "404.html", status=404)


def server_error(request):
    logger.error("Server error at %s", request.path)
    if request.path.startswith("/api/"):
        return _json_error(request, 500, "server_error", "An unexpected error occurred.")
    return render(request, "500.html", status=500)
