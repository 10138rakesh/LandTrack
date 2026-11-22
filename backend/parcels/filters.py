"""Query-parameter filtering shared by the API (request.query_params) and portal (request.GET)."""
from django.db.models import Q

from districts.models import district_q


def filter_parcels(qs, params):
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(parcel_code__icontains=search)
            | Q(survey_number__icontains=search)
            | Q(owner_name__icontains=search)
            | Q(village__icontains=search)
            | Q(district__name__icontains=search)
            | Q(district__code__icontains=search)
        )
    if params.get("district"):
        qs = qs.filter(district_q(params["district"], prefix="district__"))
    if params.get("land_type"):
        qs = qs.filter(land_type=params["land_type"].upper())
    if params.get("status"):
        qs = qs.filter(verification_status=params["status"].upper())
    if params.get("village"):
        qs = qs.filter(village__icontains=params["village"])
    if params.get("survey_number"):
        qs = qs.filter(survey_number__icontains=params["survey_number"])
    if params.get("owner"):
        qs = qs.filter(owner_name__icontains=params["owner"])
    if params.get("project"):
        qs = qs.filter(cases__project_id=params["project"]) if str(params["project"]).isdigit() else qs
    return qs.distinct()
