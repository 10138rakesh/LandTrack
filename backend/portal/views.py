"""Server-rendered portal: session auth, Django forms, CSRF, Post/Redirect/Get, messages, cookies."""
import logging

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import ProtectedError, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.forms import CitizenRegistrationForm
from accounts.roles import ADMIN, CITIZEN, OFFICER, get_district, get_role, is_staff_role
from accounts.scoping import scope_cases, scope_parcels, scope_projects
from acquisitions.filters import filter_cases
from acquisitions.forms import CaseReviewForm, DocumentUploadForm, DocumentVerifyForm
from acquisitions.models import AcquisitionCase, Document
from acquisitions.services import after_document_upload
from acquisitions.views import document_response
from districts.models import District
from parcels.filters import filter_parcels
from parcels.forms import ParcelForm
from parcels.models import LandParcel
from parcels.rules import can_modify_parcel
from projects.models import AcquisitionProject
from reports.services import dashboard_summary, filtered_cases, write_cases_csv

logger = logging.getLogger("landtrack.portal")

DISTRICT_COOKIE = "last_district"
DISTRICT_SESSION_KEY = "last_district_filter"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30


def district_filter(request):
    """Return (district, explicit).

    An explicit ?district= is written to the session and (by the caller) to a cookie.
    Otherwise fall back to the session value, then the cookie.
    """
    if "district" in request.GET:
        value = request.GET["district"].strip().upper()
        request.session[DISTRICT_SESSION_KEY] = value
        return value, True
    value = request.session.get(DISTRICT_SESSION_KEY) or request.COOKIES.get(DISTRICT_COOKIE, "")
    return value, False


def remember_district(response, value, explicit):
    if explicit:
        if value:
            response.set_cookie(DISTRICT_COOKIE, value, max_age=COOKIE_MAX_AGE, samesite="Lax")
        else:
            response.delete_cookie(DISTRICT_COOKIE)
    return response


def paginate(request, qs, per_page=15):
    return Paginator(qs, per_page).get_page(request.GET.get("page"))


def query_without_page(request):
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()


class PortalLoginView(LoginView):
    template_name = "portal/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f"Welcome back, {form.get_user().get_username()}.")
        return super().form_valid(form)


@require_http_methods(["GET", "POST"])
def logout_view(request):
    if request.method == "POST":
        logout(request)  # flushes the session
        messages.success(request, "You have been signed out.")
        response = redirect("portal:login")
        return response
    return redirect("portal:dashboard")


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("portal:dashboard")
    form = CitizenRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your citizen account has been created.")
        return redirect("portal:dashboard")
    return render(request, "portal/register.html", {"form": form})


@login_required
def dashboard(request):
    district, explicit = district_filter(request)
    params = request.GET.copy()
    params["district"] = district
    summary = dashboard_summary(request.user, params)
    scoped_districts = District.objects.all()
    if get_role(request.user) == OFFICER:
        scoped_districts = scoped_districts.filter(pk=get_district(request.user).pk if get_district(request.user) else None)
    context = {
        "summary": summary,
        "districts": scoped_districts,
        "selected_district": district,
        "cookie_district": request.COOKIES.get(DISTRICT_COOKIE, ""),
        "visits": _count_visit(request),
    }
    response = render(request, "portal/dashboard.html", context)
    return remember_district(response, district, explicit)


def _count_visit(request):
    """Small session demo: number of dashboard views in this session."""
    request.session["dashboard_visits"] = request.session.get("dashboard_visits", 0) + 1
    return request.session["dashboard_visits"]


@login_required
def profile(request):
    return render(request, "portal/profile.html")


# ----------------------------------------------------------------------------- parcels
@login_required
def parcel_list(request):
    district, explicit = district_filter(request)
    params = request.GET.copy()
    params["district"] = district
    qs = scope_parcels(request.user, LandParcel.objects.select_related("district").prefetch_related("cases"))
    qs = filter_parcels(qs, params).order_by("parcel_code")
    context = {
        "page": paginate(request, qs),
        "districts": District.objects.all(),
        "land_types": LandParcel.LandType.choices,
        "statuses": LandParcel.VerificationStatus.choices,
        "filters": {k: params.get(k, "") for k in ("search", "district", "land_type", "status")},
        "querystring": query_without_page(request),
        "total": qs.count(),
    }
    response = render(request, "portal/parcel_list.html", context)
    return remember_district(response, district, explicit)


def _get_parcel_or_404(user, parcel_id):
    return get_object_or_404(scope_parcels(user, LandParcel.objects.select_related("district", "created_by")), pk=parcel_id)


@login_required
@require_http_methods(["GET", "POST"])
def parcel_create(request):
    if get_role(request.user) is None:
        raise PermissionDenied
    form = ParcelForm(request.POST or None, user=request.user)
    if request.method == "POST":
        if form.is_valid():
            parcel = form.save()
            messages.success(request, f"Parcel {parcel.parcel_code} was registered.")
            return redirect("portal:parcel_detail", parcel_id=parcel.pk)
        messages.error(request, "Please correct the errors below.")
    return render(request, "portal/parcel_form.html", {"form": form, "mode": "create"})


@login_required
def parcel_detail(request, parcel_id):
    parcel = _get_parcel_or_404(request.user, parcel_id)
    cases = parcel.cases.select_related("project").all()
    return render(request, "portal/parcel_detail.html", {
        "parcel": parcel, "cases": cases, "can_modify": can_modify_parcel(request.user, parcel),
    })


