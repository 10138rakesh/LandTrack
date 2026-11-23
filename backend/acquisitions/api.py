from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.api import HasRole, StaffOnlyPermission
from accounts.roles import is_staff_role
from accounts.scoping import scope_cases

from .filters import filter_cases
from .models import AcquisitionCase, Document, StatusHistory
from .serializers import (
    CaseDetailSerializer, CaseSerializer, CaseUpdateSerializer, DocumentSerializer,
    DocumentVerifySerializer, StatusHistorySerializer,
)
from .services import after_document_upload
from .views import document_response


def case_queryset(user):
    qs = AcquisitionCase.objects.select_related(
        "project__district", "parcel__district", "assigned_officer", "created_by"
    )
    return scope_cases(user, qs)


class CaseViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet
):
    permission_classes = [HasRole]
    http_method_names = ["get", "patch", "post", "head", "options"]

    def get_queryset(self):
        qs = case_queryset(self.request.user)
        if self.action == "retrieve":
            qs = qs.prefetch_related("documents__uploaded_by")
        return filter_cases(qs, self.request.query_params)

    def get_serializer_class(self):
        return CaseDetailSerializer if self.action == "retrieve" else CaseSerializer

    def partial_update(self, request, *args, **kwargs):
        if not is_staff_role(request.user):
            raise PermissionDenied("Only officers and administrators can update cases.")
        case = self.get_object()
        serializer = CaseUpdateSerializer(case, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        remarks = (data.get("remarks") or "").strip()
        changed = []
        for field in ("proposed_compensation", "assigned_officer"):
            if field in data:
                setattr(case, field, data[field])
                changed.append(field)
        if "remarks" in data and "status" not in data:
            case.review_remarks = remarks
            changed.append("review_remarks")
        if changed:
            case.save(update_fields=changed + ["updated_at"])
        if "status" in data:
            case.change_status(data["status"], request.user, remarks)
        case = self.get_queryset().get(pk=case.pk)
        return Response(CaseDetailSerializer(case, context=self.get_serializer_context()).data)

    @action(detail=True, methods=["get", "post"], url_path="documents",
            parser_classes=[MultiPartParser, FormParser, JSONParser])
    def documents(self, request, pk=None):
        case = self.get_object()
        if request.method == "GET":
            docs = case.documents.select_related("uploaded_by")
            return Response(DocumentSerializer(docs, many=True, context={"request": request}).data)
        serializer = DocumentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        document = serializer.save(case=case, uploaded_by=request.user)
        after_document_upload(case, request.user)
        return Response(DocumentSerializer(document, context={"request": request}).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        case = self.get_object()
        rows = case.history.select_related("changed_by").order_by("created_at", "id")
        return Response(StatusHistorySerializer(rows, many=True).data)


def get_scoped_document(user, pk):
    docs = Document.objects.select_related("case__project__district", "uploaded_by")
    docs = scope_cases(user, docs, prefix="case__")
    return get_object_or_404(docs, pk=pk)


class DocumentVerifyView(APIView):
    permission_classes = [StaffOnlyPermission]

    def patch(self, request, pk):
        document = get_scoped_document(request.user, pk)
        serializer = DocumentVerifySerializer(document, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(DocumentSerializer(document, context={"request": request}).data)


class DocumentDownloadView(APIView):
    permission_classes = [HasRole]

    def get(self, request, pk):
        return document_response(get_scoped_document(request.user, pk))
