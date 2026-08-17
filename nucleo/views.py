from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from nucleo.forms import CampusForm, SetorForm
from nucleo.models import Campus, Setor
from nucleo.permissions import admin_required, cadastro_required, tentar_excluir


@login_required
def inicio(request):
    return redirect("declaracoes:minha")


def _campi_visiveis(usuario):
    qs = Campus.objects.all()
    if usuario.pertence_a("administrador", "gp_reitoria") or usuario.is_superuser:
        return qs
    if usuario.campus_id:
        return qs.filter(pk=usuario.campus_id)
    return qs.none()


@cadastro_required
def lista_campi(request):
    return render(request, "nucleo/campi_lista.html", {"campi": _campi_visiveis(request.user)})


@cadastro_required
def editar_campus(request, pk=None):
    campus = get_object_or_404(Campus, pk=pk) if pk else None
    if campus and campus not in _campi_visiveis(request.user):
        return redirect("nucleo:campi")
    if pk is None and not request.user.pertence_a("administrador", "gp_reitoria"):
        messages.error(request, "Somente a Reitoria pode criar campus.")
        return redirect("nucleo:campi")
    form = CampusForm(request.POST or None, instance=campus)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Campus salvo.")
        return redirect("nucleo:campi")
    return render(request, "nucleo/campi_form.html", {"form": form, "campus": campus})


@admin_required
@require_POST
def excluir_campus(request, pk):
    campus = get_object_or_404(Campus, pk=pk)
    erro = tentar_excluir(campus)
    if erro:
        messages.error(request, f"Campus {campus.sigla}: {erro}")
        return redirect("nucleo:campus_editar", pk=pk)
    messages.success(request, f"Campus {campus.sigla} excluído.")
    return redirect("nucleo:campi")


@cadastro_required
def lista_setores(request):
    qs = Setor.objects.select_related("campus").filter(campus__in=_campi_visiveis(request.user))
    campus_id = request.GET.get("campus")
    if campus_id:
        qs = qs.filter(campus_id=campus_id)
    return render(
        request,
        "nucleo/setores_lista.html",
        {"setores": qs, "campi": _campi_visiveis(request.user), "campus_id": campus_id},
    )


@cadastro_required
def editar_setor(request, pk=None):
    setor = get_object_or_404(Setor, pk=pk) if pk else None
    if setor and setor.campus not in _campi_visiveis(request.user):
        return redirect("nucleo:setores")
    form = SetorForm(request.POST or None, instance=setor)
    form.fields["campus"].queryset = _campi_visiveis(request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Setor salvo.")
        return redirect("nucleo:setores")
    return render(request, "nucleo/setores_form.html", {"form": form, "setor": setor})

