from django.db.models import Count, ProtectedError, Q, Sum
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.api import StaffWritePermission
from accounts.scoping import scope_cases, scope_projects
from acquisitions.serializers import CaseSerializer
from districts.models import district_q

from .models import AcquisitionProject
from .serializers import ProjectSerializer, SelectParcelsSerializer
from .services import select_parcels


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [StaffWritePermission]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = AcquisitionProject.objects.select_related("district").annotate(
            parcel_count=Count("cases", distinct=True), total_area=Sum("cases__parcel__area_acres")
        )
        # Scope on a separate subquery so the citizen join does not distort the annotations.
        visible = scope_projects(self.request.user, AcquisitionProject.objects.all())
        qs = qs.filter(pk__in=visible.values("pk"))
        params = self.request.query_params
        if params.get("district"):
            qs = qs.filter(district_q(params["district"], prefix="district__"))
        if params.get("status"):
            qs = qs.filter(status=params["status"].upper())
        search = (params.get("search") or "").strip()
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(project_code__icontains=search))
        return qs.order_by("-created_at", "-id")

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({"detail": "Project has acquisition cases and cannot be deleted. Mark it completed instead."})

    @action(detail=True, methods=["post"], url_path="select-parcels")
    def select_parcels(self, request, pk=None):
        project = self.get_object()
        serializer = SelectParcelsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = select_parcels(project, serializer.validated_data["parcel_ids"], request.user)
        return Response(result, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="cases")
    def cases(self, request, pk=None):
        project = self.get_object()
        qs = scope_cases(request.user, project.cases.select_related("project__district", "parcel", "assigned_officer"))
        page = self.paginate_queryset(qs)
        data = CaseSerializer(page if page is not None else qs, many=True, context={"request": request}).data
        return self.get_paginated_response(data) if page is not None else Response(data)
