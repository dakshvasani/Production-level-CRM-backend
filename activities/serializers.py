from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType
from .models import Activity, Note, Attachment

TARGET_MODEL_MAP = {
    "customer": ("customers", "customer"),
    "lead": ("leads", "lead"),
    "deal": ("deals", "deal"),
}


class TargetMixin(serializers.Serializer):
    """Accepts a friendly `target_type` (customer/lead/deal) + `target_id` instead
    of raw Django content_type IDs, and resolves them into content_type/object_id."""

    target_type = serializers.ChoiceField(choices=list(TARGET_MODEL_MAP.keys()), write_only=True)
    target_id = serializers.IntegerField(write_only=True)

    def create(self, validated_data):
        target_type = validated_data.pop("target_type")
        target_id = validated_data.pop("target_id")
        app_label, model = TARGET_MODEL_MAP[target_type]
        content_type = ContentType.objects.get(app_label=app_label, model=model)
        validated_data["content_type"] = content_type
        validated_data["object_id"] = target_id
        return super().create(validated_data)


class ActivitySerializer(TargetMixin, serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.get_full_name", read_only=True)

    class Meta:
        model = Activity
        fields = [
            "id", "target_type", "target_id", "activity_type", "subject",
            "description", "due_at", "is_completed", "owner", "owner_name", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class NoteSerializer(TargetMixin, serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.get_full_name", read_only=True)
    mentioned_user_names = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = [
            "id", "target_type", "target_id", "content", "is_pinned",
            "mentioned_users", "mentioned_user_names", "created_by", "created_by_name", "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at"]

    def get_mentioned_user_names(self, obj):
        return [u.get_full_name() or u.username for u in obj.mentioned_users.all()]


class AttachmentSerializer(TargetMixin, serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.get_full_name", read_only=True)

    class Meta:
        model = Attachment
        fields = [
            "id", "target_type", "target_id", "file",
            "uploaded_by", "uploaded_by_name", "uploaded_at",
        ]
        read_only_fields = ["id", "uploaded_by", "uploaded_at"]