from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import TipoUsuario, Usuario


@admin.register(TipoUsuario)
class TipoUsuarioAdmin(admin.ModelAdmin):
    list_display = ("nome", "codigo", "ativo", "sistema")


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    ordering = ("siape",)
    list_display = ("siape", "nome_exibicao", "email", "campus", "setor", "is_staff")
    search_fields = ("siape", "nome", "nome_social", "first_name", "last_name", "cpf", "email")
    filter_horizontal = ("tipos", "groups", "user_permissions")
    fieldsets = (
        (None, {"fields": ("siape", "password")}),
        (
            "Dados pessoais",
            {"fields": ("nome", "nome_social", "cpf", "data_nascimento", "email", "campus", "setor")},
        ),
        ("Tipos", {"fields": ("tipos",)}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Datas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("siape", "nome", "cpf", "email", "password1", "password2", "campus"),
            },
        ),
    )
