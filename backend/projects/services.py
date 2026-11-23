from django.db import transaction
from rest_framework.exceptions import ValidationError

from accounts.scoping import scope_parcels
from acquisitions.models import AcquisitionCase
from parcels.models import LandParcel

from .models import AcquisitionProject


@transaction.atomic
def select_parcels(project, parcel_ids, user):
    """Create one AcquisitionCase per selected parcel; parcels already in the project are skipped."""
    if project.status == AcquisitionProject.Status.COMPLETED:
        raise ValidationError({"detail": "Completed projects cannot accept new parcels."})
    parcel_ids = list(dict.fromkeys(parcel_ids))
    parcels = {p.pk: p for p in scope_parcels(user, LandParcel.objects.filter(pk__in=parcel_ids))}
    missing = [pid for pid in parcel_ids if pid not in parcels]
    if missing:
        raise ValidationError({"parcel_ids": f"Unknown or inaccessible parcels: {missing}."})
    outside = [p.parcel_code for p in parcels.values() if p.district_id != project.district_id]
    if outside:
        raise ValidationError({"parcel_ids": f"Parcels outside the project's district: {', '.join(outside)}."})
    existing = set(AcquisitionCase.objects.filter(project=project, parcel_id__in=parcel_ids).values_list("parcel_id", flat=True))
    created = [AcquisitionCase.open_for(project, parcels[pid], user) for pid in parcel_ids if pid not in existing]
    return {
        "created_case_ids": [c.pk for c in created],
        "created_count": len(created),
        "skipped_parcel_ids": [pid for pid in parcel_ids if pid in existing],
    }
