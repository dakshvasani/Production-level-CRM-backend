from django.contrib.auth.models import AbstractUser
from django.db import models
from simple_history.models import HistoricalRecords


def avatar_upload_path(instance, filename):
    return f"avatars/{instance.id}/{filename}"


class Role(models.TextChoices):
    SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
    ADMIN = "ADMIN", "Admin"
    MANAGER = "MANAGER", "Manager"
    SALES_EXECUTIVE = "SALES_EXECUTIVE", "Sales Executive"
    SUPPORT = "SUPPORT", "Support"


class User(AbstractUser):
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to=avatar_upload_path, blank=True, null=True)
    is_active_employee = models.BooleanField(default=True)

    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.SALES_EXECUTIVE
    )
    manager = models.ForeignKey(
        "self", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="team_members",
    )

    organization = models.ForeignKey(
        "organizations.Organization", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="employees",
    )
    team = models.ForeignKey(
        "organizations.Team", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="members",
    )

    history = HistoricalRecords()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return self.get_full_name() or self.username