from rest_framework import serializers
from .models import Lead, LeadSource


class LeadSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadSource
        fields = ["id", "name"]


class LeadSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.get_full_name", read_only=True)
    source_name = serializers.CharField(source="source.name", read_only=True)

    class Meta:
        model = Lead
        fields = [
            "id", "name", "email", "phone", "company_name",
            "source", "source_name", "status", "score",
            "owner", "owner_name", "notes", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_score(self, value):
        if not (0 <= value <= 100):
            raise serializers.ValidationError("Score must be between 0 and 100.")
        return value

    def validate(self, attrs):
        email = attrs.get("email")
        phone = attrs.get("phone")
        if email or phone:
            qs = Lead.objects.all()
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if email and qs.filter(email__iexact=email).exists():
                raise serializers.ValidationError(
                    {"email": "A lead with this email already exists (possible duplicate)."}
                )
            if phone and qs.filter(phone=phone).exists():
                raise serializers.ValidationError(
                    {"phone": "A lead with this phone number already exists (possible duplicate)."}
                )
        return attrs