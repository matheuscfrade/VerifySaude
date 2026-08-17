from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from exercicios.services import ExercicioIndisponivel, obter_exercicio_corrente, obter_ou_abrir_exercicio
from nucleo.constants import (
    FORMAS_PAGAMENTO,
    LEGENDA_SITUACAO,
    LEGENDA_SITUACAO_DICT,
    LEGENDA_SITUACAO_GRUPOS,
    MESES,
    TIPOS_ANEXO,
    TIPOS_COMPROVANTE,
    TIPOS_MANIFESTACAO,
)
from nucleo.datas import parse_data
from nucleo.money import parse_money
from .forms import DeclaracaoForm, DependenteForm
from .models import Anexo, BeneficiarioDeclarado, Declaracao
from .regras import (
    ANCORAS_ETAPA,
    ETAPAS,
    ajustar_etapa,
    cobertura_por_mes,
    comprovantes_mensais,
    etapa_visivel,
    pendencias_ate,
    pendencias_submissao,
    tem_dependente_21_24,
)
from validacao.reposicao import obter_reposicao, registrar_manifestacao, sincronizar_etapa
from validacao.services import ValidacaoInvalida

from .services import (
    DeclaracaoInvalida,
    adicionar_dependente,
    obter_ou_criar_declaracao,
    registrar_anexo,
    submeter,
)

ANCORA_DEPENDENTES = "passo-dependentes"
ANCORA_COMPROVANTES = "passo-comprovantes"
ANCORAS_ANEXO = {
    "contrato": "passo-plano",
    "cancelamento": "passo-plano",
    "matricula": "passo-dependentes",
    "comprovante": ANCORA_COMPROVANTES,
}


def _declaracao_do_usuario(request, pk) -> Declaracao:
    return get_object_or_404(Declaracao.objects.filter(servidor=request.user), pk=pk)


def _voltar_declaracao(declaracao: Declaracao, ancora: str | None = None):
    url = reverse("declaracoes:detalhe", args=[declaracao.pk])
    if ancora:
        return redirect(f"{url}#{ancora}")
    return redirect(url)


@login_required
def lista(request):
    declaracoes = list(
        Declaracao.objects.filter(servidor=request.user)
        .select_related("exercicio", "campus", "reposicao")
        .order_by("-exercicio__ano")
    )
    exercicio = obter_exercicio_corrente()
    pode_iniciar = bool(exercicio) and not any(d.exercicio_id == exercicio.id for d in declaracoes)
    return render(
        request,
        "declaracoes/lista.html",
        {
            "declaracoes": declaracoes,
            "exercicio": exercicio,
            "pode_iniciar": pode_iniciar,
            "legenda_situacao": LEGENDA_SITUACAO,
            "legenda_grupos": [
                (titulo, [LEGENDA_SITUACAO_DICT[codigo] for codigo in codigos])
                for titulo, codigos in LEGENDA_SITUACAO_GRUPOS
            ],
        },
    )


@login_required
@require_POST
def iniciar(request):
    try:
        exercicio = obter_ou_abrir_exercicio()
        declaracao = obter_ou_criar_declaracao(request.user, exercicio)
    except ExercicioIndisponivel:
        messages.error(request, "Nenhum exercício está aberto no momento.")
        return redirect("declaracoes:minha")
    except DeclaracaoInvalida as exc:
        messages.error(request, str(exc))
        return render(request, "declaracoes/sem_campus.html")
    return redirect("declaracoes:detalhe", pk=declaracao.pk)


def _salvar_grade(request, declaracao: Declaracao) -> None:
    for beneficiario in declaracao.beneficiarios.all():
        if beneficiario.tipo == "titular":
            nasc_bruto = request.POST.get("titular_nascimento")
            nome = request.POST.get("titular_nome", beneficiario.nome)
            if nasc_bruto:
                try:
                    nasc = parse_data(nasc_bruto)
                except ValueError:
                    messages.error(request, "Data de nascimento do titular: use dd/mm/aaaa.")
                    nasc = beneficiario.nascimento
                beneficiario.nascimento = nasc
                if nasc:
                    request.user.data_nascimento = nasc
            if nome:
                beneficiario.nome = nome
                request.user.nome = nome.strip()
            request.user.save()
            beneficiario.save()
        for mensalidade in beneficiario.mensalidades.all():
            chave = f"m-{beneficiario.pk}-{mensalidade.mes}"
            if chave in request.POST:
                try:
                    mensalidade.valor = parse_money(request.POST.get(chave))
                except ValueError:
                    continue
                mensalidade.save(update_fields=["valor"])


