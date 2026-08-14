from django.conf import settings
from django.db import models

from nucleo.managers import CampusScopedQuerySet
from nucleo.models import TimeStampedModel


class Servidor(TimeStampedModel):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="servidor",
        null=True,
        blank=True,
    )
    siape = models.CharField(max_length=20, unique=True, db_index=True)
    campus = models.ForeignKey("nucleo.Campus", on_delete=models.PROTECT, related_name="lotacoes")
    setor = models.ForeignKey(
        "nucleo.Setor",
        on_delete=models.PROTECT,
        related_name="lotacoes_servidor",
        null=True,
        blank=True,
    )
    ativo = models.BooleanField(default=True)

    objects = CampusScopedQuerySet.as_manager()

    class Meta:
        ordering = ["siape"]

    def __str__(self) -> str:
        return self.siape
