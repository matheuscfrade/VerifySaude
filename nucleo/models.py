from django.db import models


class TimeStampedModel(models.Model):
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Campus(TimeStampedModel):
    sigla = models.CharField(max_length=20, unique=True)
    nome = models.CharField(max_length=150)
    ativo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Campus"
        verbose_name_plural = "Campi"
        ordering = ["sigla"]

    def __str__(self) -> str:
        return f"{self.sigla} — {self.nome}"


class Setor(TimeStampedModel):
    campus = models.ForeignKey(Campus, on_delete=models.PROTECT, related_name="setores")
    sigla = models.CharField(max_length=30)
    nome = models.CharField(max_length=150)
    ativo = models.BooleanField(default=True)
    gestao_pessoas = models.BooleanField(
        "é unidade de gestão de pessoas",
        default=False,
        help_text="Setor responsável pela conferência da quitação neste campus.",
    )

    class Meta:
        verbose_name = "setor"
        verbose_name_plural = "setores"
        ordering = ["campus__sigla", "sigla"]
        unique_together = ("campus", "sigla")

    def __str__(self) -> str:
        return f"{self.campus.sigla}/{self.sigla} — {self.nome}"
