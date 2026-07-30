from datetime import timedelta
from django.utils import timezone
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from organizations.mixins import OrganizationScopedQuerySetMixin
from accounts.models import Role
from .models import Task
from .serializers import TaskSerializer


class TaskViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Task.objects.select_related("assigned_to").all()
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status", "priority", "assigned_to", "due_date"]
    search_fields = ["title", "description"]
    ordering_fields = ["due_date", "priority", "created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role in (Role.SUPER_ADMIN, Role.ADMIN):
            return queryset
        if user.role == Role.MANAGER:
            return queryset.filter(assigned_to__manager=user) | queryset.filter(assigned_to=user)
        return queryset.filter(assigned_to=user)

    def perform_create(self, serializer):
        serializer.save(
            organization=self.request.user.organization,
            created_by=self.request.user,
            assigned_to=serializer.validated_data.get("assigned_to") or self.request.user,
        )

    @action(detail=False, methods=["get"])
    def upcoming(self, request):
        """Tasks due today through the next 7 days, plus anything overdue."""
        today = timezone.localdate()
        week_out = today + timedelta(days=7)
        queryset = self.filter_queryset(self.get_queryset()).exclude(status="DONE")
        upcoming_tasks = queryset.filter(due_date__lte=week_out)
        return Response(TaskSerializer(upcoming_tasks, many=True).data)