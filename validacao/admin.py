from django.contrib import admin

from validacao.models import LancamentoReposicao, Reposicao


class LancamentoInline(admin.TabularInline):
    model = LancamentoReposicao
    extra = 0
    raw_id_fields = ("registrado_por",)


@admin.register(Reposicao)
class ReposicaoAdmin(admin.ModelAdmin):
    list_display = ("declaracao", "etapa", "forma_pagamento", "etapa_pagamento")
    list_filter = ("etapa", "forma_pagamento", "etapa_pagamento")
    search_fields = (
        "declaracao__servidor__siape",
        "declaracao__servidor__nome",
        "sei_processo",
    )
    raw_id_fields = ("declaracao", "notificado_por", "homologada_por", "quitada_por")
    inlines = [LancamentoInline]
