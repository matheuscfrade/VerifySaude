from django.conf import settings
from django.db import models

from nucleo.models import TimeStampedModel


class LoteImportacao(TimeStampedModel):
    TIPO = (("servidores", "Servidores"), ("folha", "Folha / per capita"))

    tipo = models.CharField(max_length=16, choices=TIPO)
    arquivo_nome = models.CharField(max_length=255)
    importado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="lotes_importacao"
    )
    linhas_ok = models.PositiveIntegerField(default=0)
    linhas_erro = models.PositiveIntegerField(default=0)
    erros = models.JSONField(default=list)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self) -> str:
        return f"{self.get_tipo_display()} {self.criado_em:%d/%m/%Y %H:%M}"
