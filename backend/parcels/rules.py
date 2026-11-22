from accounts.roles import CITIZEN, get_role

from .models import LandParcel


def can_modify_parcel(user, parcel):
    """Record-level edit/delete rule (callers must already have scoped the queryset).

    Staff may modify any parcel they can see. Citizens may modify their own parcels
    until an officer has verified or disputed them.
    """
    if get_role(user) == CITIZEN:
        return (
            parcel.verification_status == LandParcel.VerificationStatus.UNVERIFIED
            and (parcel.owner_user_id == user.id or parcel.created_by_id == user.id)
        )
    return get_role(user) is not None
