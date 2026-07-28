from rest_framework.routers import DefaultRouter
from .views import DealViewSet, StageViewSet

router = DefaultRouter()
router.register("deals", DealViewSet, basename="deal")
router.register("stages", StageViewSet, basename="stage")

urlpatterns = router.urls