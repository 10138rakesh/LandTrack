from rest_framework import serializers

from .models import District


class DistrictSerializer(serializers.ModelSerializer):
    parcel_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = District
        fields = ["id", "name", "code", "created_at", "parcel_count"]
        read_only_fields = ["created_at"]

    def to_internal_value(self, data):
        if hasattr(data, "get") and isinstance(data.get("code"), str):
            data = {**data, "code": data["code"].strip().upper()} if not hasattr(data, "dict") else {**data.dict(), "code": data["code"].strip().upper()}
        return super().to_internal_value(data)

    def validate_code(self, value):
        qs = District.objects.filter(code=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A district with this code already exists.")
        return value
