from django.urls import include, path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.api import MeView, RegisterView
from acquisitions.api import CaseViewSet, DocumentDownloadView, DocumentVerifyView
from districts.api import DistrictViewSet
from parcels.api import ParcelViewSet
from projects.api import ProjectViewSet
from reports.api import CasesCsvView, DashboardSummaryView, DistrictSummaryView, ProjectSummaryView

router = SimpleRouter()
router.register("districts", DistrictViewSet, basename="district")
router.register("parcels", ParcelViewSet, basename="parcel")
router.register("projects", ProjectViewSet, basename="project")
router.register("cases", CaseViewSet, basename="case")

urlpatterns = [
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("documents/<int:pk>/verify/", DocumentVerifyView.as_view(), name="document-verify"),
    path("documents/<int:pk>/download/", DocumentDownloadView.as_view(), name="document-download"),
    path("dashboard/summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("reports/district-summary/", DistrictSummaryView.as_view(), name="report-district"),
    path("reports/project-summary/", ProjectSummaryView.as_view(), name="report-project"),
    path("reports/cases.csv", CasesCsvView.as_view(), name="report-cases-csv"),
    path("", include(router.urls)),
]
