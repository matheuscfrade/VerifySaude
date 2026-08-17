from django.utils import timezone

from declaracoes.models import Declaracao, MensalidadeMensal


class ValidacaoInvalida(Exception):
    pass


def assumir(declaracao: Declaracao) -> Declaracao:
    if declaracao.status == "submetida":
        declaracao.status = "em_conferencia"
        declaracao.save(update_fields=["status", "atualizado_em"])
    return declaracao


def salvar_conferencia(declaracao: Declaracao, itens: list[dict]) -> Declaracao:
    if declaracao.status not in {"submetida", "em_conferencia"}:
        raise ValidacaoInvalida("A declaração não está em conferência.")
    assumir(declaracao)
    for item in itens:
        MensalidadeMensal.objects.filter(
            pk=item["id"], beneficiario__declaracao=declaracao
        ).update(
            status_conferencia=item["status_conferencia"],
            nota_gp=item.get("nota_gp", ""),
        )
    return declaracao


def mensalidades_a_conferir(declaracao):
    return MensalidadeMensal.objects.filter(beneficiario__declaracao=declaracao)


def conferencia_pronta(declaracao) -> bool:
    return not mensalidades_a_conferir(declaracao).exclude(status_conferencia="ok").exists()


def marcar_todos_ok(declaracao: Declaracao) -> Declaracao:
    if declaracao.status not in {"submetida", "em_conferencia"}:
        raise ValidacaoInvalida("A declaração não está em conferência.")
    assumir(declaracao)
    mensalidades_a_conferir(declaracao).update(status_conferencia="ok")
    return declaracao


def finalizar_conferencia(declaracao: Declaracao) -> Declaracao:
    if declaracao.status not in {"submetida", "em_conferencia"}:
        raise ValidacaoInvalida("A declaração não está em conferência.")
    if not conferencia_pronta(declaracao):
        raise ValidacaoInvalida(
            "Há mês pendente ou divergente. Conclua a conferência ou devolva ao servidor."
        )
    declaracao.status = "conferida"
    declaracao.conferida_em = timezone.now()
    declaracao.save()
    return declaracao


def devolver(declaracao: Declaracao, motivo: str) -> Declaracao:
    if declaracao.status not in {
        "submetida",
        "em_conferencia",
        "conferida",
        "calculada",
        "concluida",
        "ressarcimento_pendente",
        "reposicao_quitada",
    }:
        raise ValidacaoInvalida("Esta declaração não pode ser reaberta neste status.")
    if not motivo.strip():
        raise ValidacaoInvalida("Informe o motivo da devolução.")
    from validacao.reposicao import invalidar_reposicao

    invalidar_reposicao(declaracao)
    declaracao.status = "devolvida"
    declaracao.observacao_devolucao = motivo.strip()
    declaracao.save()
    return declaracao
