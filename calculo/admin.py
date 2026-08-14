from django.contrib import admin

from .models import FaixaPerCapita, MemoriaCalculo, TabelaPerCapita, ValorFolhaImportado


class FaixaInline(admin.TabularInline):
    model = FaixaPerCapita
    extra = 0


@admin.register(TabelaPerCapita)
class TabelaAdmin(admin.ModelAdmin):
    list_display = ("fundamento_legal", "vigencia_inicio", "vigencia_fim")
    inlines = [FaixaInline]


@admin.register(ValorFolhaImportado)
class FolhaAdmin(admin.ModelAdmin):
    list_display = ("siape", "competencia", "remuneracao", "per_capita_recebido")
    list_filter = ("competencia",)
    search_fields = ("siape",)


@admin.register(MemoriaCalculo)
class MemoriaAdmin(admin.ModelAdmin):
    list_display = ("declaracao", "versao", "valor_a_ressarcir", "tipo_parecer")
