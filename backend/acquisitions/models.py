import os
import uuid

from django.conf import settings
from django.db import models, transaction

from .validators import validate_upload


def document_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"documents/case_{instance.case_id}/{uuid.uuid4().hex}{ext}"


class AcquisitionCase(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        DOCUMENTS_REQUIRED = "DOCUMENTS_REQUIRED", "Documents required"
        VERIFIED = "VERIFIED", "Verified"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        COMPLETED = "COMPLETED", "Completed"

    PENDING_STATUSES = (Status.SUBMITTED, Status.UNDER_REVIEW, Status.DOCUMENTS_REQUIRED)

    project = models.ForeignKey("projects.AcquisitionProject", on_delete=models.PROTECT, related_name="cases")
    parcel = models.ForeignKey("parcels.LandParcel", on_delete=models.PROTECT, related_name="cases")
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.SUBMITTED)
    proposed_compensation = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    assigned_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_cases"
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_cases")
    review_remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "parcel"],
                name="unique_parcel_per_project",
                violation_error_message="This parcel is already part of the project.",
            )
        ]

    def __str__(self):
        return f"Case #{self.pk}: {self.parcel_id} in {self.project_id} [{self.status}]"

    @classmethod
    def open_for(cls, project, parcel, user):
        """Create the case for a selected parcel plus its initial StatusHistory row."""
        with transaction.atomic():
            case = cls.objects.create(project=project, parcel=parcel, created_by=user)
            StatusHistory.objects.create(
                case=case, previous_status=None, new_status=cls.Status.SUBMITTED,
                remarks="Parcel selected for acquisition project.", changed_by=user,
            )
        return case

    def change_status(self, new_status, user, remarks=""):
        """Update the status and record a StatusHistory row. Returns the row, or None if unchanged."""
        if new_status == self.status:
            return None
        with transaction.atomic():
            previous = self.status
            self.status = new_status
            fields = ["status", "updated_at"]
            if remarks:
                self.review_remarks = remarks
                fields.append("review_remarks")
            self.save(update_fields=fields)
            return StatusHistory.objects.create(
                case=self, previous_status=previous, new_status=new_status, remarks=remarks, changed_by=user
            )


class Document(models.Model):
    class DocumentType(models.TextChoices):
        OWNERSHIP = "OWNERSHIP_RECORD", "Ownership record"
        IDENTITY = "IDENTITY_PROOF", "Identity proof"
        OTHER = "OTHER", "Other"

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    case = models.ForeignKey(AcquisitionCase, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=30, choices=DocumentType.choices, default=DocumentType.OTHER)
    file = models.FileField(upload_to=document_upload_path, validators=[validate_upload])
    original_name = models.CharField(max_length=255, blank=True)
    verification_status = models.CharField(
        max_length=20, choices=VerificationStatus.choices, default=VerificationStatus.PENDING
    )
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="uploaded_documents")
    review_remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.get_document_type_display()} for case {self.case_id}"

    def save(self, *args, **kwargs):
        if self.file and not self.original_name:
            self.original_name = os.path.basename(getattr(self.file, "name", ""))[:255]
        super().save(*args, **kwargs)


class StatusHistory(models.Model):
    case = models.ForeignKey(AcquisitionCase, on_delete=models.CASCADE, related_name="history")
    previous_status = models.CharField(max_length=30, choices=AcquisitionCase.Status.choices, null=True, blank=True)
    new_status = models.CharField(max_length=30, choices=AcquisitionCase.Status.choices)
    remarks = models.TextField(blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="status_changes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name_plural = "status history"

    def __str__(self):
        return f"Case {self.case_id}: {self.previous_status} -> {self.new_status}"
