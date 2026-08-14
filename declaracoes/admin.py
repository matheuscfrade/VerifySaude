from django.contrib import admin

from .models import Anexo, BeneficiarioDeclarado, Declaracao, MensalidadeMensal


class BeneficiarioInline(admin.TabularInline):
    model = BeneficiarioDeclarado
    extra = 0


@admin.register(Declaracao)
class DeclaracaoAdmin(admin.ModelAdmin):
    list_display = ("servidor", "exercicio", "campus", "status")
    list_filter = ("status", "campus", "exercicio")
    search_fields = ("servidor__siape", "servidor__nome", "servidor__first_name")
    inlines = [BeneficiarioInline]


@admin.register(MensalidadeMensal)
class MensalidadeAdmin(admin.ModelAdmin):
    list_display = ("beneficiario", "mes", "valor", "status_conferencia")
    list_filter = ("status_conferencia", "mes")


@admin.register(Anexo)
class AnexoAdmin(admin.ModelAdmin):
    list_display = ("declaracao", "tipo", "nome_original")
