from django.db.models import Count
from rest_framework import serializers

from accounts.roles import OFFICER, get_district, get_role

from .models import AcquisitionProject


class ProjectSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source="district.name", read_only=True)
    district_code = serializers.CharField(source="district.code", read_only=True)
    parcel_count = serializers.IntegerField(read_only=True)
    total_area = serializers.DecimalField(max_digits=14, decimal_places=4, read_only=True)
    status_counts = serializers.SerializerMethodField()

    class Meta:
        model = AcquisitionProject
        fields = [
            "id", "project_code", "name", "description", "purpose", "district", "district_name", "district_code",
            "status", "target_date", "created_by", "created_at", "updated_at", "parcel_count", "total_area",
            "status_counts",
        ]
        read_only_fields = ["created_by", "created_at", "updated_at"]

    def get_status_counts(self, project):
        rows = project.cases.values("status").annotate(n=Count("id"))
        return {r["status"]: r["n"] for r in rows}

    def validate_project_code(self, value):
        qs = AcquisitionProject.objects.filter(project_code__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A project with this reference number already exists.")
        return value

    def validate_district(self, district):
        user = self.context["request"].user
        if get_role(user) == OFFICER and district != get_district(user):
            raise serializers.ValidationError("You can only manage projects in your assigned district.")
        if self.instance and self.instance.cases.exists() and district != self.instance.district:
            raise serializers.ValidationError("District cannot change once parcels have been selected.")
        return district

    def create(self, validated):
        validated["created_by"] = self.context["request"].user
        return super().create(validated)


class SelectParcelsSerializer(serializers.Serializer):
    parcel_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), allow_empty=False)