@login_required
def minha_declaracao(request, pk):
    declaracao = _declaracao_do_usuario(request, pk)

    if request.method == "POST" and not declaracao.editavel:
        return _voltar_declaracao(declaracao, "passo-enviar")

    form = DeclaracaoForm(
        request.POST or None if declaracao.editavel else None,
        instance=declaracao,
    )
    if not declaracao.editavel:
        for campo in form.fields.values():
            campo.disabled = True
    if request.method == "POST" and declaracao.editavel and form.is_valid():
        form.save()
        _salvar_grade(request, declaracao)
        declaracao.refresh_from_db()
        ajustar_etapa(declaracao)
        declaracao.refresh_from_db()
        acao = request.POST.get("acao")
        if acao == "submeter":
            try:
                submeter(declaracao)
                messages.success(request, "Declaração submetida à Gestão de Pessoas.")
                return _voltar_declaracao(declaracao, "passo-enviar")
            except DeclaracaoInvalida as exc:
                messages.error(request, str(exc))
            return _voltar_declaracao(declaracao)
        if request.POST.get("etapa_continuar"):
            try:
                atual = int(request.POST.get("etapa_continuar"))
            except ValueError:
                atual = etapa_visivel(declaracao)
            erros = pendencias_ate(declaracao, atual)
            if erros:
                for erro in erros:
                    messages.error(request, erro)
                return _voltar_declaracao(
                    declaracao, ANCORAS_ETAPA.get(etapa_visivel(declaracao), "passo-plano")
                )
            nova = min(5, max(int(declaracao.etapa or 1), atual + 1))
            if nova != declaracao.etapa:
                declaracao.etapa = nova
                declaracao.save(update_fields=["etapa"])
            return _voltar_declaracao(declaracao, ANCORAS_ETAPA.get(nova, "passo-plano"))
        messages.success(request, "Declaração salva.")
        return _voltar_declaracao(declaracao, ANCORAS_ETAPA.get(etapa_visivel(declaracao), "passo-plano"))

    titular = declaracao.titular
    liberada = etapa_visivel(declaracao)
    reposicao = obter_reposicao(declaracao)
    if reposicao:
        sincronizar_etapa(reposicao)
    trilha = [
        {
            "num": num,
            "rotulo": rotulo,
            "ancora": ANCORAS_ETAPA[num],
            "estado": "feita" if num < liberada else ("atual" if num == liberada else "bloqueada"),
        }
        for num, rotulo in ETAPAS
    ]
    return render(
        request,
        "declaracoes/formulario.html",
        {
            "declaracao": declaracao,
            "form": form,
            "dependente_form": DependenteForm(),
            "meses": MESES,
            "beneficiarios": declaracao.beneficiarios.prefetch_related("mensalidades"),
            "mostra_21_24": tem_dependente_21_24(declaracao),
            "pendencias_docs": pendencias_submissao(declaracao) if declaracao.editavel else [],
            "titular_nascimento": titular.nascimento.strftime("%d/%m/%Y") if titular and titular.nascimento else "",
            "tipos_comprovante": TIPOS_COMPROVANTE,
            "comprovantes_anexados": comprovantes_mensais(declaracao),
            "cobertura_meses": cobertura_por_mes(declaracao),
            "etapa_liberada": liberada,
            "trilha": trilha,
            "memoria": declaracao.memoria_vigente(),
            "reposicao": reposicao,
            "formas_pagamento": FORMAS_PAGAMENTO,
            "tipos_manifestacao": TIPOS_MANIFESTACAO,
        },
    )


