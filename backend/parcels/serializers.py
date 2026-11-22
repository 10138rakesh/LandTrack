from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.roles import ADMIN, CITIZEN, OFFICER, get_district, get_role

from .models import LandParcel
from .validators import validate_polygon


class ParcelSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source="district.name", read_only=True)
    district_code = serializers.CharField(source="district.code", read_only=True)
    acquisition_status = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = LandParcel
        fields = [
            "id", "parcel_code", "survey_number", "district", "district_name", "district_code", "village",
            "owner_user", "owner_name", "owner_contact", "area_acres", "land_type", "geometry",
            "verification_status", "acquisition_status", "created_by", "created_by_name", "created_at", "updated_at",
        ]
        read_only_fields = ["parcel_code", "created_by", "created_at", "updated_at"]
        validators = []  # uniqueness is checked in validate() for a friendlier message

    def get_acquisition_status(self, parcel):
        case = parcel.latest_case
        return case.status if case else None

    def validate_geometry(self, value):
        try:
            validate_polygon(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value

    def validate_area_acres(self, value):
        if value <= 0:
            raise serializers.ValidationError("Area must be positive.")
        return value

    def validate(self, attrs):
        user = self.context["request"].user
        role = get_role(user)
        instance = self.instance
        district = attrs.get("district", instance.district if instance else None)
        survey = attrs.get("survey_number", instance.survey_number if instance else None)

        if role == OFFICER and "district" in attrs and attrs["district"] != get_district(user):
            raise serializers.ValidationError({"district": "You can only manage parcels in your assigned district."})
        if role == CITIZEN:
            # Citizens cannot self-verify or assign ownership to someone else.
            attrs.pop("verification_status", None)
            attrs.pop("owner_user", None)
        if district and survey:
            clash = LandParcel.objects.filter(district=district, survey_number=survey)
            if instance:
                clash = clash.exclude(pk=instance.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    {"survey_number": "A parcel with this survey number already exists in this district."}
                )
        return attrs

    def create(self, validated):
        user = self.context["request"].user
        if get_role(user) == CITIZEN:
            validated["owner_user"] = user
        elif get_role(user) == OFFICER and not validated.get("district"):
            validated["district"] = get_district(user)
        validated["created_by"] = user
        return super().create(validated)
