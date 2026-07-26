from rest_framework.permissions import BasePermission
from accounts.models import Role


class IsOrgAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (Role.SUPER_ADMIN, Role.ADMIN)
        )

    def has_object_permission(self, request, view, obj):
        organization = getattr(obj, "organization", obj)  # Organization itself has no .organization
        return organization == request.user.organization