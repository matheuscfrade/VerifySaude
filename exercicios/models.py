from django.db import models

from nucleo.models import TimeStampedModel


class Exercicio(TimeStampedModel):
    ano = models.PositiveIntegerField(unique=True)
    aberto = models.BooleanField(default=True)
    prazo_submissao = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-ano"]
        verbose_name = "exercício"
        verbose_name_plural = "exercícios"

    def __str__(self) -> str:
        return str(self.ano)
