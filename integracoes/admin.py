from django.contrib import admin

from .models import LoteImportacao


@admin.register(LoteImportacao)
class LoteAdmin(admin.ModelAdmin):
    list_display = ("tipo", "arquivo_nome", "linhas_ok", "linhas_erro", "criado_em")
