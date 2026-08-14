from django.contrib import admin

from .models import Campus, Setor


@admin.register(Campus)
class CampusAdmin(admin.ModelAdmin):
    list_display = ("sigla", "nome", "ativo")
    list_filter = ("ativo",)
    search_fields = ("sigla", "nome")


@admin.register(Setor)
class SetorAdmin(admin.ModelAdmin):
    list_display = ("sigla", "nome", "campus", "gestao_pessoas", "ativo")
    list_filter = ("campus", "gestao_pessoas", "ativo")
    search_fields = ("sigla", "nome")
