from django.db.models import Sum, Count
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from organizations.mixins import OrganizationScopedQuerySetMixin
from accounts.models import Role
from .models import Deal, Stage
from .serializers import DealSerializer, StageSerializer


class StageViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = StageSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Stage.objects.all()


class DealViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = DealSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Deal.objects.select_related("stage", "owner", "customer").all()
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["stage", "owner", "customer"]
    search_fields = ["title"]
    ordering_fields = ["created_at", "value", "expected_closing"]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role in (Role.SUPER_ADMIN, Role.ADMIN):
            return queryset
        if user.role == Role.MANAGER:
            return queryset.filter(owner__manager=user) | queryset.filter(owner=user)
        return queryset.filter(owner=user)

    def perform_create(self, serializer):
        serializer.save(
            organization=self.request.user.organization,
            owner=serializer.validated_data.get("owner") or self.request.user,
        )

    @action(detail=True, methods=["patch"])
    def move_stage(self, request, pk=None):
        """Dedicated endpoint for drag-and-drop stage transitions."""
        deal = self.get_object()
        old_stage_name = deal.stage.name
        stage_id = request.data.get("stage")
        try:
            stage = Stage.objects.get(id=stage_id, organization=deal.organization)
        except Stage.DoesNotExist:
            return Response({"detail": "Invalid stage."}, status=400)
        deal.stage = stage
        if stage.is_won:
            deal.probability = 100
        elif stage.is_lost:
            deal.probability = 0
        deal.save()

        from django.contrib.contenttypes.models import ContentType
        from activities.models import Activity, ActivityType
        Activity.objects.create(
            organization=deal.organization,
            content_type=ContentType.objects.get(app_label="deals", model="deal"),
            object_id=deal.id,
            activity_type=ActivityType.SYSTEM,
            subject=f"Moved from {old_stage_name} to {stage.name}",
            owner=request.user,
        )
        return Response(DealSerializer(deal).data)

    @action(detail=False, methods=["get"])
    def pipeline_summary(self, request):
        """Used by the Kanban board header and later the dashboard funnel chart."""
        queryset = self.filter_queryset(self.get_queryset())
        summary = (
            queryset.values("stage__id", "stage__name")
            .annotate(count=Count("id"), total_value=Sum("value"))
            .order_by("stage__order")
        )
        return Response(list(summary))