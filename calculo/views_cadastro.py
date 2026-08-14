from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from nucleo.permissions import cadastro_required

from .forms import FaixaFormSet, TabelaPerCapitaForm
from .models import TabelaPerCapita
from .seed import semear_tabelas_oficiais


@cadastro_required
def lista_tabelas(request):
    return render(
        request,
        "calculo/tabelas_lista.html",
        {"tabelas": TabelaPerCapita.objects.prefetch_related("faixas")},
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
def carregar_oficiais(request):
    if request.method == "POST":
        semear_tabelas_oficiais()
        messages.success(request, "Tabelas oficiais (MPOG 8/2016 e MGI 2.829/2024) carregadas.")
    return redirect("nucleo:tabelas")
