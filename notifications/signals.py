from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_save
from django.dispatch import receiver

from customers.models import Customer
from leads.models import Lead
from deals.models import Deal
from tasks.models import Task
from .models import Notification, NotificationType


def notify_assignment(instance, owner_field_name, label):
    owner = getattr(instance, owner_field_name, None)
    if not owner:
        return
    content_type = ContentType.objects.get_for_model(instance)
    Notification.objects.create(
        organization=instance.organization,
        recipient=owner,
        notification_type=NotificationType.ASSIGNMENT,
        message=f"You were assigned a {label}: {instance}",
        content_type=content_type,
        object_id=instance.id,
    )


@receiver(post_save, sender=Customer)
def customer_assigned(sender, instance, created, **kwargs):
    if created:
        notify_assignment(instance, "owner", "customer")


@receiver(post_save, sender=Lead)
def lead_assigned(sender, instance, created, **kwargs):
    if created:
        notify_assignment(instance, "owner", "lead")


@receiver(post_save, sender=Deal)
def deal_assigned(sender, instance, created, **kwargs):
    if created:
        notify_assignment(instance, "owner", "deal")


@receiver(post_save, sender=Task)
def task_assigned(sender, instance, created, **kwargs):
    if created:
        notify_assignment(instance, "assigned_to", "task")