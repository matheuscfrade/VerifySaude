"""Regras de documentos e elegibilidade (IN 496/2025)."""

from calculo.engine import idade_em, ultimo_dia
from nucleo.constants import MESES, MESES_LABEL, PARENTESCOS_21_24, TIPOS_COMPROVANTE


def _ano(declaracao) -> int:
    return declaracao.exercicio.ano


def idades_no_exercicio(nascimento, ano: int) -> list[int]:
    if not nascimento:
        return []
    return [idade_em(nascimento, ultimo_dia(ano, mes)) for mes in range(1, 13)]


def tem_idade_21_24(nascimento, ano: int) -> bool:
    return any(21 <= idade <= 24 for idade in idades_no_exercicio(nascimento, ano))


def dependentes_21_24(declaracao):
    ano = _ano(declaracao)
    return [
        b
        for b in declaracao.beneficiarios.filter(tipo="dependente")
        if b.parentesco in PARENTESCOS_21_24 and tem_idade_21_24(b.nascimento, ano)
    ]


def tem_dependente_21_24(declaracao) -> bool:
    return bool(dependentes_21_24(declaracao))


def tem_anexo(declaracao, *tipos: str) -> bool:
    return declaracao.anexos.filter(tipo__in=tipos).exists()


def comprovantes_mensais(declaracao):
    return list(declaracao.anexos.filter(tipo__in=TIPOS_COMPROVANTE))


def meses_com_mensalidade(declaracao) -> list[int]:
    from .models import MensalidadeMensal

    return sorted(
        set(
            MensalidadeMensal.objects.filter(
                beneficiario__declaracao=declaracao, valor__gt=0
            ).values_list("mes", flat=True)
        )
    )


def meses_descobertos(declaracao) -> list[int]:
    anexos = comprovantes_mensais(declaracao)
    return [
        mes
        for mes in meses_com_mensalidade(declaracao)
        if not any(anexo.cobre_mes(mes) for anexo in anexos)
    ]


def rotulo_meses(meses) -> str:
    return ", ".join(MESES_LABEL[int(mes)] for mes in meses)


def cobertura_por_mes(declaracao) -> list[dict]:
    anexos = comprovantes_mensais(declaracao)
    com_valor = set(meses_com_mensalidade(declaracao))
    itens = []
    for mes, rotulo in MESES:
        cobrindo = [anexo for anexo in anexos if anexo.cobre_mes(mes)]
        itens.append(
            {
                "mes": mes,
                "rotulo": rotulo,
                "qtd": len(cobrindo),
                "coberto": mes in com_valor and bool(cobrindo),
                "com_valor": mes in com_valor,
                "anexos": cobrindo,
            }
        )
    return itens


def painel_conferencia(declaracao) -> dict:
    beneficiarios = list(declaracao.beneficiarios.prefetch_related("mensalidades"))
    meses = []
    for item in cobertura_por_mes(declaracao):
        celulas = []
        for beneficiario in beneficiarios:
            mensalidade = next(
                (m for m in beneficiario.mensalidades.all() if m.mes == item["mes"]),
                None,
            )
            if mensalidade is None:
                continue
            celulas.append({"beneficiario": beneficiario, "mensalidade": mensalidade})
        meses.append({**item, "celulas": celulas})
    docs_caso = [anexo for anexo in declaracao.anexos.all() if anexo.tipo not in TIPOS_COMPROVANTE]
    return {
        "meses": meses,
        "docs_caso": docs_caso,
        "comprovantes": comprovantes_mensais(declaracao),
        "qtd_com_valor": sum(1 for item in meses if item["com_valor"]),
        "qtd_cobertos": sum(1 for item in meses if item["coberto"]),
    }


def dependente_entra_no_calculo(declaracao, beneficiario, mes: int) -> bool:
    if beneficiario.tipo != "dependente":
        return True
    if not beneficiario.nascimento:
        return False
    idade = idade_em(beneficiario.nascimento, ultimo_dia(_ano(declaracao), mes))
    if not (21 <= idade <= 24 and beneficiario.parentesco in PARENTESCOS_21_24):
        return True
    return declaracao.dependente_economico == "sim" and declaracao.estudante_mec == "sim"


ETAPAS = (
    (1, "Plano"),
    (2, "Titular e dependentes"),
    (3, "Mensalidades"),
    (4, "Comprovantes"),
    (5, "Enviar"),
)

ANCORAS_ETAPA = {
    1: "passo-plano",
    2: "passo-dependentes",
    3: "passo-mensalidades",
    4: "passo-comprovantes",
    5: "passo-enviar",
}


