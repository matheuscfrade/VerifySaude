from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from nucleo.permissions import admin_required, cadastro_required, tentar_excluir

from .forms import FaixaFormSet, ImportarTabelaForm, TabelaPerCapitaForm
from .importar_tabela import exportar_xlsx, importar_tabela, modelo_xlsx
from .models import TabelaPerCapita


@cadastro_required
def lista_tabelas(request):
    return render(
        request,
        "calculo/tabelas_lista.html",
        {
            "tabelas": TabelaPerCapita.objects.prefetch_related("faixas"),
            "form_importar": ImportarTabelaForm(),
        },
    )


@cadastro_required
def editar_tabela(request, pk=None):
    tabela = get_object_or_404(TabelaPerCapita, pk=pk) if pk else TabelaPerCapita()
    form = TabelaPerCapitaForm(request.POST or None, instance=tabela if tabela.pk else None)
    formset = FaixaFormSet(request.POST or None, instance=tabela if tabela.pk else TabelaPerCapita())
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        tabela = form.save()
        formset.instance = tabela
        formset.save()
        messages.success(request, "Tabela per capita salva.")
        return redirect("nucleo:tabela_editar", pk=tabela.pk)
    return render(
        request,
        "calculo/tabelas_form.html",
        {"form": form, "formset": formset, "tabela": tabela},
    )


@cadastro_required
@require_http_methods(["GET", "POST"])
def importar_tabela_view(request):
    form = ImportarTabelaForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.is_valid():
            try:
                tabela = importar_tabela(
                    form.cleaned_data["arquivo"],
                    fundamento=form.cleaned_data.get("fundamento_legal") or "",
                    vigencia_inicio=form.cleaned_data.get("vigencia_inicio"),
                    vigencia_fim=form.cleaned_data.get("vigencia_fim"),
                )
            except ValueError as exc:
                messages.error(request, str(exc))
            else:
                messages.success(
                    request,
                    f"Tabela importada: {tabela.fundamento_legal} ({tabela.faixas.count()} faixas).",
                )
                return redirect("nucleo:tabela_editar", pk=tabela.pk)
        else:
            messages.error(request, "Selecione um arquivo XLSX.")
    return redirect("nucleo:tabelas")


@cadastro_required
def modelo_tabela(request):
    resp = HttpResponse(
        modelo_xlsx(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = 'attachment; filename="modelo_tabela_per_capita.xlsx"'
    return resp


@admin_required
@require_http_methods(["POST"])
def excluir_tabela(request, pk):
    tabela = get_object_or_404(TabelaPerCapita, pk=pk)
    nome = tabela.fundamento_legal
    erro = tentar_excluir(tabela)
    if erro:
        messages.error(request, f"{nome}: {erro}")
        return redirect("nucleo:tabela_editar", pk=pk)
    messages.success(request, "Tabela per capita excluída.")
    return redirect("nucleo:tabelas")


@cadastro_required
def exportar_tabela(request, pk):
    tabela = get_object_or_404(TabelaPerCapita, pk=pk)
    resp = HttpResponse(
        exportar_xlsx(tabela),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = f'attachment; filename="tabela_per_capita_{tabela.pk}.xlsx"'
    return resp
