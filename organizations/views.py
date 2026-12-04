from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.models import User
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

    def _find_member(self, team, user_id):
        try:
            return User.objects.get(id=user_id, organization=team.organization)
        except (User.DoesNotExist, ValueError, TypeError):
            raise ValidationError({"detail": "That user was not found in this organization."})

    @action(detail=True, methods=["post"])
    def add_member(self, request, pk=None):
        team = self.get_object()
        member = self._find_member(team, request.data.get("user_id"))
        member.team = team
        # The team's manager manages its members. This Manager link is what
        # lets a Manager see their people's customers, leads, deals and tasks.
        if team.manager_id and member.pk != team.manager_id:
            member.manager = team.manager
        member.save()
        return Response(TeamSerializer(team, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def remove_member(self, request, pk=None):
        team = self.get_object()
        member = self._find_member(team, request.data.get("user_id"))
        if member.team_id != team.pk:
            raise ValidationError({"detail": "That user is not a member of this team."})
        member.team = None
        if member.manager_id == team.manager_id:
            member.manager = None
        member.save()
        return Response(TeamSerializer(team, context={"request": request}).data)