from django.conf import settings
from django.db import models

from nucleo.models import TimeStampedModel


class RubricaFolha(TimeStampedModel):
    REMUNERATORIA = "remuneratoria"
    PER_CAPITA = "per_capita"
    PAPEIS = (
        (REMUNERATORIA, "Remuneratória (entra na faixa da tabela)"),
        (PER_CAPITA, "Per capita recebido (rúbrica 82737)"),
    )

    codigo = models.CharField("código SIAPE", max_length=8, unique=True)
    nome = models.CharField(max_length=80)
    papel = models.CharField(max_length=16, choices=PAPEIS, default=REMUNERATORIA)
    ativo = models.BooleanField(default=True)
    oficial = models.BooleanField(
        default=False,
        help_text="Veio da lista institucional. Pode ser desativada, não apagada pelo recarregamento.",
    )

    class Meta:
        verbose_name = "rúbrica da folha"
        verbose_name_plural = "rúbricas da folha"
        ordering = ["papel", "codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} — {self.nome}"

    def save(self, *args, **kwargs):
        from .rubricas import normalizar_rubrica

        self.codigo = normalizar_rubrica(self.codigo)
        super().save(*args, **kwargs)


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
