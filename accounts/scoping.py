from django.contrib.auth import get_user_model
from django.db.models import Q

from .models import Role

User = get_user_model()


def assignable_users_for(user):
    """
    Users that `user` is allowed to assign work to:
      - Admin / Super Admin: everyone active in their organization
      - Manager: themselves and the people who report to them
      - everyone else: only themselves
    """
    own_only = User.objects.filter(pk=user.pk)
    if user.organization_id is None:
        return own_only

    in_org = User.objects.filter(organization_id=user.organization_id, is_active=True)
    if user.role in (Role.SUPER_ADMIN, Role.ADMIN):
        return in_org
    if user.role == Role.MANAGER:
        return in_org.filter(Q(pk=user.pk) | Q(manager_id=user.pk))
    return own_only