@login_required
@require_http_methods(["GET", "POST"])
def parcel_edit(request, parcel_id):
    parcel = _get_parcel_or_404(request.user, parcel_id)
    if not can_modify_parcel(request.user, parcel):
        raise PermissionDenied
    form = ParcelForm(request.POST or None, instance=parcel, user=request.user)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Parcel updated.")
            return redirect("portal:parcel_detail", parcel_id=parcel.pk)
        messages.error(request, "Please correct the errors below.")
    return render(request, "portal/parcel_form.html", {"form": form, "mode": "edit", "parcel": parcel})


@login_required
@require_POST
def parcel_delete(request, parcel_id):
    parcel = _get_parcel_or_404(request.user, parcel_id)
    if not can_modify_parcel(request.user, parcel):
        raise PermissionDenied
    try:
        parcel.delete()
    except ProtectedError:
        messages.error(request, "This parcel is part of an acquisition case and cannot be deleted.")
        return redirect("portal:parcel_detail", parcel_id=parcel.pk)
    messages.success(request, "Parcel deleted.")
    return redirect("portal:parcel_list")


# ------------------------------------------------------------------------------- cases
@login_required
def case_list(request):
    qs = scope_cases(
        request.user, AcquisitionCase.objects.select_related("project__district", "parcel", "assigned_officer")
    )
    qs = filter_cases(qs, request.GET)
    projects = scope_projects(request.user, AcquisitionProject.objects.all())
    context = {
        "page": paginate(request, qs),
        "projects": projects,
        "districts": District.objects.all(),
        "statuses": AcquisitionCase.Status.choices,
        "filters": {k: request.GET.get(k, "") for k in ("search", "district", "project", "status")},
        "querystring": query_without_page(request),
        "total": qs.count(),
    }
    return render(request, "portal/case_list.html", context)


def _case_context(request, case, review_form=None, upload_form=None):
    staff = is_staff_role(request.user)
    return {
        "case": case,
        "parcel": case.parcel,
        "documents": case.documents.select_related("uploaded_by"),
        "history": case.history.select_related("changed_by"),
        "review_form": review_form or (CaseReviewForm(case=case) if staff else None),
        "upload_form": upload_form or DocumentUploadForm(),
        "verify_form": DocumentVerifyForm() if staff else None,
        "is_staff_user": staff,
    }


@login_required
@require_http_methods(["GET", "POST"])
def case_detail(request, case_id):
    qs = scope_cases(request.user, AcquisitionCase.objects.select_related("project__district", "parcel__district"))
    case = get_object_or_404(qs, pk=case_id)
    review_form = upload_form = None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "review":
            if not is_staff_role(request.user):
                raise PermissionDenied
            review_form = CaseReviewForm(request.POST, case=case)
            if review_form.is_valid():
                data = review_form.cleaned_data
                if data["proposed_compensation"] != case.proposed_compensation:
                    case.proposed_compensation = data["proposed_compensation"]
                    case.save(update_fields=["proposed_compensation", "updated_at"])
                if case.assigned_officer_id is None and get_role(request.user) == OFFICER:
                    case.assigned_officer = request.user
                    case.save(update_fields=["assigned_officer", "updated_at"])
                entry = case.change_status(data["status"], request.user, (data["remarks"] or "").strip())
                messages.success(request, "Status updated." if entry else "Case details saved; status unchanged.")
                return redirect("portal:case_detail", case_id=case.pk)
            messages.error(request, "The review could not be saved. Fix the errors below.")
        elif action == "upload":
            upload_form = DocumentUploadForm(request.POST, request.FILES)
            if upload_form.is_valid():
                document = upload_form.save(commit=False)
                document.case, document.uploaded_by = case, request.user
                document.save()
                after_document_upload(case, request.user)
                messages.success(request, "Document uploaded.")
                return redirect("portal:case_detail", case_id=case.pk)
            messages.error(request, "The document was not uploaded. Fix the errors below.")
        else:
            messages.error(request, "Unknown form action.")
            return redirect("portal:case_detail", case_id=case.pk)

    return render(request, "portal/case_detail.html", _case_context(request, case, review_form, upload_form))


@login_required
@require_POST
def document_verify(request, document_id):
    if not is_staff_role(request.user):
        raise PermissionDenied
    docs = scope_cases(request.user, Document.objects.select_related("case"), prefix="case__")
    document = get_object_or_404(docs, pk=document_id)
    form = DocumentVerifyForm(request.POST, instance=document)
    if form.is_valid():
        form.save()
        messages.success(request, "Document verification updated.")
    else:
        messages.error(request, " ".join(e for errs in form.errors.values() for e in errs))
    return redirect("portal:case_detail", case_id=document.case_id)


@login_required
@require_GET
def document_download(request, document_id):
    docs = scope_cases(request.user, Document.objects.all(), prefix="case__")
    return document_response(get_object_or_404(docs, pk=document_id))


# ------------------------------------------------------------------------------ reports
@login_required
@require_GET
def district_report(request, district_code):
    if not is_staff_role(request.user):
        raise PermissionDenied
    district = get_object_or_404(District, code=district_code)
    if get_role(request.user) == OFFICER and get_district(request.user) != district:
        raise PermissionDenied
    params = request.GET.copy()
    params["district"] = district.code
    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{district.code}-cases.csv"'
        write_cases_csv(response, filtered_cases(request.user, params).order_by("id"))
        return response
    summary = dashboard_summary(request.user, params)
    response = render(request, "portal/district_report.html", {
        "district": district, "summary": summary, "filters": {"status": request.GET.get("status", "")},
        "statuses": AcquisitionCase.Status.choices,
    })
    response.set_cookie(DISTRICT_COOKIE, district.code, max_age=COOKIE_MAX_AGE, samesite="Lax")
    request.session[DISTRICT_SESSION_KEY] = district.code
    return response