def pendencias_etapa(declaracao, etapa: int) -> list[str]:
    erros = []
    if etapa <= 1:
        if not (declaracao.operadora_nome or "").strip():
            erros.append("Informe o plano de saúde contratado.")
        if declaracao.mudanca_plano and not tem_anexo(declaracao, "contrato"):
            erros.append("Houve mudança de plano: anexe o contrato ou termo de adesão do novo plano.")
        if declaracao.exclusao_dependente and not tem_anexo(declaracao, "cancelamento"):
            erros.append("Houve exclusão: anexe o termo de cancelamento.")
    elif etapa == 2:
        titular = declaracao.titular
        if not titular or not (titular.nome or "").strip():
            erros.append("Informe o nome do titular.")
        if not titular or not titular.nascimento:
            erros.append("Informe a data de nascimento do titular.")
        if tem_dependente_21_24(declaracao):
            if declaracao.dependente_economico == "nao_aplica" or declaracao.estudante_mec == "nao_aplica":
                erros.append("Responda as perguntas sobre o dependente de 21 a 24 anos.")
            if declaracao.estudante_mec == "sim" and not tem_anexo(declaracao, "matricula"):
                erros.append(
                    "Há dependente de 21 a 24 anos estudante: anexe o comprovante de matrícula do período."
                )
    elif etapa == 3:
        if not meses_com_mensalidade(declaracao):
            erros.append("Informe ao menos uma mensalidade maior que zero.")
    elif etapa == 4:
        descobertos = meses_descobertos(declaracao)
        if descobertos:
            erros.append(
                "Faltam comprovantes (carta de quitação, demonstrativo, recibo ou boleto pago) para: "
                f"{rotulo_meses(descobertos)}."
            )
        elif not comprovantes_mensais(declaracao):
            erros.append("Anexe ao menos um comprovante de pagamento.")
    return erros


def etapa_visivel(declaracao) -> int:
    if not declaracao.editavel:
        return 5
    return max(1, min(int(declaracao.etapa or 1), 5))


def pendencias_ate(declaracao, etapa: int) -> list[str]:
    erros = []
    for numero in range(1, max(1, int(etapa)) + 1):
        erros.extend(pendencias_etapa(declaracao, numero))
    return erros


def primeira_etapa_incompleta(declaracao) -> int:
    for numero in range(1, 5):
        if pendencias_etapa(declaracao, numero):
            return numero
    return 5


def ajustar_etapa(declaracao) -> int:
    if not declaracao.editavel:
        return etapa_visivel(declaracao)
    limite = primeira_etapa_incompleta(declaracao)
    atual = int(declaracao.etapa or 1)
    if atual > limite:
        declaracao.etapa = limite
        declaracao.save(update_fields=["etapa"])
    return etapa_visivel(declaracao)


def pendencias_submissao(declaracao) -> list[str]:
    erros = []
    if not (declaracao.operadora_nome or "").strip():
        erros.append("Informe o plano de saúde contratado.")
    descobertos = meses_descobertos(declaracao)
    if descobertos:
        erros.append(
            "Faltam comprovantes (carta de quitação, demonstrativo, recibo ou boleto pago) para: "
            f"{rotulo_meses(descobertos)}."
        )
    if declaracao.mudanca_plano and not tem_anexo(declaracao, "contrato"):
        erros.append("Houve mudança de plano: anexe o contrato ou termo de adesão do novo plano.")
    if declaracao.exclusao_dependente and not tem_anexo(declaracao, "cancelamento"):
        erros.append("Houve exclusão: anexe o termo de cancelamento.")
    if tem_dependente_21_24(declaracao) and declaracao.estudante_mec == "sim":
        if not tem_anexo(declaracao, "matricula"):
            erros.append(
                "Há dependente de 21 a 24 anos estudante: anexe o comprovante de matrícula do período."
            )
    return erros


def checklist_gp(declaracao) -> list[dict]:
    descobertos = meses_descobertos(declaracao)
    if descobertos:
        texto_cobertura = f"Faltam comprovantes para: {rotulo_meses(descobertos)}"
    elif meses_com_mensalidade(declaracao):
        texto_cobertura = "Comprovantes cobrem os meses com mensalidade"
    else:
        texto_cobertura = "Sem mensalidade informada para conferir comprovantes"
    itens = [
        {
            "ok": not descobertos,
            "texto": texto_cobertura,
            "alerta": False,
        },
    ]
    if declaracao.possui_coparticipacao:
        itens.append(
            {
                "ok": True,
                "texto": "Plano com coparticipação: conferir se a mensalidade informada está sem coparticipação",
                "alerta": True,
            }
        )
    if declaracao.mudanca_plano:
        itens.append(
            {
                "ok": tem_anexo(declaracao, "contrato"),
                "texto": "Mudança de plano: contrato/termo de adesão do novo plano",
                "alerta": False,
            }
        )
    if declaracao.exclusao_dependente:
        itens.append(
            {
                "ok": tem_anexo(declaracao, "cancelamento"),
                "texto": "Exclusão: termo de cancelamento",
                "alerta": False,
            }
        )
    if tem_dependente_21_24(declaracao):
        if declaracao.estudante_mec == "sim" and declaracao.dependente_economico == "sim":
            itens.append(
                {
                    "ok": tem_anexo(declaracao, "matricula"),
                    "texto": "Dependente 21–24 elegível: comprovante de matrícula",
                    "alerta": False,
                }
            )
        else:
            nomes = ", ".join(d.nome for d in dependentes_21_24(declaracao))
            itens.append(
                {
                    "ok": True,
                    "texto": (
                        f"Dependente(s) 21–24 sem direito ao per capita (não entra no cálculo): {nomes}"
                    ),
                    "alerta": True,
                }
            )
    return itens
