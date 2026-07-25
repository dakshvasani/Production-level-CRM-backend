from django.contrib.auth.models import AbstractUser
from django.db import models
from simple_history.models import HistoricalRecords


def avatar_upload_path(instance, filename):
    return f"avatars/{instance.id}/{filename}"


class User(AbstractUser):
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to=avatar_upload_path, blank=True, null=True)
    is_active_employee = models.BooleanField(default=True)

    history = HistoricalRecords()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return self.get_full_name() or self.username