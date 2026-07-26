from django.db import models
from simple_history.models import HistoricalRecords


def logo_upload_path(instance, filename):
    return f"org_logos/{instance.id}/{filename}"


class Organization(models.Model):
    name = models.CharField(max_length=255)
    logo = models.ImageField(upload_to=logo_upload_path, blank=True, null=True)
    timezone = models.CharField(max_length=64, default="UTC")
    currency = models.CharField(max_length=8, default="USD")
    fiscal_year_start_month = models.PositiveSmallIntegerField(default=1)  # 1=Jan
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    history = HistoricalRecords()

    def __str__(self):
        return self.name


class Team(models.Model):
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="teams"
    )
    name = models.CharField(max_length=255)
    manager = models.ForeignKey(
        "accounts.User", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="managed_teams",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    history = HistoricalRecords()

    class Meta:
        unique_together = ("organization", "name")

    def __str__(self):
        return f"{self.name} ({self.organization.name})"