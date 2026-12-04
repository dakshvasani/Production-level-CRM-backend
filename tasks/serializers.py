from rest_framework import serializers

from accounts.scoping import assignable_users_for
from .access import can_edit_task_details
from .models import Task


class TaskSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    can_edit_details = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id", "title", "description", "due_date", "reminder_at",
            "priority", "status", "assigned_to", "assigned_to_name",
            "created_by", "created_by_name", "can_edit_details",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def get_assigned_to_name(self, obj) -> str | None:
        if not obj.assigned_to:
            return None
        return obj.assigned_to.get_full_name() or obj.assigned_to.username

    def get_created_by_name(self, obj) -> str | None:
        if not obj.created_by:
            return None
        return obj.created_by.get_full_name() or obj.created_by.username

    def get_can_edit_details(self, obj) -> bool:
        request = self.context.get("request")
        return bool(request and can_edit_task_details(request.user, obj))

    def validate_assigned_to(self, value):
        if value is None:
            return value
        # Leaving the current assignee in place is always fine.
        if self.instance and self.instance.assigned_to_id == value.pk:
            return value
        request = self.context.get("request")
        if request and not assignable_users_for(request.user).filter(pk=value.pk).exists():
            raise serializers.ValidationError("You cannot assign tasks to this user.")
        return value