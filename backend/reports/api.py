from django.http import HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.api import HasRole, StaffOnlyPermission

from .services import dashboard_summary, filtered_cases, write_cases_csv


class DashboardSummaryView(APIView):
    permission_classes = [HasRole]

    def get(self, request):
        return Response(dashboard_summary(request.user, request.query_params))


class DistrictSummaryView(APIView):
    permission_classes = [HasRole]

    def get(self, request):
        data = dashboard_summary(request.user, request.query_params)
        return Response({"results": data["district_summary"]})


class ProjectSummaryView(APIView):
    permission_classes = [HasRole]

    def get(self, request):
        data = dashboard_summary(request.user, request.query_params)
        return Response({"results": data["project_summary"]})


class CasesCsvView(APIView):
    permission_classes = [StaffOnlyPermission]

    def get(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="acquisition-cases.csv"'
        write_cases_csv(response, filtered_cases(request.user, request.query_params).order_by("id"))
        return response
