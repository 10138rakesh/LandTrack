import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from .validators import validate_polygon


class LandParcel(models.Model):
    class LandType(models.TextChoices):
        AGRICULTURAL = "AGRICULTURAL", "Agricultural"
        RESIDENTIAL = "RESIDENTIAL", "Residential"
        COMMERCIAL = "COMMERCIAL", "Commercial"
        OTHER = "OTHER", "Other"

    class VerificationStatus(models.TextChoices):
        UNVERIFIED = "UNVERIFIED", "Unverified"
        VERIFIED = "VERIFIED", "Verified"
        DISPUTED = "DISPUTED", "Disputed"

    parcel_code = models.CharField(max_length=40, unique=True, blank=True)
    survey_number = models.CharField(max_length=50)
    district = models.ForeignKey("districts.District", on_delete=models.PROTECT, related_name="parcels")
    village = models.CharField(max_length=120)
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="owned_parcels"
    )
    owner_name = models.CharField(max_length=150)
    owner_contact = models.CharField(max_length=150, blank=True)
    area_acres = models.DecimalField(
        max_digits=12, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"), "Area must be positive.")]
    )
    land_type = models.CharField(max_length=20, choices=LandType.choices, default=LandType.AGRICULTURAL)
    geometry = models.JSONField(validators=[validate_polygon])
    verification_status = models.CharField(
        max_length=20, choices=VerificationStatus.choices, default=VerificationStatus.UNVERIFIED
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_parcels")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["parcel_code"]
        constraints = [
            models.UniqueConstraint(
                fields=["district", "survey_number"],
                name="unique_survey_number_per_district",
                violation_error_message="A parcel with this survey number already exists in this district.",
            )
        ]

    def __str__(self):
        return f"{self.parcel_code} (Survey {self.survey_number})"

    def save(self, *args, **kwargs):
        needs_code = not self.parcel_code
        if needs_code:
            self.parcel_code = f"TMP-{uuid.uuid4().hex[:24]}"
        super().save(*args, **kwargs)
        if needs_code:
            self.parcel_code = f"{self.district.code}-{self.pk:05d}"
            type(self).objects.filter(pk=self.pk).update(parcel_code=self.parcel_code)

    @property
    def latest_case(self):
        cases = sorted(self.cases.all(), key=lambda c: (c.created_at, c.pk))
        return cases[-1] if cases else None
