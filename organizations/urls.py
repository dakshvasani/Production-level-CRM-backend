from rest_framework.routers import DefaultRouter
from .views import OrganizationViewSet, TeamViewSet

router = DefaultRouter()
router.register("organizations", OrganizationViewSet, basename="organization")
router.register("teams", TeamViewSet, basename="team")

urlpatterns = router.urls