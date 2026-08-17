from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from nucleo.constants import EXTENSOES_ANEXO, FORMAS_PAGAMENTO, PRAZO_MANIFESTACAO_DIAS
from nucleo.money import parse_money
from validacao.models import LancamentoReposicao, Reposicao
from validacao.services import ValidacaoInvalida

FORMAS = {codigo for codigo, _rotulo in FORMAS_PAGAMENTO}


def abrir_reposicao(declaracao) -> Reposicao:
    Reposicao.objects.filter(declaracao=declaracao).delete()
    return Reposicao.objects.create(declaracao=declaracao)


def invalidar_reposicao(declaracao) -> None:
    Reposicao.objects.filter(declaracao=declaracao).delete()


def obter_reposicao(declaracao) -> Reposicao | None:
    return getattr(declaracao, "reposicao", None) if hasattr(declaracao, "reposicao") else None


def sincronizar_etapa(reposicao: Reposicao) -> Reposicao:
    efetiva = reposicao.etapa_efetiva()
    if efetiva != reposicao.etapa:
        reposicao.etapa = efetiva
        reposicao.save(update_fields=["etapa", "atualizado_em"])
    return reposicao


def notificar(reposicao: Reposicao, usuario) -> Reposicao:
    if not reposicao.pode_notificar():
        raise ValidacaoInvalida("Esta reposição já foi notificada.")
    hoje = timezone.localdate()
    reposicao.notificado_em = timezone.now()
    reposicao.notificado_por = usuario
    reposicao.prazo_manifestacao = hoje + timedelta(days=PRAZO_MANIFESTACAO_DIAS)
    reposicao.etapa = "aguardando_manifestacao"
    reposicao.save()
    return reposicao


def registrar_manifestacao(
    reposicao: Reposicao,
    *,
    ciencia: bool,
    tipo: str,
    texto: str,
    forma: str,
    parcelas,
) -> Reposicao:
    sincronizar_etapa(reposicao)
    if not reposicao.pode_manifestar():
        raise ValidacaoInvalida("O prazo para manifestação já encerrou ou a etapa não permite envio.")
    if not ciencia:
        raise ValidacaoInvalida("Confirme a ciência da nota técnica para enviar a manifestação.")
    if tipo not in {"aceito", "contestacao"}:
        raise ValidacaoInvalida("Informe se você aceita a reposição ou apresenta contestação.")
    texto = (texto or "").strip()
    if tipo == "contestacao" and not texto:
        raise ValidacaoInvalida("Descreva a contestação.")
    forma = (forma or "").strip()
    if tipo == "aceito":
        if forma not in FORMAS:
            raise ValidacaoInvalida("Escolha a forma de pagamento.")
    elif forma and forma not in FORMAS:
        raise ValidacaoInvalida("Forma de pagamento inválida.")
    qtd = None
    if forma == "folha_parcelada":
        try:
            qtd = int(parcelas)
        except (TypeError, ValueError):
            qtd = 0
        if qtd < 2:
            raise ValidacaoInvalida("No parcelamento, informe ao menos 2 parcelas.")
    reposicao.ciencia = True
    reposicao.tipo_manifestacao = tipo
    reposicao.texto_manifestacao = texto
    reposicao.forma_pagamento = forma
    reposicao.qtd_parcelas = qtd
    reposicao.manifestado_em = timezone.now()
    reposicao.etapa = "manifestacao_recebida"
    reposicao.save()
    return reposicao


def homologar(
    reposicao: Reposicao,
    usuario,
    *,
    observacao: str = "",
    forma: str = "",
    parcelas=None,
    sei_processo: str = "",
) -> Reposicao:
    sincronizar_etapa(reposicao)
    if not reposicao.pode_homologar():
        raise ValidacaoInvalida("A reposição ainda não pode ser homologada.")
    forma = (forma or reposicao.forma_pagamento or "").strip()
    if forma not in FORMAS:
        raise ValidacaoInvalida("Informe a forma de pagamento para homologar.")
    qtd = reposicao.qtd_parcelas
    if forma == "folha_parcelada":
        if parcelas not in (None, ""):
            try:
                qtd = int(parcelas)
            except (TypeError, ValueError):
                qtd = 0
        if not qtd or qtd < 2:
            raise ValidacaoInvalida("No parcelamento, informe ao menos 2 parcelas.")
    else:
        qtd = None
    reposicao.forma_pagamento = forma
    reposicao.qtd_parcelas = qtd
    reposicao.homologada_em = timezone.now()
    reposicao.homologada_por = usuario
    reposicao.observacao_decisao = (observacao or "").strip()
    reposicao.sei_processo = (sei_processo or "").strip()[:40]
    reposicao.etapa = "homologada"
    if forma == "gru":
        reposicao.etapa_pagamento = "gru_orientada"
    else:
        reposicao.etapa_pagamento = "aguardando_lancamento"
    reposicao.save()
    return reposicao


