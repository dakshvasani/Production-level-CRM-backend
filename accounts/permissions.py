from rest_framework.permissions import BasePermission
from .models import Role


class IsAdminOrSuperAdmin(BasePermission):
    """Full access — used for user management CRUD."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (Role.SUPER_ADMIN, Role.ADMIN)
        )


class IsManagerOrAbove(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (Role.SUPER_ADMIN, Role.ADMIN, Role.MANAGER)
        )


class IsSelfOrAdmin(BasePermission):
    """Object-level: users can view/edit themselves; admins can act on anyone."""

    def has_object_permission(self, request, view, obj):
        if request.user.role in (Role.SUPER_ADMIN, Role.ADMIN):
            return True
        return obj.id == request.user.id