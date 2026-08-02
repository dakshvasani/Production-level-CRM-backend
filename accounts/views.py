from django.contrib.auth import get_user_model
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import Role
from .permissions import IsAdminOrSuperAdmin, IsSelfOrAdmin
from .serializers import (
    CustomTokenObtainPairSerializer,
    ProfileSerializer,
    ChangePasswordSerializer,
    LogoutSerializer,
    UserSerializer,
    ResetPasswordSerializer,
)

User = get_user_model()


class CustomTokenObtainPairView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            from audit.models import AuthEvent, AuthEventType
            username = request.data.get("username")
            user = User.objects.filter(username=username).first()
            if user:
                AuthEvent.objects.create(
                    organization=user.organization,
                    user=user,
                    event_type=AuthEventType.LOGIN,
                    ip_address=request.META.get("REMOTE_ADDR"),
                )
        return response


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            return Response({"detail": "Invalid or expired token."}, status=400)

        from audit.models import AuthEvent, AuthEventType
        AuthEvent.objects.create(
            organization=request.user.organization,
            user=request.user,
            event_type=AuthEventType.LOGOUT,
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        return Response(status=status.HTTP_205_RESET_CONTENT)


class ProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.save()
        return Response({"detail": "Password updated successfully."})


class UserViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for user management.
    - SUPER_ADMIN / ADMIN: see and manage everyone.
    - MANAGER: see their own team members (read-only list), can't create/delete.
    - Everyone else: sees only themselves.
    """
    serializer_class = UserSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["role", "is_active_employee", "manager"]
    search_fields = ["username", "email", "first_name", "last_name"]
    ordering_fields = ["date_joined", "first_name"]

    def get_permissions(self):
        if self.action in ("create", "destroy", "reset_password"):
            return [IsAdminOrSuperAdmin()]
        return [IsAuthenticated(), IsSelfOrAdmin()]

    def get_queryset(self):
        user = self.request.user
        if user.role in (Role.SUPER_ADMIN, Role.ADMIN):
            return User.objects.all().order_by("-date_joined")
        if user.role == Role.MANAGER:
            return User.objects.filter(manager=user).order_by("-date_joined")
        return User.objects.filter(id=user.id)

    @action(detail=True, methods=["post"])
    def reset_password(self, request, pk=None):
        target_user = self.get_object()
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_user.set_password(serializer.validated_data["new_password"])
        target_user.save()
        return Response({"detail": "Password reset successfully."})

    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        target_user = self.get_object()
        target_user.is_active_employee = not target_user.is_active_employee
        target_user.is_active = target_user.is_active_employee
        target_user.save()
        return Response(UserSerializer(target_user).data)