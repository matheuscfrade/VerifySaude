from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from nucleo.constants import (
    ETAPAS_PAGAMENTO,
    ETAPAS_REPOSICAO,
    EXTENSOES_ANEXO,
    FORMAS_PAGAMENTO,
    TIPOS_MANIFESTACAO,
)
from nucleo.models import TimeStampedModel


def caminho_comprovante_reposicao(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return (
        f"reposicao/{instance.declaracao.exercicio.ano}/"
        f"{instance.declaracao.servidor.siape}/{uuid4().hex}.{ext}"
    )


class Reposicao(TimeStampedModel):
    declaracao = models.OneToOneField(
        "declaracoes.Declaracao",
        on_delete=models.CASCADE,
        related_name="reposicao",
    )
    etapa = models.CharField(max_length=32, choices=ETAPAS_REPOSICAO, default="pendente_notificacao")

    notificado_em = models.DateTimeField(null=True, blank=True)
    notificado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reposicoes_notificadas",
        null=True,
        blank=True,
    )
    prazo_manifestacao = models.DateField(null=True, blank=True)

    ciencia = models.BooleanField(default=False)
    tipo_manifestacao = models.CharField(max_length=16, choices=TIPOS_MANIFESTACAO, blank=True)
    texto_manifestacao = models.TextField(blank=True)
    forma_pagamento = models.CharField(max_length=32, choices=FORMAS_PAGAMENTO, blank=True)
    qtd_parcelas = models.PositiveSmallIntegerField(null=True, blank=True)
    manifestado_em = models.DateTimeField(null=True, blank=True)

    homologada_em = models.DateTimeField(null=True, blank=True)
    homologada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reposicoes_homologadas",
        null=True,
        blank=True,
    )
    observacao_decisao = models.TextField(blank=True)

    etapa_pagamento = models.CharField(
        max_length=32, choices=ETAPAS_PAGAMENTO, default="nao_iniciado"
    )
    competencia_lancamento = models.CharField(
        "competência do desconto",
        max_length=20,
        blank=True,
        help_text="Ex.: 07/2026",
    )
    pagamento_obs = models.TextField(blank=True)
    comprovante = models.FileField(
        upload_to=caminho_comprovante_reposicao,
        validators=[FileExtensionValidator(list(EXTENSOES_ANEXO))],
        blank=True,
    )
    comprovante_nome = models.CharField(max_length=255, blank=True)
    quitada_em = models.DateTimeField(null=True, blank=True)
    quitada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reposicoes_quitadas",
        null=True,
        blank=True,
    )
    sei_processo = models.CharField("processo SEI (opcional)", max_length=40, blank=True)

    class Meta:
        verbose_name = "reposição ao erário"
        verbose_name_plural = "reposições ao erário"

    def __str__(self) -> str:
        return f"Reposição {self.declaracao} ({self.etapa_efetiva()})"

    def etapa_efetiva(self) -> str:
        if (
            self.etapa == "aguardando_manifestacao"
            and self.prazo_manifestacao
            and timezone.localdate() > self.prazo_manifestacao
        ):
            return "prazo_esgotado"
        return self.etapa

    def rotulo_etapa(self) -> str:
        codigo = self.etapa_efetiva()
        if codigo == "homologada":
            return f"{self.get_etapa_pagamento_display()} · saldo R$ {self.saldo()}"
        return dict(ETAPAS_REPOSICAO).get(codigo, codigo)

    def valor_a_devolver(self):
        memoria = self.declaracao.memorias.order_by("-versao").first()
        if memoria is None:
            return None
        return memoria.valor_a_devolver

    def total_devolver(self) -> Decimal:
        valor = self.valor_a_devolver()
        return valor if valor is not None else Decimal("0.00")

    def total_lancado(self) -> Decimal:
        soma = self.lancamentos.aggregate(s=Sum("valor"))["s"]
        return (soma or Decimal("0.00")).quantize(Decimal("0.01"))

    def saldo(self) -> Decimal:
        return (self.total_devolver() - self.total_lancado()).quantize(Decimal("0.01"))

    def pode_notificar(self) -> bool:
        return self.etapa == "pendente_notificacao"

    def pode_manifestar(self) -> bool:
        return self.etapa_efetiva() == "aguardando_manifestacao"

    def pode_homologar(self) -> bool:
        return self.etapa_efetiva() in {"manifestacao_recebida", "prazo_esgotado"}

    def pode_registrar_pagamento(self) -> bool:
        return self.etapa == "homologada"

    def pode_quitar(self) -> bool:
        return self.etapa == "homologada" and self.saldo() <= Decimal("0.00")

    def clean(self):
        if self.forma_pagamento == "folha_parcelada" and not self.qtd_parcelas:
            raise ValidationError("Informe a quantidade de parcelas.")


class LancamentoReposicao(TimeStampedModel):
    reposicao = models.ForeignKey(Reposicao, on_delete=models.CASCADE, related_name="lancamentos")
    competencia = models.CharField("competência", max_length=20, help_text="Ex.: 07/2026")
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    observacao = models.CharField(max_length=255, blank=True)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="lancamentos_reposicao",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "lançamento de reposição"
        verbose_name_plural = "lançamentos de reposição"
        ordering = ["criado_em", "id"]

    def __str__(self) -> str:
        return f"{self.competencia} R$ {self.valor}"
