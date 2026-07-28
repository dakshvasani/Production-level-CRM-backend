from django.db.models.signals import post_save
from django.dispatch import receiver
from organizations.models import Organization
from .models import Stage

DEFAULT_STAGES = [
    ("New Lead", 1, False, False),
    ("Qualified", 2, False, False),
    ("Proposal", 3, False, False),
    ("Negotiation", 4, False, False),
    ("Won", 5, True, False),
    ("Lost", 6, False, True),
]


@receiver(post_save, sender=Organization)
def create_default_stages(sender, instance, created, **kwargs):
    if created and not instance.stages.exists():
        for name, order, is_won, is_lost in DEFAULT_STAGES:
            Stage.objects.create(
                organization=instance, name=name, order=order,
                is_won=is_won, is_lost=is_lost,
            )