from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from nucleo.permissions import admin_required, tentar_excluir
from .forms import ExercicioForm
from .models import Exercicio
from .services import abrir_exercicio, fechar_exercicio


@admin_required
def lista(request):
    return render(
        request,
        "exercicios/lista.html",
        {"exercicios": Exercicio.objects.all()},
    )


@admin_required
def editar(request, pk=None):
    exercicio = get_object_or_404(Exercicio, pk=pk) if pk else None
    form = ExercicioForm(request.POST or None, instance=exercicio)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.save()
        if obj.aberto:
            abrir_exercicio(obj)
        messages.success(request, f"Exercício {obj.ano} salvo.")
        return redirect("nucleo:exercicios")
    return render(
        request,
        "exercicios/form.html",
        {"form": form, "exercicio": exercicio},
    )


@admin_required
@require_POST
def excluir(request, pk):
    exercicio = get_object_or_404(Exercicio, pk=pk)
    ano = exercicio.ano
    erro = tentar_excluir(exercicio)
    if erro:
        messages.error(request, f"Exercício {ano}: {erro}")
        return redirect("nucleo:exercicio_editar", pk=pk)
    messages.success(request, f"Exercício {ano} excluído.")
    return redirect("nucleo:exercicios")


@admin_required
@require_POST
def abrir(request, pk):
    exercicio = get_object_or_404(Exercicio, pk=pk)
    abrir_exercicio(exercicio)
    messages.success(request, f"Exercício {exercicio.ano} aberto. Ele passa a ser o período corrente.")
    return redirect("nucleo:exercicios")


@admin_required
@require_POST
def fechar(request, pk):
    exercicio = get_object_or_404(Exercicio, pk=pk)
    fechar_exercicio(exercicio)
    messages.success(request, f"Exercício {exercicio.ano} fechado.")
    return redirect("nucleo:exercicios")

