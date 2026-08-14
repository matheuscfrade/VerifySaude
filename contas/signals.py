from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from .models import Usuario


@receiver(m2m_changed, sender=Usuario.tipos.through)
def sincronizar_tipos(sender, instance, action, **kwargs):
    if action in {"post_add", "post_remove", "post_clear"}:
        instance.sincronizar_grupos()
