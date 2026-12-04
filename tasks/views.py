from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from accounts.models import Role, User
from accounts.scoping import assignable_users_for
from activities.models import Note
from notifications.models import NotificationType
from notifications.signals import notify, display_name
from organizations.mixins import OrganizationScopedQuerySetMixin
from .access import can_edit_task_details
from .activity import build_task_activity
from .models import Task, TaskStatus
from .serializers import TaskSerializer


def notify_participants(task, actor, message):
    """Tell the task's creator and assignee, except the person who just acted."""
    recipient_ids = {task.created_by_id, task.assigned_to_id}
    recipient_ids.discard(None)
    recipient_ids.discard(actor.id)
    for user in User.objects.filter(
        pk__in=recipient_ids, is_active=True, organization_id=task.organization_id
    ):
        notify(task, user, message, NotificationType.SYSTEM)


class TaskViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Task.objects.select_related("assigned_to", "created_by").all()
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

    def perform_update(self, serializer):
        task = serializer.instance
        user = self.request.user

        # Status is open to everyone who can see the task. Anything else needs rights.
        detail_changes = [
            field for field, value in serializer.validated_data.items()
            if field != "status" and getattr(task, field) != value
        ]
        if detail_changes and not can_edit_task_details(user, task):
            raise PermissionDenied(
                "Only an admin, the person who assigned this task, or the assignee's "
                "manager can edit its details."
            )

        old_status = task.status
        old_assignee_id = task.assigned_to_id
        task = serializer.save()

        if task.status != old_status:
            label = TaskStatus(task.status).label
            notify_participants(task, user, f'{display_name(user)} moved "{task}" to {label}')

        if task.assigned_to_id and task.assigned_to_id != old_assignee_id and task.assigned_to_id != user.id:
            notify(task, task.assigned_to, f"{display_name(user)} assigned you a task: {task}")

    def perform_destroy(self, instance):
        if not can_edit_task_details(self.request.user, instance):
            raise PermissionDenied(
                "Only an admin, the person who assigned this task, or the assignee's "
                "manager can delete it."
            )
        instance.delete()

    @action(detail=True, methods=["get"])
    def activity(self, request, pk=None):
        """Change history and posted updates for one task."""
        task = self.get_object()  # 404 if this user may not see the task
        return Response(build_task_activity(task))

    @action(detail=True, methods=["post"])
    def comments(self, request, pk=None):
        """Post a progress update or question on a task."""
        task = self.get_object()
        content = (request.data.get("content") or "").strip()
        if not content:
            raise ValidationError({"content": "Write something before posting."})
        if len(content) > 2000:
            raise ValidationError({"content": "Keep updates under 2000 characters."})

        Note.objects.create(
            organization=task.organization,
            content_type=ContentType.objects.get_for_model(Task),
            object_id=task.pk,
            content=content,
            created_by=request.user,
        )
        preview = content if len(content) <= 80 else content[:77] + "..."
        notify_participants(
            task, request.user,
            f'{display_name(request.user)} commented on "{task}": {preview}',
        )
        return Response(build_task_activity(task), status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def upcoming(self, request):
        """Tasks due today through the next 7 days, plus anything overdue."""
        today = timezone.localdate()
        week_out = today + timedelta(days=7)
        queryset = self.filter_queryset(self.get_queryset()).exclude(status="DONE")
        upcoming_tasks = queryset.filter(due_date__lte=week_out)
        return Response(
            TaskSerializer(upcoming_tasks, many=True, context={"request": request}).data
        )

    @action(detail=False, methods=["get"])
    def assignable_users(self, request):
        """The people the current user is allowed to assign a task to."""
        users = assignable_users_for(request.user).order_by("first_name", "last_name", "username")
        return Response([
            {
                "id": u.id,
                "name": u.get_full_name() or u.username,
                "role": u.role,
                "is_self": u.id == request.user.id,
            }
            for u in users
        ])