from django.urls import path, re_path

from . import views

app_name = "portal"

urlpatterns = [
    path("login/", views.PortalLoginView.as_view(), name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register, name="register"),
    path("", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("parcels/", views.parcel_list, name="parcel_list"),
    path("parcels/new/", views.parcel_create, name="parcel_create"),
    path("parcels/<int:parcel_id>/", views.parcel_detail, name="parcel_detail"),
    path("parcels/<int:parcel_id>/edit/", views.parcel_edit, name="parcel_edit"),
    path("parcels/<int:parcel_id>/delete/", views.parcel_delete, name="parcel_delete"),
    path("cases/", views.case_list, name="case_list"),
    path("cases/<int:case_id>/", views.case_detail, name="case_detail"),
    path("documents/<int:document_id>/verify/", views.document_verify, name="document_verify"),
    path("documents/<int:document_id>/download/", views.document_download, name="document_download"),
    # Regular-expression route with a named group (spec 6.1)
    re_path(r"^reports/district/(?P<district_code>[A-Z0-9-]+)/$", views.district_report, name="district_report"),
]
