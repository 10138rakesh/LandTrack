from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

code_validator = RegexValidator(r"^[A-Z0-9-]+$", "Use only capital letters, digits and hyphens.")


class District(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, unique=True, validators=[code_validator])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

    def save(self, *args, **kwargs):
        self.code = (self.code or "").upper()
        super().save(*args, **kwargs)


def district_q(value, prefix=""):
    """Q object matching a district given by numeric id or by code (used by `?district=`)."""
    value = str(value).strip()
    q = Q(**{f"{prefix}code__iexact": value})
    if value.isdigit():
        q |= Q(**{f"{prefix}id": int(value)})
    return q
