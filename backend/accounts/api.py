from rest_framework import status
from rest_framework.permissions import AllowAny, BasePermission, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.views import APIView

from .roles import ADMIN, get_role, is_staff_role
from .serializers import MeSerializer, RegisterSerializer


class MeView(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user).data)


class RegisterView(APIView):
    """Self-service citizen account creation (demo)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(MeSerializer(user).data, status=status.HTTP_201_CREATED)


class HasRole(BasePermission):
    """Authenticated user who belongs to one of the LandTrack role groups."""

    message = "Your account has no LandTrack role assigned."

    def has_permission(self, request, view):
        return get_role(request.user) is not None


class StaffWritePermission(HasRole):
    """Any role may read; only Administrators and District Officers may write."""

    message = "Only administrators and district officers can modify this resource."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in SAFE_METHODS or is_staff_role(request.user)


class AdminWritePermission(HasRole):
    message = "Only administrators can modify this resource."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in SAFE_METHODS or get_role(request.user) == ADMIN


class StaffOnlyPermission(HasRole):
    message = "Only administrators and district officers can access this resource."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and is_staff_role(request.user)