@login_required
@require_POST
def manifestar_reposicao(request, pk):
    declaracao = _declaracao_do_usuario(request, pk)
    reposicao = obter_reposicao(declaracao)
    if reposicao is None:
        messages.error(request, "Não há reposição ao erário nesta declaração.")
        return _voltar_declaracao(declaracao, "passo-enviar")
    try:
        registrar_manifestacao(
            reposicao,
            ciencia=request.POST.get("ciencia") == "1",
            tipo=request.POST.get("tipo_manifestacao", ""),
            texto=request.POST.get("texto_manifestacao", ""),
            forma=request.POST.get("forma_pagamento", ""),
            parcelas=request.POST.get("qtd_parcelas"),
        )
        messages.success(request, "Manifestação registrada.")
    except ValidacaoInvalida as exc:
        messages.error(request, str(exc))
    return _voltar_declaracao(declaracao, "passo-enviar")


@login_required
@require_POST
def adicionar_dependente_view(request, pk):
    declaracao = _declaracao_do_usuario(request, pk)
    form = DependenteForm(request.POST)
    if form.is_valid() and declaracao.editavel:
        adicionar_dependente(
            declaracao,
            form.cleaned_data["nome"],
            form.cleaned_data["nascimento"],
            form.cleaned_data["parentesco"],
        )
        messages.success(request, "Dependente incluído.")
    else:
        messages.error(request, "Não foi possível incluir o dependente. Use a data em dd/mm/aaaa.")
    return _voltar_declaracao(declaracao, ANCORA_DEPENDENTES)


@login_required
@require_POST
def remover_dependente(request, pk, dep_pk):
    declaracao = _declaracao_do_usuario(request, pk)
    dep = get_object_or_404(BeneficiarioDeclarado, pk=dep_pk, declaracao=declaracao, tipo="dependente")
    if declaracao.editavel:
        dep.delete()
        messages.success(request, "Dependente removido.")
    return _voltar_declaracao(declaracao, ANCORA_DEPENDENTES)


@login_required
@require_POST
def enviar_anexo(request, pk):
    declaracao = _declaracao_do_usuario(request, pk)
    tipo = request.POST.get("tipo") or "comprovante"
    if tipo not in {valor for valor, _rotulo in TIPOS_ANEXO}:
        tipo = "comprovante"
    ancora = request.POST.get("ancora") or ANCORAS_ANEXO.get(tipo, ANCORA_COMPROVANTES)
    if not declaracao.editavel:
        return _voltar_declaracao(declaracao, ancora)
    arquivos = request.FILES.getlist("arquivo")
    if not arquivos:
        messages.error(request, "Selecione ao menos um arquivo para anexar.")
        return _voltar_declaracao(declaracao, ancora)
    meses = request.POST.getlist("meses")
    if tipo in TIPOS_COMPROVANTE and not meses:
        messages.error(request, "Marque ao menos um mês para o comprovante.")
        return _voltar_declaracao(declaracao, ancora)
    descricao = (request.POST.get("descricao") or "").strip()
    enviados = 0
    try:
        for arquivo in arquivos:
            registrar_anexo(declaracao, arquivo, tipo, meses, descricao=descricao)
            enviados += 1
    except DeclaracaoInvalida as exc:
        messages.error(request, str(exc))
        return _voltar_declaracao(declaracao, ancora)
    if enviados == 1:
        messages.success(request, "Arquivo anexado.")
    else:
        messages.success(request, f"{enviados} arquivos anexados.")
    return _voltar_declaracao(declaracao, ancora)


@login_required
@require_POST
def excluir_anexo(request, pk, anexo_pk):
    declaracao = _declaracao_do_usuario(request, pk)
    anexo = get_object_or_404(Anexo, pk=anexo_pk, declaracao=declaracao)
    ancora = request.POST.get("ancora") or ANCORAS_ANEXO.get(anexo.tipo, ANCORA_COMPROVANTES)
    if declaracao.editavel:
        anexo.delete()
        messages.success(request, "Anexo removido.")
    return _voltar_declaracao(declaracao, ancora)
