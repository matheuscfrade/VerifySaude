from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import CharField, IntegerField, Value
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from calculo.services import CalculoInvalido, calcular_declaracao, emitir_parecer
from declaracoes.regras import checklist_gp, painel_conferencia
from declaracoes.models import Declaracao, MensalidadeMensal
from exercicios.services import ExercicioIndisponivel, obter_exercicio_corrente, obter_ou_abrir_exercicio
from nucleo.constants import FORMAS_PAGAMENTO, MESES, STATUS_CONFERENCIA
from nucleo.escopo import aplica_campus, campi_para_seletor, campus_selecionado, pode_escolher_campus
from nucleo.permissions import admin_required, gp_required, tentar_excluir
from validacao.painel import (
    SITUACOES_PAINEL,
    anotar_situacao,
    aplicar_filtros,
    montar_totais,
    rotulo_avaliacao_painel,
    totais_por_campus,
    universo_declarantes,
)
from validacao.models import LancamentoReposicao
from validacao.reposicao import (
    excluir_lancamento,
    homologar,
    notificar,
    obter_reposicao,
    registrar_pagamento,
    sincronizar_etapa,
)
from validacao.services import (
    ValidacaoInvalida,
    assumir,
    conferencia_pronta,
    devolver,
    finalizar_conferencia,
    marcar_todos_ok,
    salvar_conferencia,
)


def _qs(request, filtrar_campus=True):
    try:
        exercicio = obter_ou_abrir_exercicio()
    except ExercicioIndisponivel:
        return Declaracao.objects.none()
    qs = Declaracao.objects.visiveis_para(request.user).filter(exercicio=exercicio).select_related(
        "servidor", "campus", "exercicio"
    )
    if filtrar_campus:
        qs = aplica_campus(qs, campus_selecionado(request))
    return qs


@gp_required
def painel(request):
    exercicio = obter_exercicio_corrente()
    campus = campus_selecionado(request)
    status = request.GET.get("status") or ""
    busca = request.GET.get("q", "").strip()
    avaliacao = request.GET.get("avaliacao") or ""
    base = universo_declarantes(request.user, campus)
    if exercicio:
        base = anotar_situacao(base, exercicio)
    else:
        base = base.annotate(
            dec_id=Value(None, output_field=IntegerField()),
            dec_status=Value(None, output_field=CharField()),
            situacao=Value("nao_iniciada", output_field=CharField()),
        )
    resumo = montar_totais(base)
    por_campus = []
    if pode_escolher_campus(request.user) and campus is None:
        por_campus = totais_por_campus(base)
    filtrado = aplicar_filtros(base, status, busca, avaliacao).order_by("campus__sigla", "siape")
    pagina = Paginator(filtrado, 25).get_page(request.GET.get("page"))
    for item in pagina:
        item.rotulo_situacao = dict(SITUACOES_PAINEL).get(item.situacao, item.situacao)
        item.rotulo_avaliacao = rotulo_avaliacao_painel(item.situacao)
    return render(
        request,
        "validacao/painel.html",
        {
            "exercicio": exercicio,
            "pagina": pagina,
            "resumo": resumo,
            "por_campus": por_campus,
            "status_filtro": status,
            "avaliacao_filtro": avaliacao,
            "busca": busca,
            "situacoes": SITUACOES_PAINEL,
            "pode_escolher_campus": pode_escolher_campus(request.user),
            "campi": campi_para_seletor(request.user),
            "campus_atual": campus,
            "total_filtrado": filtrado.count(),
        },
    )


@gp_required
def fila(request):
    qs = _qs(request).exclude(status="rascunho")
    status = request.GET.get("status")
    if status:
        qs = qs.filter(status=status)
    pagina = Paginator(qs, 25).get_page(request.GET.get("page"))
    campus = campus_selecionado(request)
    return render(
        request,
        "validacao/fila.html",
        {
            "pagina": pagina,
            "status_filtro": status,
            "total": qs.count(),
            "pode_escolher_campus": pode_escolher_campus(request.user),
            "campi": campi_para_seletor(request.user),
            "campus_atual": campus,
        },
    )


@gp_required
def detalhe(request, pk):
    declaracao = get_object_or_404(_qs(request, filtrar_campus=False), pk=pk)
    assumir(declaracao)
    memoria = declaracao.memorias.order_by("-versao").first()
    reposicao = obter_reposicao(declaracao)
    if reposicao:
        sincronizar_etapa(reposicao)
    return render(
        request,
        "validacao/detalhe.html",
        {
            "declaracao": declaracao,
            "beneficiarios": declaracao.beneficiarios.prefetch_related("mensalidades"),
            "meses": MESES,
            "status_conf": STATUS_CONFERENCIA,
            "memoria": memoria,
            "checklist": checklist_gp(declaracao),
            "painel": painel_conferencia(declaracao),
            "conferencia_pronta": conferencia_pronta(declaracao),
            "reposicao": reposicao,
            "formas_pagamento": FORMAS_PAGAMENTO,
        },
    )


@gp_required
@require_POST
def conferir(request, pk):
    declaracao = get_object_or_404(_qs(request), pk=pk)
    itens = []
    for mensalidade in MensalidadeMensal.objects.filter(beneficiario__declaracao=declaracao):
        itens.append(
            {
                "id": mensalidade.pk,
                "status_conferencia": request.POST.get(
                    f"c-{mensalidade.pk}", mensalidade.status_conferencia
                ),
                "nota_gp": request.POST.get(f"n-{mensalidade.pk}", ""),
            }
        )
    try:
        salvar_conferencia(declaracao, itens)
    except ValidacaoInvalida as exc:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"ok": False, "erro": str(exc)}, status=400)
        messages.error(request, str(exc))
        return redirect("validacao:detalhe", pk=pk)
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"ok": True, "pronta": conferencia_pronta(declaracao)})
    messages.success(request, "Conferência salva.")
    return redirect("validacao:detalhe", pk=pk)


