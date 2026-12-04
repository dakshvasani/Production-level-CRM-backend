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
    members = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = [
            "id", "organization", "name", "manager", "manager_name",
            "member_count", "members", "created_at",
        ]
        read_only_fields = ["id", "organization", "created_at"]

    def get_member_count(self, obj) -> int:
        return obj.members.count()

    def get_members(self, obj) -> list:
        return [
            {"id": u.id, "name": u.get_full_name() or u.username, "role": u.role}
            for u in obj.members.all()
        ]

    def validate_name(self, value):
        value = value.strip()
        request = self.context.get("request")
        organization = request.user.organization if request else None
        duplicates = Team.objects.filter(organization=organization, name__iexact=value)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError("A team with this name already exists.")
        return value