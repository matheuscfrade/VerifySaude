from django.contrib import admin

from .models import Servidor


@admin.register(Servidor)
class ServidorAdmin(admin.ModelAdmin):
    list_display = ("siape", "campus", "ativo")
    list_filter = ("campus", "ativo")
    search_fields = ("siape",)
