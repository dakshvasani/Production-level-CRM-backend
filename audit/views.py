from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from accounts.models import Role, User
from customers.models import Customer
from leads.models import Lead
from deals.models import Deal
from tasks.models import Task
from .models import AuthEvent

HISTORY_TYPE_LABELS = {"+": "Created", "~": "Updated", "-": "Deleted"}
TRACKED_MODELS = [
    ("User", User), ("Customer", Customer), ("Lead", Lead), ("Deal", Deal), ("Task", Task),
]


class AuditLogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role not in (Role.SUPER_ADMIN, Role.ADMIN):
            return Response({"detail": "Not authorized to view audit logs."}, status=403)

        org = user.organization
        entries = []

        for label, model in TRACKED_MODELS:
            qs = model.history.filter(organization=org).order_by("-history_date")[:100]
            for record in qs:
                entries.append({
                    "type": "record_change",
                    "model": label,
                    "action": HISTORY_TYPE_LABELS.get(record.history_type, record.history_type),
                    "object_repr": str(record),
                    "changed_by": record.history_user.get_full_name() if record.history_user else "System",
                    "timestamp": record.history_date,
                })

        auth_events = AuthEvent.objects.filter(organization=org).order_by("-created_at")[:100]
        for event in auth_events:
            entries.append({
                "type": "auth_event",
                "model": "Auth",
                "action": event.get_event_type_display(),
                "object_repr": event.user.get_full_name() if event.user else "Unknown user",
                "changed_by": event.user.get_full_name() if event.user else "Unknown",
                "timestamp": event.created_at,
            })

        entries.sort(key=lambda e: e["timestamp"], reverse=True)
        return Response(entries[:200])