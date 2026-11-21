from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.contrib.auth.models import Group
from rest_framework import serializers

from .roles import CITIZEN, get_district, get_role

User = get_user_model()


class MeSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    district = serializers.SerializerMethodField()
    phone = serializers.CharField(source="profile.phone", read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "full_name", "role", "district", "phone"]

    def get_role(self, user):
        return get_role(user)

    def get_full_name(self, user):
        return user.get_full_name() or user.get_username()

    def get_district(self, user):
        d = get_district(user)
        return {"id": d.id, "name": d.name, "code": d.code} if d else None


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30)

    class Meta:
        model = User
        fields = ["username", "password", "email", "first_name", "last_name", "phone"]
        extra_kwargs = {"email": {"required": True}, "first_name": {"required": True}}

    def validate(self, attrs):
        candidate = User(username=attrs.get("username"), email=attrs.get("email"))
        try:
            validate_password(attrs["password"], candidate)
        except Exception as exc:  # DjangoValidationError
            raise serializers.ValidationError({"password": list(getattr(exc, "messages", [str(exc)]))})
        return attrs

    @transaction.atomic
    def create(self, validated):
        phone = validated.pop("phone", "")
        user = User.objects.create_user(**validated)
        user.profile.phone = phone
        user.profile.save()
        user.groups.add(Group.objects.get_or_create(name=CITIZEN)[0])
        return user
