"""Dashboard and report aggregations (Django ORM), used by both the API and the template portal."""
import csv

from django.db.models import Count, Sum

from accounts.scoping import scope_cases, scope_parcels, scope_projects
from acquisitions.filters import filter_cases
from acquisitions.models import AcquisitionCase, StatusHistory
from districts.models import district_q
from parcels.models import LandParcel
from projects.models import AcquisitionProject

Status = AcquisitionCase.Status
ZERO = 0


def _num(value):
    return float(value or 0)


def filtered_cases(user, params):
    qs = AcquisitionCase.objects.select_related("project__district", "parcel__district", "assigned_officer")
    return filter_cases(scope_cases(user, qs), params)


def dashboard_summary(user, params):
    cases = filtered_cases(user, params)

    parcels = scope_parcels(user, LandParcel.objects.all())
    projects = scope_projects(user, AcquisitionProject.objects.all())
    if params.get("district"):
        parcels = parcels.filter(district_q(params["district"], prefix="district__"))
        projects = projects.filter(district_q(params["district"], prefix="district__"))
    if params.get("project"):
        pid = str(params["project"])
        projects = projects.filter(pk=pid) if pid.isdigit() else projects.filter(project_code__iexact=pid)
        parcels = parcels.filter(cases__project__in=projects).distinct()

    totals = cases.exclude(status=Status.REJECTED).aggregate(area=Sum("parcel__area_acres"))
    by_status_raw = dict(cases.values_list("status").annotate(n=Count("id")).order_by())
    by_status = [{"status": s, "label": label, "count": by_status_raw.get(s, 0)} for s, label in Status.choices]

    district_rows = {}
    for r in parcels.values("district__id", "district__code", "district__name").annotate(
        parcels=Count("id", distinct=True), parcel_area=Sum("area_acres")
    ).order_by():
        district_rows[r["district__code"]] = {
            "district_id": r["district__id"], "code": r["district__code"], "name": r["district__name"],
            "parcels": r["parcels"], "parcel_area": _num(r["parcel_area"]), "cases": 0, "acquisition_area": 0.0,
            "approved": 0, "pending": 0,
        }
    for r in cases.values("project__district__id", "project__district__code", "project__district__name").annotate(
        n=Count("id"),
        area=Sum("parcel__area_acres"),
    ).order_by():
        code = r["project__district__code"]
        row = district_rows.setdefault(code, {
            "district_id": r["project__district__id"], "code": code, "name": r["project__district__name"],
            "parcels": 0, "parcel_area": 0.0, "cases": 0, "acquisition_area": 0.0, "approved": 0, "pending": 0,
        })
        row["cases"] = r["n"]
    for r in cases.exclude(status=Status.REJECTED).values("project__district__code").annotate(area=Sum("parcel__area_acres")).order_by():
        district_rows[r["project__district__code"]]["acquisition_area"] = _num(r["area"])
    for r in cases.values("project__district__code", "status").annotate(n=Count("id")).order_by():
        row = district_rows[r["project__district__code"]]
        if r["status"] == Status.APPROVED:
            row["approved"] += r["n"]
        if r["status"] in AcquisitionCase.PENDING_STATUSES:
            row["pending"] += r["n"]

    project_rows = {}
    for r in cases.values(
        "project__id", "project__project_code", "project__name", "project__status", "project__district__code", "status"
    ).annotate(n=Count("id"), area=Sum("parcel__area_acres")).order_by():
        row = project_rows.setdefault(r["project__id"], {
            "project_id": r["project__id"], "project_code": r["project__project_code"], "name": r["project__name"],
            "project_status": r["project__status"], "district_code": r["project__district__code"],
            "total_cases": 0, "total_area": 0.0, "status_counts": {s: 0 for s, _ in Status.choices},
        })
        row["total_cases"] += r["n"]
        row["total_area"] += _num(r["area"])
        row["status_counts"][r["status"]] = r["n"]

    recent = (
        StatusHistory.objects.filter(case__in=cases.values("pk"))
        .select_related("case__parcel", "case__project", "changed_by")
        .order_by("-created_at", "-id")[:10]
    )
    return {
        "total_parcels": parcels.count(),
        "active_projects": projects.filter(status=AcquisitionProject.Status.ACTIVE).count(),
        "pending_cases": cases.filter(status__in=AcquisitionCase.PENDING_STATUSES).count(),
        "approved_cases": cases.filter(status=Status.APPROVED).count(),
        "total_cases": cases.count(),
        "total_area_under_acquisition": _num(totals["area"]),
        "status_distribution": by_status,
        "district_summary": sorted(district_rows.values(), key=lambda r: r["name"]),
        "project_summary": sorted(project_rows.values(), key=lambda r: r["project_code"]),
        "recent_activity": [
            {
                "id": h.id, "case_id": h.case_id, "parcel_code": h.case.parcel.parcel_code,
                "project_code": h.case.project.project_code, "previous_status": h.previous_status,
                "new_status": h.new_status, "changed_by": h.changed_by.get_full_name() or h.changed_by.get_username(),
                "remarks": h.remarks, "created_at": h.created_at,
            }
            for h in recent
        ],
    }


CSV_HEADER = [
    "Case ID", "Project code", "Project", "District", "Parcel code", "Survey number", "Village", "Owner",
    "Area (acres)", "Land type", "Status", "Proposed compensation", "Assigned officer", "Created",
]


def _safe(value):
    """Neutralise spreadsheet formula injection in exported text cells."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def write_cases_csv(stream, cases):
    writer = csv.writer(stream)
    writer.writerow(CSV_HEADER)
    for c in cases:
        p = c.parcel
        officer = c.assigned_officer
        writer.writerow([
            c.pk, _safe(c.project.project_code), _safe(c.project.name), _safe(c.project.district.name),
            _safe(p.parcel_code), _safe(p.survey_number), _safe(p.village), _safe(p.owner_name), p.area_acres,
            p.get_land_type_display(), c.get_status_display(), c.proposed_compensation if c.proposed_compensation is not None else "",
            _safe(officer.get_username()) if officer else "", c.created_at.strftime("%Y-%m-%d %H:%M"),
        ])
