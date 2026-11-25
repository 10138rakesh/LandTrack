from accounts.roles import get_district, get_role


def landtrack(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    return {"role": get_role(user), "user_district": get_district(user)}
