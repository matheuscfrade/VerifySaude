from django.conf import settings
from django.contrib.auth.models import Group
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def garantir_grupos(sender, **kwargs):
    for nome in settings.GRUPOS.values():
        Group.objects.get_or_create(name=nome)
    if sender.name in {"contas", "nucleo"}:
        from contas.tipos import garantir_tipos_padrao

        garantir_tipos_padrao()
