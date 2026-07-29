from django.contrib.contenttypes.models import ContentType
from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from organizations.mixins import OrganizationScopedQuerySetMixin
from .models import Activity, Note, Attachment
from .serializers import ActivitySerializer, NoteSerializer, AttachmentSerializer, TARGET_MODEL_MAP


class ActivityViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = ActivitySerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Activity.objects.select_related("owner").all()

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization, owner=self.request.user)


class NoteViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = NoteSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Note.objects.select_related("created_by").prefetch_related("mentioned_users").all()

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization, created_by=self.request.user)


class AttachmentViewSet(OrganizationScopedQuerySetMixin, viewsets.ModelViewSet):
    serializer_class = AttachmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Attachment.objects.select_related("uploaded_by").all()
    parser_classes = viewsets.ModelViewSet.parser_classes + []  # multipart handled via DRF default negotiation

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization, uploaded_by=self.request.user)


class TimelineView(APIView):
    """
    GET /api/timeline/?target_type=lead&target_id=5
    Returns a unified, chronologically sorted feed of activities + notes
    + attachments for a given Customer, Lead, or Deal.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        target_type = request.query_params.get("target_type")
        target_id = request.query_params.get("target_id")

        if target_type not in TARGET_MODEL_MAP or not target_id:
            return Response(
                {"detail": "target_type (customer/lead/deal) and target_id are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        app_label, model = TARGET_MODEL_MAP[target_type]
        content_type = ContentType.objects.get(app_label=app_label, model=model)

        activities = Activity.objects.filter(content_type=content_type, object_id=target_id)
        notes = Note.objects.filter(content_type=content_type, object_id=target_id)
        attachments = Attachment.objects.filter(content_type=content_type, object_id=target_id)

        entries = []
        for a in activities:
            entries.append({
                "type": "activity",
                "id": a.id,
                "activity_type": a.activity_type,
                "subject": a.subject,
                "description": a.description,
                "is_completed": a.is_completed,
                "owner_name": a.owner.get_full_name() if a.owner else None,
                "created_at": a.created_at,
            })
        for n in notes:
            entries.append({
                "type": "note",
                "id": n.id,
                "content": n.content,
                "is_pinned": n.is_pinned,
                "created_by_name": n.created_by.get_full_name() if n.created_by else None,
                "created_at": n.created_at,
            })
        for att in attachments:
            entries.append({
                "type": "attachment",
                "id": att.id,
                "file": att.file.url if att.file else None,
                "uploaded_by_name": att.uploaded_by.get_full_name() if att.uploaded_by else None,
                "created_at": att.uploaded_at,
            })

        entries.sort(key=lambda e: e["created_at"], reverse=True)
        return Response(entries)