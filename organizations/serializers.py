from rest_framework import serializers
from .models import Organization, Team


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = [
            "id", "name", "logo", "timezone", "currency",
            "fiscal_year_start_month", "is_active", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class TeamSerializer(serializers.ModelSerializer):
    manager_name = serializers.CharField(source="manager.get_full_name", read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = [
            "id", "organization", "name", "manager", "manager_name",
            "member_count", "created_at",
        ]
        read_only_fields = ["id", "organization", "created_at"]

    def get_member_count(self, obj):
        return obj.members.count()