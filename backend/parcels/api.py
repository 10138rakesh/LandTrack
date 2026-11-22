from django.db.models import ProtectedError
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import SAFE_METHODS

from accounts.api import HasRole
from accounts.scoping import scope_parcels

from .filters import filter_parcels
from .models import LandParcel
from .rules import can_modify_parcel
from .serializers import ParcelSerializer


class ParcelPermission(HasRole):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return can_modify_parcel(request.user, obj)


class ParcelViewSet(viewsets.ModelViewSet):
    serializer_class = ParcelSerializer
    permission_classes = [ParcelPermission]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = LandParcel.objects.select_related("district", "created_by").prefetch_related("cases")
        qs = scope_parcels(self.request.user, qs)
        return filter_parcels(qs, self.request.query_params).order_by("parcel_code")

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({"detail": "Parcel is part of an acquisition case and cannot be deleted."})
