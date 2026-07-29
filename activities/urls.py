from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import ActivityViewSet, NoteViewSet, AttachmentViewSet, TimelineView

router = DefaultRouter()
router.register("activities", ActivityViewSet, basename="activity")
router.register("notes", NoteViewSet, basename="note")
router.register("attachments", AttachmentViewSet, basename="attachment")

urlpatterns = [
    path("timeline/", TimelineView.as_view(), name="timeline"),
    path("", include(router.urls)),
]