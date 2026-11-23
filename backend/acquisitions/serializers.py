from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.roles import ADMIN, OFFICER, get_role

from .models import AcquisitionCase, Document, StatusHistory
from .validators import validate_upload

User = get_user_model()
REMARKS_REQUIRED = {AcquisitionCase.Status.REJECTED, AcquisitionCase.Status.DOCUMENTS_REQUIRED}


class DocumentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.username", read_only=True)
    download_url = serializers.SerializerMethodField()
    file = serializers.FileField(write_only=True)

    class Meta:
        model = Document
        fields = ["id", "case", "document_type", "file", "original_name", "verification_status", "uploaded_by",
                  "uploaded_by_name", "review_remarks", "created_at", "download_url"]
        read_only_fields = ["case", "original_name", "verification_status", "uploaded_by", "review_remarks", "created_at"]

    def get_download_url(self, doc):
        return f"/api/documents/{doc.pk}/download/"

    def validate_file(self, value):
        try:
            validate_upload(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value


class DocumentVerifySerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["verification_status", "review_remarks"]

    def validate(self, attrs):
        status = attrs.get("verification_status")
        if status == Document.VerificationStatus.REJECTED and not (attrs.get("review_remarks") or "").strip():
            raise serializers.ValidationError({"review_remarks": "Remarks are required when rejecting a document."})
        return attrs


class StatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = StatusHistory
        fields = ["id", "case", "previous_status", "new_status", "remarks", "changed_by", "changed_by_name", "created_at"]

    def get_changed_by_name(self, h):
        return h.changed_by.get_full_name() or h.changed_by.get_username()


class CaseSerializer(serializers.ModelSerializer):
    """Read serializer used for lists and details."""

    project_code = serializers.CharField(source="project.project_code", read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True)
    parcel_code = serializers.CharField(source="parcel.parcel_code", read_only=True)
    survey_number = serializers.CharField(source="parcel.survey_number", read_only=True)
    village = serializers.CharField(source="parcel.village", read_only=True)
    owner_name = serializers.CharField(source="parcel.owner_name", read_only=True)
    area_acres = serializers.DecimalField(source="parcel.area_acres", max_digits=12, decimal_places=4, read_only=True)
    land_type = serializers.CharField(source="parcel.land_type", read_only=True)
    district = serializers.IntegerField(source="project.district_id", read_only=True)
    district_name = serializers.CharField(source="project.district.name", read_only=True)
    district_code = serializers.CharField(source="project.district.code", read_only=True)
    assigned_officer_name = serializers.SerializerMethodField()
    parcel_geometry = serializers.JSONField(source="parcel.geometry", read_only=True)

    class Meta:
        model = AcquisitionCase
        fields = [
            "id", "project", "project_code", "project_name", "parcel", "parcel_code", "survey_number", "village",
            "owner_name", "area_acres", "land_type", "district", "district_name", "district_code", "status",
            "proposed_compensation", "assigned_officer", "assigned_officer_name", "review_remarks", "created_by",
            "created_at", "updated_at", "parcel_geometry",
        ]

    def get_assigned_officer_name(self, case):
        o = case.assigned_officer
        return (o.get_full_name() or o.get_username()) if o else None


class CaseDetailSerializer(CaseSerializer):
    documents = DocumentSerializer(many=True, read_only=True)

    class Meta(CaseSerializer.Meta):
        fields = CaseSerializer.Meta.fields + ["documents"]


class CaseUpdateSerializer(serializers.Serializer):
    """Input for PATCH /api/cases/<id>/ (officers and administrators)."""

    status = serializers.ChoiceField(choices=AcquisitionCase.Status.choices, required=False)
    remarks = serializers.CharField(required=False, allow_blank=True)
    proposed_compensation = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True, min_value=0
    )
    assigned_officer = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False, allow_null=True)

    def validate_assigned_officer(self, user):
        if user is not None:
            role = get_role(user)
            district = self.instance.project.district
            ok = role == ADMIN or (role == OFFICER and getattr(user.profile, "district_id", None) == district.id)
            if not ok:
                raise serializers.ValidationError("Assigned officer must be an administrator or an officer of this district.")
        return user

    def validate(self, attrs):
        status = attrs.get("status")
        if status in REMARKS_REQUIRED and status != self.instance.status and not (attrs.get("remarks") or "").strip():
            raise serializers.ValidationError({"remarks": "Remarks are required for this status."})
        return attrs
