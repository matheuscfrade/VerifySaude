from django.contrib import messages
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from nucleo.permissions import admin_required, cadastro_required, tentar_excluir
from calculo.models import ValorFolhaImportado
from .forms import RubricaFolhaForm
from .importadores import COLUNAS_FOLHA, importar_arquivo, modelo_xlsx, ordem_arquivos
from .models import LoteImportacao, RubricaFolha
from .seed import semear_rubricas_oficiais


@cadastro_required
def lista_rubricas(request):
    return render(
        request,
        "integracoes/rubricas_lista.html",
        {
            "rubricas": RubricaFolha.objects.all(),
            "qtd_remuneratorias": RubricaFolha.objects.filter(
                ativo=True, papel=RubricaFolha.REMUNERATORIA
            ).count(),
            "qtd_per_capita": RubricaFolha.objects.filter(
                ativo=True, papel=RubricaFolha.PER_CAPITA
            ).count(),
        },
    )


@cadastro_required
def editar_rubrica(request, pk=None):
    rubrica = get_object_or_404(RubricaFolha, pk=pk) if pk else None
    form = RubricaFolhaForm(request.POST or None, instance=rubrica)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Rúbrica salva.")
        return redirect("nucleo:rubricas")
    return render(
        request,
        "integracoes/rubricas_form.html",
        {"form": form, "rubrica": rubrica},
    )


@admin_required
@require_POST
def excluir_rubrica(request, pk):
    rubrica = get_object_or_404(RubricaFolha, pk=pk)
    codigo = rubrica.codigo
    erro = tentar_excluir(rubrica)
    if erro:
        messages.error(request, f"{codigo}: {erro}")
        return redirect("nucleo:rubrica_editar", pk=pk)
    messages.success(request, f"Rúbrica {codigo} excluída.")
    return redirect("nucleo:rubricas")


@cadastro_required
def carregar_rubricas_oficiais(request):
    if request.method == "POST":
        semear_rubricas_oficiais()
        messages.success(request, "Lista institucional de rúbricas carregada.")
    return redirect("nucleo:rubricas")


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
        arquivos = request.FILES.getlist("arquivo")
        if not arquivos:
            messages.error(request, "Selecione ao menos um arquivo XLSX.")
            return redirect("integracoes:importar")
        try:
            for arquivo in ordem_arquivos(arquivos):
                lote = importar_arquivo(arquivo, arquivo.name, request.user)
                if lote.linhas_erro and lote.linhas_ok:
                    messages.warning(
                        request,
                        f"{lote.arquivo_nome}: {lote.linhas_ok} ok, {lote.linhas_erro} com erro.",
                    )
                elif lote.linhas_erro:
                    messages.warning(
                        request,
                        f"{lote.arquivo_nome}: nenhuma linha gravada ({lote.linhas_erro} erro(s)).",
                    )
                else:
                    messages.success(
                        request,
                        f"{lote.arquivo_nome}: {lote.linhas_ok} linha(s) importada(s).",
                    )
        except ValueError as exc:
            messages.error(request, str(exc))
        return redirect("integracoes:importar")
    lotes = LoteImportacao.objects.select_related("importado_por")[:20]
    busca = request.GET.get("q", "").strip()
    folha = ValorFolhaImportado.objects.all()
    if busca:
        folha = folha.filter(siape__icontains=busca) | folha.filter(nome__icontains=busca)
    pagina_folha = Paginator(folha.order_by("siape", "competencia"), 25).get_page(request.GET.get("page"))
    return render(
        request,
        "integracoes/importar.html",
        {
            "lotes": lotes,
            "qtd_rubricas": RubricaFolha.objects.filter(ativo=True).count(),
            "pagina_folha": pagina_folha,
            "busca_folha": busca,
            "total_folha": folha.count(),
        },
    )


@admin_required
@require_POST
def excluir_lote(request, pk):
    lote = get_object_or_404(LoteImportacao, pk=pk)
    nome = lote.arquivo_nome
    apagadas, _ = ValorFolhaImportado.objects.filter(origem__icontains=nome).delete()
    lote.delete()
    messages.success(request, f"Lote “{nome}” excluído ({apagadas} linha(s) de folha removida(s)).")
    return redirect("integracoes:importar")


@admin_required
@require_POST
def excluir_folha(request, pk):
    linha = get_object_or_404(ValorFolhaImportado, pk=pk)
    rotulo = f"{linha.siape} {linha.competencia:%m/%Y}"
    linha.delete()
    messages.success(request, f"Linha de folha {rotulo} excluída.")
    return redirect("integracoes:importar")


@admin_required
@require_POST
def excluir_folha_siape(request):
    siape = (request.POST.get("siape") or "").strip()
    if not siape:
        messages.error(request, "Informe o SIAPE para excluir a folha.")
        return redirect("integracoes:importar")
    n, _ = ValorFolhaImportado.objects.filter(siape=siape).delete()
    if n:
        messages.success(request, f"Folha do SIAPE {siape} excluída ({n} competência(s)).")
    else:
        messages.warning(request, f"Nenhuma linha de folha para o SIAPE {siape}.")
    return redirect("integracoes:importar")
