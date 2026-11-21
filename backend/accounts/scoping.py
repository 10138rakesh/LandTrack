"""Record-level access rules shared by the REST API and the template portal.

* Administrator   -> everything
* District Officer-> records of the assigned district
* Citizen         -> parcels they own/created and cases/documents on those parcels
"""
from django.db.models import Q

from .roles import ADMIN, CITIZEN, OFFICER, get_district, get_role


def scope_parcels(user, qs):
    role = get_role(user)
    if role == ADMIN:
        return qs
    if role == OFFICER:
        district = get_district(user)
        return qs.filter(district=district) if district else qs.none()
    if role == CITIZEN:
        return qs.filter(Q(owner_user=user) | Q(created_by=user))
    return qs.none()


def scope_projects(user, qs):
    role = get_role(user)
    if role == ADMIN:
        return qs
    if role == OFFICER:
        district = get_district(user)
        return qs.filter(district=district) if district else qs.none()
    if role == CITIZEN:
        return qs.filter(cases__parcel__owner_user=user).distinct()
    return qs.none()


def scope_cases(user, qs, prefix=""):
    """`prefix` lets the same rule apply to Document/StatusHistory (prefix='case__')."""
    role = get_role(user)
    if role == ADMIN:
        return qs
    if role == OFFICER:
        district = get_district(user)
        return qs.filter(**{f"{prefix}project__district": district}) if district else qs.none()
    if role == CITIZEN:
        return qs.filter(**{f"{prefix}parcel__owner_user": user})
    return qs.none()
