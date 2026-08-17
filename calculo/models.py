from django.conf import settings
from django.db import models

from nucleo.models import TimeStampedModel


class TabelaPerCapita(TimeStampedModel):
    fundamento_legal = models.CharField(max_length=255)
    vigencia_inicio = models.DateField()
    vigencia_fim = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-vigencia_inicio"]
        verbose_name = "tabela per capita"
        verbose_name_plural = "tabelas per capita"

    def __str__(self) -> str:
        return f"{self.fundamento_legal} ({self.vigencia_inicio})"


class FaixaPerCapita(models.Model):
    tabela = models.ForeignKey(TabelaPerCapita, on_delete=models.CASCADE, related_name="faixas")
    idade_min = models.PositiveSmallIntegerField()
    idade_max = models.PositiveSmallIntegerField()
    remuneracao_min = models.DecimalField(max_digits=12, decimal_places=2)
    remuneracao_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    valor = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["remuneracao_min", "idade_min"]


class ValorFolhaImportado(TimeStampedModel):
    siape = models.CharField(max_length=20, db_index=True)
    competencia = models.DateField(help_text="Primeiro dia do mês de competência")
    remuneracao = models.DecimalField(max_digits=12, decimal_places=2)
    per_capita_recebido = models.DecimalField(max_digits=10, decimal_places=2)
    nome = models.CharField(max_length=255, blank=True)
    origem = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ("siape", "competencia")
        indexes = [models.Index(fields=["siape", "competencia"])]
        ordering = ["siape", "competencia"]

    def __str__(self) -> str:
        return f"{self.siape} {self.competencia:%Y-%m}"


class MemoriaCalculo(TimeStampedModel):
    declaracao = models.ForeignKey(
        "declaracoes.Declaracao",
        on_delete=models.CASCADE,
        related_name="memorias",
    )
    versao = models.PositiveIntegerField()
    valor_a_ressarcir = models.DecimalField(max_digits=12, decimal_places=2)
    usou_tabelado_como_recebido = models.BooleanField(default=False)
    linhas = models.JSONField(default=list)
    emitida_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="memorias_emitidas",
        null=True,
        blank=True,
    )
    tipo_parecer = models.CharField(max_length=32, blank=True)

    class Meta:
        unique_together = ("declaracao", "versao")
        ordering = ["-versao"]

    def __str__(self) -> str:
        return f"Memória {self.declaracao} v{self.versao}"

    @property
    def aprovado(self) -> bool:
        return self.valor_a_ressarcir >= 0

    @property
    def valor_a_devolver(self):
        from decimal import Decimal

        if self.valor_a_ressarcir < 0:
            return -self.valor_a_ressarcir
        return Decimal("0.00")
