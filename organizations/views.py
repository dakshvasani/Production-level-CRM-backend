from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Organization, Team
from .serializers import OrganizationSerializer, TeamSerializer
from .permissions import IsOrgAdmin
from .mixins import OrganizationScopedQuerySetMixin


class OrganizationViewSet(viewsets.ModelViewSet):
    """
    Super admins can see/manage every organization (true multi-tenant admin).
    Regular admins can only view/edit their own organization's settings.
    """
    serializer_class = OrganizationSerializer

    def get_permissions(self):
        if self.action in ("update", "partial_update", "create", "destroy"):
            return [permissions.IsAuthenticated(), IsOrgAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.role == "SUPER_ADMIN":
            return Organization.objects.all()
        return Organization.objects.filter(id=user.organization_id)


class TeamViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = TeamSerializer
    queryset = Team.objects.select_related("manager").all()

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy", "add_member", "remove_member"):
            return [permissions.IsAuthenticated(), IsOrgAdmin()]
        return [permissions.IsAuthenticated()]

    @action(detail=True, methods=["post"])
    def add_member(self, request, pk=None):
        team = self.get_object()
        user_id = request.data.get("user_id")
        from accounts.models import User
        user = User.objects.get(id=user_id, organization=team.organization)
        user.team = team
        user.save()
        return Response({"detail": "Member added."})

    @action(detail=True, methods=["post"])
    def remove_member(self, request, pk=None):
        team = self.get_object()
        user_id = request.data.get("user_id")
        from accounts.models import User
        user = User.objects.get(id=user_id, team=team)
        user.team = None
        user.save()
        return Response({"detail": "Member removed."})