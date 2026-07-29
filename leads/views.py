import csv
import io
from django.http import HttpResponse
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from organizations.mixins import OrganizationScopedQuerySetMixin
from accounts.models import Role
from .models import Lead, LeadSource
from .serializers import LeadSerializer, LeadSourceSerializer


class LeadSourceViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = LeadSourceSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = LeadSource.objects.all()


class LeadViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = LeadSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Lead.objects.select_related("owner", "source").all()
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status", "source", "owner"]
    search_fields = ["name", "email", "phone", "company_name"]
    ordering_fields = ["created_at", "score", "name"]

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

    def perform_update(self, serializer):
        old_status = self.get_object().status
        instance = serializer.save()
        if instance.status != old_status:
            from django.contrib.contenttypes.models import ContentType
            from activities.models import Activity, ActivityType
            Activity.objects.create(
                organization=instance.organization,
                content_type=ContentType.objects.get(app_label="leads", model="lead"),
                object_id=instance.id,
                activity_type=ActivityType.SYSTEM,
                subject=f"Status changed to {instance.status}",
                owner=self.request.user,
            )

    @action(detail=False, methods=["get"])
    def export_csv(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="leads_export.csv"'
        writer = csv.writer(response)
        writer.writerow(["name", "email", "phone", "company_name", "source", "status", "score", "owner"])
        for lead in queryset:
            writer.writerow([
                lead.name, lead.email, lead.phone, lead.company_name,
                lead.source.name if lead.source else "", lead.status, lead.score,
                lead.owner.username if lead.owner else "",
            ])
        return response

    @action(detail=False, methods=["post"], parser_classes=[MultiPartParser])
    def import_csv(self, request):
        file = request.FILES.get("file")
        if not file:
            return Response({"detail": "No file uploaded."}, status=status.HTTP_400_BAD_REQUEST)

        decoded = io.StringIO(file.read().decode("utf-8"))
        reader = csv.DictReader(decoded)

        created, skipped_duplicates, errors = 0, 0, []

        for row_num, row in enumerate(reader, start=2):
            email = row.get("email", "").strip()
            phone = row.get("phone", "").strip()

            duplicate = False
            if email and Lead.objects.filter(email__iexact=email).exists():
                duplicate = True
            if phone and Lead.objects.filter(phone=phone).exists():
                duplicate = True

            if duplicate:
                skipped_duplicates += 1
                continue

            source_name = row.get("source", "").strip()
            source = None
            if source_name:
                source, _ = LeadSource.objects.get_or_create(
                    organization=request.user.organization, name=source_name
                )

            try:
                Lead.objects.create(
                    organization=request.user.organization,
                    name=row.get("name", "").strip(),
                    email=email,
                    phone=phone,
                    company_name=row.get("company_name", "").strip(),
                    source=source,
                    status=row.get("status", "NEW").strip().upper() or "NEW",
                    score=int(row.get("score") or 0),
                    owner=request.user,
                )
                created += 1
            except Exception as e:
                errors.append(f"Row {row_num}: {str(e)}")

        return Response({
            "created": created,
            "skipped_duplicates": skipped_duplicates,
            "errors": errors,
        })