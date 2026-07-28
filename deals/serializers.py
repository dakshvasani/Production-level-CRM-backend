from rest_framework import serializers
from .models import Deal, Stage


class StageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stage
        fields = ["id", "name", "order", "is_won", "is_lost"]


class DealSerializer(serializers.ModelSerializer):
    stage_name = serializers.CharField(source="stage.name", read_only=True)
    owner_name = serializers.CharField(source="owner.get_full_name", read_only=True)
    customer_name = serializers.CharField(source="customer.company_name", read_only=True)

    class Meta:
        model = Deal
        fields = [
            "id", "title", "customer", "customer_name", "stage", "stage_name",
            "value", "probability", "expected_closing", "reminder_at",
            "owner", "owner_name", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_probability(self, value):
        if not (0 <= value <= 100):
            raise serializers.ValidationError("Probability must be between 0 and 100.")
        return value