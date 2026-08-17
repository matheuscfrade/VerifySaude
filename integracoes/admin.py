from django.contrib import admin

from .models import LoteImportacao, RubricaFolha


@admin.register(RubricaFolha)
class RubricaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nome", "papel", "ativo", "oficial")
    list_filter = ("papel", "ativo", "oficial")
    search_fields = ("codigo", "nome")


@admin.register(LoteImportacao)
class LoteAdmin(admin.ModelAdmin):
    list_display = ("tipo", "arquivo_nome", "linhas_ok", "linhas_erro", "criado_em")
