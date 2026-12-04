from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import Role, User
from customers.models import Customer
from leads.models import Lead
from deals.models import Deal
from tasks.models import Task
from .models import Notification, NotificationType


def display_name(user):
    return user.get_full_name() or user.username


def notify(instance, recipient, message, notification_type=NotificationType.ASSIGNMENT):
    Notification.objects.create(
        organization=instance.organization,
        recipient=recipient,
        notification_type=notification_type,
        message=message,
        content_type=ContentType.objects.get_for_model(instance),
        object_id=instance.id,
    )


def notify_assignment(instance, owner_field_name, label):
    owner = getattr(instance, owner_field_name, None)
    if not owner:
        return
    notify(instance, owner, f"You were assigned a {label}: {instance}")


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
    if not created or not instance.assigned_to:
        return

    assignee = instance.assigned_to
    actor = instance.created_by
    delegated = actor is not None and actor.pk != assignee.pk

    if not delegated:
        notify(instance, assignee, f"You were assigned a task: {instance}")
        return

    notify(instance, assignee, f"{display_name(actor)} assigned you a task: {instance}")

    # Work was handed to somebody else: tell the people who oversee it.
    oversight_ids = set(
        User.objects.filter(
            organization_id=instance.organization_id,
            is_active=True,
            role__in=[Role.ADMIN, Role.SUPER_ADMIN],
        ).values_list("id", flat=True)
    )
    if assignee.manager_id:
        oversight_ids.add(assignee.manager_id)
    oversight_ids -= {assignee.pk, actor.pk}

    message = f"{display_name(actor)} assigned a task to {display_name(assignee)}: {instance}"
    for user in User.objects.filter(
        pk__in=oversight_ids, organization_id=instance.organization_id, is_active=True
    ):
        notify(instance, user, message, NotificationType.SYSTEM)