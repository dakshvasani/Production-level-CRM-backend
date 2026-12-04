from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    target_type = serializers.SerializerMethodField()
    target_id = serializers.IntegerField(source="object_id", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id", "notification_type", "message", "is_read", "created_at",
            "target_type", "target_id",
        ]
        read_only_fields = fields

    def get_target_type(self, obj) -> str | None:
        # "task", "deal", "lead" or "customer"
        return obj.content_type.model if obj.content_type else None