def registrar_lancamento(
    reposicao: Reposicao,
    usuario,
    *,
    competencia: str,
    valor,
    observacao: str = "",
    arquivo=None,
) -> LancamentoReposicao:
    if not reposicao.pode_registrar_pagamento():
        raise ValidacaoInvalida("Registre o pagamento somente depois de homologar.")
    competencia = (competencia or "").strip()
    if not competencia:
        raise ValidacaoInvalida("Informe a competência do desconto (ex.: 07/2026).")
    try:
        valor_dec = parse_money(valor)
    except ValueError as exc:
        raise ValidacaoInvalida("Informe um valor válido para o lançamento.") from exc
    if valor_dec <= 0:
        raise ValidacaoInvalida("O valor do lançamento deve ser maior que zero.")
    saldo = reposicao.saldo()
    if valor_dec > saldo:
        raise ValidacaoInvalida(
            f"O lançamento (R$ {valor_dec}) ultrapassa o saldo a lançar (R$ {saldo})."
        )
    if arquivo is not None:
        nome = getattr(arquivo, "name", "") or "arquivo"
        ext = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
        if ext not in EXTENSOES_ANEXO:
            raise ValidacaoInvalida("Envie o comprovante em PDF, JPG ou PNG.")
        reposicao.comprovante = arquivo
        reposicao.comprovante_nome = nome
    lancamento = LancamentoReposicao.objects.create(
        reposicao=reposicao,
        competencia=competencia[:20],
        valor=valor_dec,
        observacao=(observacao or "").strip()[:255],
        registrado_por=usuario,
    )
    reposicao.competencia_lancamento = competencia[:20]
    if observacao:
        reposicao.pagamento_obs = observacao.strip()
    if reposicao.forma_pagamento == "gru":
        reposicao.etapa_pagamento = (
            "comprovante_recebido" if reposicao.comprovante else "gru_orientada"
        )
    else:
        reposicao.etapa_pagamento = "lancado_folha"
    reposicao.save()
    return lancamento


def excluir_lancamento(lancamento: LancamentoReposicao) -> Reposicao:
    reposicao = lancamento.reposicao
    if reposicao.etapa != "homologada":
        raise ValidacaoInvalida("Só é possível excluir lançamento enquanto a reposição não estiver quitada.")
    lancamento.delete()
    if not reposicao.lancamentos.exists():
        reposicao.competencia_lancamento = ""
        reposicao.etapa_pagamento = (
            "gru_orientada" if reposicao.forma_pagamento == "gru" else "aguardando_lancamento"
        )
        reposicao.save(update_fields=["competencia_lancamento", "etapa_pagamento", "atualizado_em"])
    return reposicao


def registrar_pagamento(
    reposicao: Reposicao,
    usuario,
    *,
    acao: str,
    competencia: str = "",
    observacao: str = "",
    valor=None,
    arquivo=None,
) -> Reposicao:
    if not reposicao.pode_registrar_pagamento():
        raise ValidacaoInvalida("Registre o pagamento somente depois de homologar.")
    acao = (acao or "").strip()
    if acao == "lancar":
        registrar_lancamento(
            reposicao,
            usuario,
            competencia=competencia,
            valor=valor,
            observacao=observacao,
            arquivo=arquivo,
        )
        return reposicao
    if acao == "orientar_gru":
        if reposicao.forma_pagamento != "gru":
            raise ValidacaoInvalida("Esta reposição não é por GRU.")
        reposicao.etapa_pagamento = "gru_orientada"
        if observacao:
            reposicao.pagamento_obs = observacao.strip()
        reposicao.save()
        return reposicao
    if acao == "quitar":
        if not reposicao.pode_quitar():
            raise ValidacaoInvalida(
                f"Não é possível quitar: ainda há saldo a lançar de R$ {reposicao.saldo()}."
            )
        reposicao.etapa_pagamento = "quitado"
        reposicao.quitada_em = timezone.now()
        reposicao.quitada_por = usuario
        reposicao.etapa = "quitada"
        reposicao.save()
        declaracao = reposicao.declaracao
        declaracao.status = "reposicao_quitada"
        declaracao.save(update_fields=["status", "atualizado_em"])
        return reposicao
    raise ValidacaoInvalida("Ação de pagamento não reconhecida.")
