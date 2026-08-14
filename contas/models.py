from django.conf import settings
from django.contrib.auth.models import AbstractUser, Group, UserManager
from django.db import models

from nucleo.models import TimeStampedModel


class TipoUsuario(TimeStampedModel):
    codigo = models.SlugField("código", max_length=40, unique=True)
    nome = models.CharField(max_length=80)
    descricao = models.TextField("descrição", blank=True)
    ativo = models.BooleanField(default=True)
    sistema = models.BooleanField(
        default=False,
        help_text="Tipos do sistema não podem ter o código alterado.",
    )
    declara_quitacao = models.BooleanField("preenche declaração", default=False)
    confere_campus = models.BooleanField("confere o próprio campus", default=False)
    confere_todos_campi = models.BooleanField("confere todos os campi", default=False)
    gerencia_cadastros = models.BooleanField("gerencia cadastros", default=False)
    gerencia_usuarios = models.BooleanField("gerencia usuários", default=False)

    class Meta:
        verbose_name = "tipo de usuário"
        verbose_name_plural = "tipos de usuário"
        ordering = ["nome"]

    def __str__(self) -> str:
        return self.nome

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        Group.objects.get_or_create(name=self.codigo)


class UsuarioManager(UserManager):
    def _create_user(self, siape, email, password, **extra_fields):
        if not siape:
            raise ValueError("A matrícula SIAPE é obrigatória.")
        email = self.normalize_email(email)
        user = self.model(siape=siape, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, siape, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(siape, email, password, **extra_fields)

    def create_superuser(self, siape, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self._create_user(siape, email, password, **extra_fields)


class Usuario(AbstractUser):
    username = None
    siape = models.CharField("matrícula SIAPE", max_length=20, unique=True)
    nome = models.CharField("nome completo", max_length=255, blank=True)
    cpf = models.CharField("CPF", max_length=11, unique=True)
    nome_social = models.CharField("nome social", max_length=255, blank=True)
    data_nascimento = models.DateField("data de nascimento", null=True, blank=True)
    campus = models.ForeignKey(
        "nucleo.Campus",
        on_delete=models.PROTECT,
        related_name="servidores",
        null=True,
        blank=True,
    )
    setor = models.ForeignKey(
        "nucleo.Setor",
        on_delete=models.PROTECT,
        related_name="servidores",
        null=True,
        blank=True,
        verbose_name="setor de lotação",
    )
    tipos = models.ManyToManyField(TipoUsuario, blank=True, related_name="usuarios")

    objects = UsuarioManager()

    USERNAME_FIELD = "siape"
    REQUIRED_FIELDS = ["email", "cpf"]

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"

    def get_full_name(self) -> str:
        if (self.nome or "").strip():
            return self.nome.strip()
        legado = f"{self.first_name} {self.last_name}".strip()
        return legado

    def get_short_name(self) -> str:
        completo = self.get_full_name()
        return completo.split()[0] if completo else self.siape

    def __str__(self) -> str:
        return f"{self.get_full_name() or self.siape} ({self.siape})"

    def nome_exibicao(self) -> str:
        return self.nome_social or self.get_full_name() or self.siape

    def pertence_a(self, *nomes_grupo: str) -> bool:
        if self.is_superuser:
            return True
        if self.pk and self.tipos.filter(codigo__in=nomes_grupo, ativo=True).exists():
            return True
        return self.groups.filter(name__in=nomes_grupo).exists()

    def eh_administrador(self) -> bool:
        if self.is_superuser:
            return True
        return self.pertence_a(settings.GRUPOS["ADMINISTRADOR"])

    def eh_gp(self) -> bool:
        if self.is_superuser:
            return True
        if self.pk and self.tipos.filter(ativo=True).filter(
            models.Q(confere_campus=True) | models.Q(confere_todos_campi=True) | models.Q(gerencia_usuarios=True)
        ).exists():
            return True
        return self.pertence_a(
            settings.GRUPOS["GP_CAMPUS"],
            settings.GRUPOS["GP_REITORIA"],
            settings.GRUPOS["ADMINISTRADOR"],
        )

    def pode_gerir_cadastros(self) -> bool:
        if self.is_superuser:
            return True
        if self.pk and self.tipos.filter(ativo=True, gerencia_cadastros=True).exists():
            return True
        return self.pertence_a(
            settings.GRUPOS["ADMINISTRADOR"],
            settings.GRUPOS["GP_REITORIA"],
            settings.GRUPOS["GP_CAMPUS"],
        )

    def sincronizar_grupos(self) -> None:
        if not self.pk:
            return
        codigos = list(self.tipos.filter(ativo=True).values_list("codigo", flat=True))
        grupos = [Group.objects.get_or_create(name=c)[0] for c in codigos]
        self.groups.set(grupos)
        if self.pertence_a(settings.GRUPOS["ADMINISTRADOR"]):
            if not self.is_staff:
                type(self).objects.filter(pk=self.pk).update(is_staff=True)
                self.is_staff = True

    def save(self, *args, **kwargs):
        if self.setor_id and self.setor and self.setor.campus_id:
            self.campus_id = self.setor.campus_id
        if not (self.nome or "").strip():
            self.nome = f"{self.first_name} {self.last_name}".strip()
        else:
            self.nome = self.nome.strip()
        super().save(*args, **kwargs)
