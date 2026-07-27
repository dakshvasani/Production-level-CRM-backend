from rest_framework import viewsets, permissions
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from organizations.mixins import OrganizationScopedQuerySetMixin
from accounts.models import Role
from .models import Customer, Tag
from .serializers import CustomerSerializer, TagSerializer


class CustomerViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Customer.objects.select_related("owner").prefetch_related("tags").all()
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["industry", "owner", "tags"]
    search_fields = ["company_name", "contact_person", "email", "phone", "gst"]
    ordering_fields = ["created_at", "company_name"]

    def get_queryset(self):
        # Base tenant scoping from the mixin, then role-based narrowing.
        queryset = super().get_queryset()
        user = self.request.user
        if user.role in (Role.SUPER_ADMIN, Role.ADMIN, Role.SUPPORT):
            return queryset
        if user.role == Role.MANAGER:
            return queryset.filter(owner__manager=user) | queryset.filter(owner=user)
        # SALES_EXECUTIVE — own records only
        return queryset.filter(owner=user)

    def perform_create(self, serializer):
        serializer.save(
            organization=self.request.user.organization,
            owner=serializer.validated_data.get("owner") or self.request.user,
        )


class TagViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = TagSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Tag.objects.all()