@gp_required
@require_POST
def todos_ok(request, pk):
    declaracao = get_object_or_404(_qs(request), pk=pk)
    try:
        marcar_todos_ok(declaracao)
        messages.success(request, "Todas as mensalidades marcadas como conferidas.")
    except ValidacaoInvalida as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)


@gp_required
@require_POST
def finalizar(request, pk):
    declaracao = get_object_or_404(_qs(request), pk=pk)
    try:
        finalizar_conferencia(declaracao)
        messages.success(request, "Conferência concluída. Já é possível calcular.")
    except ValidacaoInvalida as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)


@gp_required
@require_POST
def devolver_view(request, pk):
    declaracao = get_object_or_404(_qs(request), pk=pk)
    try:
        devolver(declaracao, request.POST.get("motivo", ""))
        messages.success(request, "Declaração devolvida ao servidor.")
    except ValidacaoInvalida as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)


@gp_required
@require_POST
def calcular_view(request, pk):
    declaracao = get_object_or_404(_qs(request), pk=pk)
    try:
        memoria = calcular_declaracao(declaracao, request.user)
        messages.success(
            request,
            f"Cálculo gerado (v{memoria.versao}). Valor a ressarcir: R$ {memoria.valor_a_ressarcir}.",
        )
    except (CalculoInvalido, ValidacaoInvalida) as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)


@admin_required
@require_POST
def excluir_declaracao(request, pk):
    declaracao = get_object_or_404(_qs(request, filtrar_campus=False), pk=pk)
    rotulo = f"{declaracao.servidor.siape} / {declaracao.exercicio.ano}"
    erro = tentar_excluir(declaracao)
    if erro:
        messages.error(request, f"Declaração {rotulo}: {erro}")
        return redirect("validacao:detalhe", pk=pk)
    messages.success(request, f"Declaração {rotulo} excluída.")
    return redirect("validacao:fila")


@gp_required
@require_POST
def emitir_view(request, pk):
    declaracao = get_object_or_404(_qs(request), pk=pk)
    if declaracao.status == "calculada":
        declaracao.observacao_parecer = request.POST.get("observacao_parecer", "")
        declaracao.save(update_fields=["observacao_parecer"])
    try:
        emitir_parecer(declaracao)
        declaracao.refresh_from_db()
        if declaracao.status == "ressarcimento_pendente":
            messages.success(request, "Parecer emitido. A Nota Técnica está pronta; notifique o servidor.")
        else:
            messages.success(request, "Parecer emitido.")
    except CalculoInvalido as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)


def _reposicao_da_declaracao(request, pk):
    declaracao = get_object_or_404(_qs(request, filtrar_campus=False), pk=pk)
    reposicao = obter_reposicao(declaracao)
    if reposicao is None:
        raise ValidacaoInvalida("Não há reposição ao erário nesta declaração.")
    sincronizar_etapa(reposicao)
    return declaracao, reposicao


@gp_required
@require_POST
def notificar_reposicao(request, pk):
    try:
        _declaracao, reposicao = _reposicao_da_declaracao(request, pk)
        notificar(reposicao, request.user)
        messages.success(
            request,
            f"Servidor notificado. Prazo de manifestação até {reposicao.prazo_manifestacao:%d/%m/%Y}.",
        )
    except ValidacaoInvalida as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)


@gp_required
@require_POST
def homologar_reposicao(request, pk):
    try:
        _declaracao, reposicao = _reposicao_da_declaracao(request, pk)
        homologar(
            reposicao,
            request.user,
            observacao=request.POST.get("observacao_decisao", ""),
            forma=request.POST.get("forma_pagamento", ""),
            parcelas=request.POST.get("qtd_parcelas"),
            sei_processo=request.POST.get("sei_processo", ""),
        )
        messages.success(request, "Reposição homologada. A decisão está disponível para impressão.")
    except ValidacaoInvalida as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)


@gp_required
@require_POST
def pagamento_reposicao(request, pk):
    try:
        _declaracao, reposicao = _reposicao_da_declaracao(request, pk)
        registrar_pagamento(
            reposicao,
            request.user,
            acao=request.POST.get("acao", ""),
            competencia=request.POST.get("competencia_lancamento", ""),
            observacao=request.POST.get("pagamento_obs", ""),
            valor=request.POST.get("valor_lancamento"),
            arquivo=request.FILES.get("comprovante"),
        )
        if reposicao.etapa == "quitada":
            messages.success(request, "Reposição marcada como quitada.")
        else:
            messages.success(request, "Lançamento registrado. Saldo atual: R$ %s." % reposicao.saldo())
    except ValidacaoInvalida as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)


@gp_required
@require_POST
def excluir_lancamento_view(request, pk, lancamento_pk):
    try:
        _declaracao, reposicao = _reposicao_da_declaracao(request, pk)
        lancamento = get_object_or_404(
            LancamentoReposicao, pk=lancamento_pk, reposicao=reposicao
        )
        excluir_lancamento(lancamento)
        messages.success(request, f"Lançamento excluído. Saldo atual: R$ {reposicao.saldo()}.")
    except ValidacaoInvalida as exc:
        messages.error(request, str(exc))
    return redirect("validacao:detalhe", pk=pk)
