import os

from django.conf import settings
from django.core.exceptions import ValidationError


def validate_upload(file):
    """Restrict uploads to approved extensions and a maximum size."""
    ext = os.path.splitext(file.name)[1].lower().lstrip(".")
    allowed = settings.ALLOWED_UPLOAD_EXTENSIONS
    if ext not in allowed:
        raise ValidationError(f"Unsupported file type '.{ext}'. Allowed: {', '.join(allowed)}.")
    limit = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file.size > limit:
        raise ValidationError(f"File is too large. Maximum size is {settings.MAX_UPLOAD_SIZE_MB} MB.")
    return file
