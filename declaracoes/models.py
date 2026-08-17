from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models

from nucleo.constants import (
    MESES,
    PARENTESCOS,
    SIM_NAO_NA,
    STATUS_AVALIACAO_VIGENTE,
    STATUS_CONFERENCIA,
    STATUS_DECLARACAO,
    TIPOS_ANEXO,
)
from nucleo.managers import CampusScopedQuerySet
from nucleo.models import TimeStampedModel


def caminho_anexo(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    from uuid import uuid4

    return (
        f"anexos/{instance.declaracao.exercicio.ano}/"
        f"{instance.declaracao.servidor.siape}/{uuid4().hex}.{ext}"
    )


class Declaracao(TimeStampedModel):
    servidor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="declaracoes",
    )
    campus = models.ForeignKey("nucleo.Campus", on_delete=models.PROTECT, related_name="declaracoes")
    exercicio = models.ForeignKey(
        "exercicios.Exercicio",
        on_delete=models.PROTECT,
        related_name="declaracoes",
    )
    status = models.CharField(max_length=32, choices=STATUS_DECLARACAO, default="rascunho")
    etapa = models.PositiveSmallIntegerField(
        default=1,
        help_text="Última etapa liberada no preenchimento (1 a 5).",
    )

    operadora_nome = models.CharField("plano de saúde contratado", max_length=255, blank=True)
    operadora_cnpj = models.CharField("CNPJ da operadora", max_length=18, blank=True)
    possui_coparticipacao = models.BooleanField("possui coparticipação", default=False)
    mudanca_plano = models.BooleanField("houve mudança de plano no ano", default=False)
    exclusao_dependente = models.BooleanField(
        "houve exclusão do plano ou de dependente no ano", default=False
    )
    filho_21_24 = models.CharField(
        "filhos/enteados estudantes de 21 a 24 anos",
        max_length=16,
        choices=SIM_NAO_NA,
        default="nao_aplica",
    )
    dependente_economico = models.CharField(max_length=16, choices=SIM_NAO_NA, default="nao_aplica")
    estudante_mec = models.CharField(max_length=16, choices=SIM_NAO_NA, default="nao_aplica")
    exerce_atividade = models.CharField(max_length=16, choices=SIM_NAO_NA, default="nao_aplica")

    observacao_devolucao = models.TextField(blank=True)
    observacao_parecer = models.TextField(blank=True)

    submetida_em = models.DateTimeField(null=True, blank=True)
    conferida_em = models.DateTimeField(null=True, blank=True)
    calculada_em = models.DateTimeField(null=True, blank=True)
    parecer_em = models.DateTimeField(null=True, blank=True)

    objects = CampusScopedQuerySet.as_manager()

    class Meta:
        unique_together = ("servidor", "exercicio")
        indexes = [
            models.Index(fields=["campus", "exercicio", "status"]),
        ]
        ordering = ["-exercicio__ano", "servidor__siape"]

    def __str__(self) -> str:
        return f"{self.servidor.siape} / {self.exercicio.ano} ({self.get_status_display()})"

    @property
    def editavel(self) -> bool:
        return self.status in {"rascunho", "devolvida"}

    @property
    def avaliacao_vigente(self) -> bool:
        return self.status in STATUS_AVALIACAO_VIGENTE

    def memoria_vigente(self):
        if not self.avaliacao_vigente:
            return None
        return self.memorias.order_by("-versao").first()

    def obter_reposicao(self):
        return self.reposicao if hasattr(self, "reposicao") else None

    def rotulo_avaliacao(self) -> str:
        if self.status == "reposicao_quitada":
            return "Reposição quitada"
        memoria = self.memoria_vigente()
        if not memoria:
            return "—"
        if memoria.aprovado:
            return "Aprovada"
        reposicao = self.obter_reposicao()
        if reposicao:
            return f"Reposição ao erário · {reposicao.rotulo_etapa()}"
        return "Reposição ao erário"

    @property
    def titular(self):
        return self.beneficiarios.filter(tipo="titular").first()


class BeneficiarioDeclarado(TimeStampedModel):
    declaracao = models.ForeignKey(Declaracao, on_delete=models.CASCADE, related_name="beneficiarios")
    tipo = models.CharField(max_length=16, choices=(("titular", "Titular"), ("dependente", "Dependente")))
    nome = models.CharField(max_length=255)
    parentesco = models.CharField(max_length=32, choices=PARENTESCOS, blank=True)
    nascimento = models.DateField(null=True, blank=True)
    ordem = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["ordem", "id"]

    def __str__(self) -> str:
        return f"{self.get_tipo_display()}: {self.nome}"


class MensalidadeMensal(TimeStampedModel):
    beneficiario = models.ForeignKey(
        BeneficiarioDeclarado, on_delete=models.CASCADE, related_name="mensalidades"
    )
    mes = models.PositiveSmallIntegerField(choices=MESES)
    valor = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status_conferencia = models.CharField(
        max_length=16, choices=STATUS_CONFERENCIA, default="pendente"
    )
    nota_gp = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ("beneficiario", "mes")
        ordering = ["beneficiario_id", "mes"]

    def __str__(self) -> str:
        return f"{self.beneficiario} {self.mes:02d}: {self.valor}"


class Anexo(TimeStampedModel):
    declaracao = models.ForeignKey(Declaracao, on_delete=models.CASCADE, related_name="anexos")
    tipo = models.CharField(max_length=32, choices=TIPOS_ANEXO, default="comprovante")
    descricao = models.CharField("descrição do arquivo", max_length=255, blank=True)
    arquivo = models.FileField(
        upload_to=caminho_anexo,
        validators=[FileExtensionValidator(["pdf", "jpg", "jpeg", "png"])],
    )
    nome_original = models.CharField(max_length=255)
    meses = models.JSONField(
        default=list,
        blank=True,
        help_text="Meses cobertos (1-12). Obrigatório para comprovante mensal.",
    )

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self) -> str:
        return self.nome_original

    def cobre_mes(self, mes: int) -> bool:
        return int(mes) in {int(m) for m in (self.meses or [])}

    def rotulo(self) -> str:
        if (self.descricao or "").strip():
            return self.descricao.strip()
        if self.tipo in {"contrato", "cancelamento", "matricula", "quitacao", "demonstrativo"}:
            return self.get_tipo_display()
        return self.nome_original

    def rotulo_meses(self) -> str:
        from nucleo.constants import MESES_LABEL

        if not self.meses:
            return "Nenhum mês"
        ordenados = sorted(int(x) for x in self.meses)
        if ordenados == list(range(1, 13)):
            return "Todos os meses"
        return ", ".join(MESES_LABEL[m] for m in ordenados)

    def meses_rotulos(self) -> list[str]:
        from nucleo.constants import MESES_LABEL

        if not self.meses:
            return []
        ordenados = sorted(int(x) for x in self.meses)
        if ordenados == list(range(1, 13)):
            return ["Todos"]
        return [MESES_LABEL[m] for m in ordenados]

    def extensao(self) -> str:
        nome = self.nome_original or ""
        if "." not in nome:
            return "ARQ"
        return nome.rsplit(".", 1)[-1].upper()[:4]
