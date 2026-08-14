from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from nucleo.permissions import admin_required
from .importadores import COLUNAS_FOLHA, importar_folha, modelo_xlsx
from .models import LoteImportacao


@admin_required
def modelo_folha(request):
    resp = HttpResponse(
        modelo_xlsx(COLUNAS_FOLHA),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = 'attachment; filename="modelo_folha.xlsx"'
    return resp


@admin_required
@require_http_methods(["GET", "POST"])
def importar(request):
    if request.method == "POST":
        arquivo = request.FILES.get("arquivo")
        if not arquivo:
            messages.error(request, "Selecione um arquivo XLSX.")
            return redirect("integracoes:importar")
        try:
            lote = importar_folha(arquivo, arquivo.name, request.user)
            if lote.linhas_erro:
                messages.warning(
                    request,
                    f"Importação parcial: {lote.linhas_ok} ok, {lote.linhas_erro} com erro.",
                )
            else:
                messages.success(request, f"Importação concluída: {lote.linhas_ok} linhas.")
        except ValueError as exc:
            messages.error(request, str(exc))
        return redirect("integracoes:importar")
    lotes = LoteImportacao.objects.select_related("importado_por")[:20]
    return render(request, "integracoes/importar.html", {"lotes": lotes})
