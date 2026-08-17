from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from declaracoes.models import Declaracao
from exercicios.services import ExercicioIndisponivel, obter_ou_abrir_exercicio
from nucleo.constants import MESES_LABEL


def _eh_conferente(usuario) -> bool:
    return usuario.eh_gp() or usuario.eh_administrador()


def _dec(request, pk) -> Declaracao:
    try:
        exercicio = obter_ou_abrir_exercicio()
    except ExercicioIndisponivel:
        qs = Declaracao.objects.none()
    else:
        qs = Declaracao.objects.filter(exercicio=exercicio)
    if _eh_conferente(request.user):
        qs = qs.visiveis_para(request.user)
    else:
        qs = qs.filter(servidor=request.user)
    return get_object_or_404(qs, pk=pk)


def _memoria_para(request, declaracao):
    if _eh_conferente(request.user):
        return declaracao.memorias.order_by("-versao").first()
    memoria = declaracao.memoria_vigente()
    if memoria is None:
        raise Http404("Avaliação não vigente.")
    return memoria


@login_required
def memoria(request, pk):
    declaracao = _dec(request, pk)
    memoria = _memoria_para(request, declaracao)
    grupos = []
    if memoria:
        por_mes = {}
        for linha in memoria.linhas:
            por_mes.setdefault(int(linha["mes"]), []).append(linha)
        grupos = [(MESES_LABEL[mes], linhas) for mes, linhas in sorted(por_mes.items())]
    return render(
        request,
        "relatorios/memoria.html",
        {"declaracao": declaracao, "memoria": memoria, "grupos": grupos},
    )


@login_required
def parecer(request, pk):
    declaracao = _dec(request, pk)
    memoria = _memoria_para(request, declaracao)
    tipo = "aprovado"
    if memoria and memoria.valor_a_ressarcir < 0:
        tipo = "reposicao"
    reposicao = declaracao.obter_reposicao()
    template = "relatorios/nota_tecnica.html" if tipo == "reposicao" else "relatorios/parecer.html"
    return render(
        request,
        template,
        {"declaracao": declaracao, "memoria": memoria, "tipo": tipo, "reposicao": reposicao},
    )


@login_required
def decisao(request, pk):
    declaracao = _dec(request, pk)
    memoria = _memoria_para(request, declaracao)
    reposicao = declaracao.obter_reposicao()
    if reposicao is None or reposicao.etapa not in {"homologada", "quitada"}:
        raise Http404("Decisão ainda não homologada.")
    return render(
        request,
        "relatorios/decisao.html",
        {"declaracao": declaracao, "memoria": memoria, "reposicao": reposicao},
    )
