from django.db.models import Q
from django.utils.dateparse import parse_date

from districts.models import district_q


def filter_cases(qs, params):
    """Filters: district, project, status, search, date_from, date_to (on case creation date)."""
    if params.get("district"):
        qs = qs.filter(district_q(params["district"], prefix="project__district__"))
    if params.get("project"):
        value = str(params["project"])
        qs = qs.filter(project_id=int(value)) if value.isdigit() else qs.filter(project__project_code__iexact=value)
    if params.get("status"):
        qs = qs.filter(status=params["status"].upper())
    if params.get("parcel"):
        qs = qs.filter(parcel_id=params["parcel"]) if str(params["parcel"]).isdigit() else qs
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(parcel__parcel_code__icontains=search)
            | Q(parcel__survey_number__icontains=search)
            | Q(parcel__owner_name__icontains=search)
            | Q(parcel__village__icontains=search)
            | Q(project__project_code__icontains=search)
            | Q(project__name__icontains=search)
        )
    start, end = parse_date(params.get("date_from") or ""), parse_date(params.get("date_to") or "")
    if start:
        qs = qs.filter(created_at__date__gte=start)
    if end:
        qs = qs.filter(created_at__date__lte=end)
    return qs
