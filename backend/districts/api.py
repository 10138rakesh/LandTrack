from django.db.models import Count, ProtectedError
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from accounts.api import AdminWritePermission

from .models import District
from .serializers import DistrictSerializer


class DistrictViewSet(viewsets.ModelViewSet):
    serializer_class = DistrictSerializer
    permission_classes = [AdminWritePermission]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = District.objects.annotate(parcel_count=Count("parcels")).order_by("name")
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(name__icontains=search) | qs.filter(code__icontains=search)
        return qs

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({"detail": "District still has parcels or projects and cannot be deleted."})
