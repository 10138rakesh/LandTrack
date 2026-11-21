"""Role helpers. A user's role is determined by Django group membership."""
ADMIN = "Administrator"
OFFICER = "District Officer"
CITIZEN = "Citizen"
ROLES = (ADMIN, OFFICER, CITIZEN)


def get_role(user):
    if user is None or not user.is_authenticated:
        return None
    if user.is_superuser:
        return ADMIN
    names = set(user.groups.values_list("name", flat=True))
    for role in ROLES:
        if role in names:
            return role
    return None


def get_district(user):
    """The district assigned on the user's profile (or None)."""
    profile = getattr(user, "profile", None)
    return profile.district if profile else None


def is_admin(user):
    return get_role(user) == ADMIN


def is_officer(user):
    return get_role(user) == OFFICER


def is_citizen(user):
    return get_role(user) == CITIZEN


def is_staff_role(user):
    return get_role(user) in (ADMIN, OFFICER)
