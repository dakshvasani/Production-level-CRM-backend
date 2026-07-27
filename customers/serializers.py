from rest_framework import serializers
from .models import Customer, Tag


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name"]


class CustomerSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.get_full_name", read_only=True)
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(), many=True, required=False
    )
    tag_names = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            "id", "company_name", "contact_person", "email", "phone",
            "address", "gst", "industry", "notes", "tags", "tag_names",
            "owner", "owner_name", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_tag_names(self, obj):
        return [t.name for t in obj.tags.all()]

    def validate_email(self, value):
        if value:
            qs = Customer.objects.filter(email__iexact=value)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError(
                    "A customer with this email already exists (possible duplicate)."
                )
        return value

    def validate_gst(self, value):
        if value and len(value) not in (0, 15):
            raise serializers.ValidationError("GST number must be 15 characters.")
        return value