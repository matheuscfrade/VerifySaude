from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from nucleo.escopo import aplica_campus, campi_para_seletor, campus_selecionado, pode_escolher_campus
from nucleo.permissions import admin_required, cadastro_required, tentar_excluir
from nucleo.views import _campi_visiveis

from .forms import TipoUsuarioForm, UsuarioCadastroForm
from .models import TipoUsuario, Usuario
from .tipos import garantir_tipos_padrao


@cadastro_required
def lista_tipos(request):
    garantir_tipos_padrao()
    return render(
        request,
        "contas/tipos_lista.html",
        {"tipos": TipoUsuario.objects.all()},
    )


@cadastro_required
def editar_tipo(request, pk=None):
    tipo = get_object_or_404(TipoUsuario, pk=pk) if pk else None
    form = TipoUsuarioForm(request.POST or None, instance=tipo)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tipo de usuário salvo.")
        return redirect("nucleo:tipos")
    return render(request, "contas/tipos_form.html", {"form": form, "tipo": tipo})


@admin_required
@require_POST
def excluir_tipo(request, pk):
    tipo = get_object_or_404(TipoUsuario, pk=pk)
    if tipo.sistema:
        messages.error(request, "Tipos do sistema não podem ser excluídos. Desative-os se não forem mais usados.")
        return redirect("nucleo:tipo_editar", pk=pk)
    erro = tentar_excluir(tipo)
    if erro:
        messages.error(request, f"{tipo.nome}: {erro}")
        return redirect("nucleo:tipo_editar", pk=pk)
    messages.success(request, f"Tipo {tipo.nome} excluído.")
    return redirect("nucleo:tipos")


def _usuarios_visiveis(usuario):
    qs = Usuario.objects.select_related("campus").prefetch_related("tipos")
    if usuario.pertence_a("administrador", "gp_reitoria") or usuario.is_superuser:
        return qs
    if usuario.campus_id:
        return qs.filter(campus=usuario.campus)
    return qs.none()


@cadastro_required
def lista_usuarios(request):
    qs = aplica_campus(_usuarios_visiveis(request.user), campus_selecionado(request))
    busca = request.GET.get("q", "").strip()
    if busca:
        qs = (
            qs.filter(siape__icontains=busca)
            | qs.filter(nome__icontains=busca)
            | qs.filter(nome_social__icontains=busca)
            | qs.filter(first_name__icontains=busca)
            | qs.filter(last_name__icontains=busca)
        )
    pagina = Paginator(qs.order_by("siape"), 25).get_page(request.GET.get("page"))
    return render(
        request,
        "contas/usuarios_lista.html",
        {
            "pagina": pagina,
            "busca": busca,
            "pode_escolher_campus": pode_escolher_campus(request.user),
            "campi": campi_para_seletor(request.user),
            "campus_atual": campus_selecionado(request),
        },
    )


@cadastro_required
def editar_usuario(request, pk=None):
    usuario = get_object_or_404(_usuarios_visiveis(request.user), pk=pk) if pk else None
    campi = _campi_visiveis(request.user)
    form = UsuarioCadastroForm(request.POST or None, instance=usuario, campi=campi)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Usuário salvo.")
        return redirect("nucleo:usuarios")
    return render(request, "contas/usuarios_form.html", {"form": form, "usuario_obj": usuario})


@admin_required
@require_POST
def excluir_usuario(request, pk):
    usuario = get_object_or_404(_usuarios_visiveis(request.user), pk=pk)
    if usuario.pk == request.user.pk:
        messages.error(request, "Você não pode excluir o próprio usuário.")
        return redirect("nucleo:usuario_editar", pk=pk)
    siape = usuario.siape
    from calculo.models import MemoriaCalculo
    from declaracoes.models import Declaracao
    from integracoes.models import LoteImportacao
    from validacao.models import LancamentoReposicao, Reposicao

    Declaracao.objects.filter(servidor=usuario).delete()
    MemoriaCalculo.objects.filter(emitida_por=usuario).update(emitida_por=None)
    Reposicao.objects.filter(notificado_por=usuario).update(notificado_por=None)
    Reposicao.objects.filter(homologada_por=usuario).update(homologada_por=None)
    Reposicao.objects.filter(quitada_por=usuario).update(quitada_por=None)
    LancamentoReposicao.objects.filter(registrado_por=usuario).update(registrado_por=None)
    LoteImportacao.objects.filter(importado_por=usuario).update(importado_por=request.user)
    erro = tentar_excluir(usuario)
    if erro:
        messages.error(request, f"{siape}: {erro}")
        return redirect("nucleo:usuario_editar", pk=pk)
    messages.success(request, f"Usuário {siape} e as declarações vinculadas foram excluídos.")
    return redirect("nucleo:usuarios")
