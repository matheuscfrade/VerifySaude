from datetime import date
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from calculo.engine import (
    BeneficiarioCompetencia,
    CompetenciaInput,
    FaixaPerCapita as FaixaEngine,
    TabelaVigente,
    calcular,
)
from calculo.models import MemoriaCalculo, TabelaPerCapita, ValorFolhaImportado
from declaracoes.models import Declaracao
from declaracoes.regras import dependente_entra_no_calculo
from validacao.reposicao import abrir_reposicao, invalidar_reposicao
from validacao.services import ValidacaoInvalida


class CalculoInvalido(Exception):
    pass


def tabelas_vigentes() -> list[TabelaVigente]:
    tabelas = []
    qs = TabelaPerCapita.objects.prefetch_related("faixas").all()
    for tabela in qs:
        faixas = tuple(
            FaixaEngine(
                idade_min=f.idade_min,
                idade_max=f.idade_max,
                remuneracao_min=f.remuneracao_min,
                remuneracao_max=f.remuneracao_max,
                valor=f.valor,
            )
            for f in tabela.faixas.all()
        )
        if faixas:
            tabelas.append(
                TabelaVigente(
                    vigencia_inicio=tabela.vigencia_inicio,
                    vigencia_fim=tabela.vigencia_fim,
                    fundamento_legal=tabela.fundamento_legal,
                    faixas=faixas,
                )
            )
    if not tabelas:
        raise CalculoInvalido(
            "Não há tabela per capita cadastrada. Importe ou cadastre uma tabela vigente."
        )
    return tabelas


def _folha_do_servidor(siape: str, ano: int) -> dict[int, ValorFolhaImportado]:
    inicio = date(ano, 1, 1)
    fim = date(ano, 12, 1)
    linhas = ValorFolhaImportado.objects.filter(
        siape=siape, competencia__gte=inicio, competencia__lte=fim
    )
    return {linha.competencia.month: linha for linha in linhas}


@transaction.atomic
def calcular_declaracao(declaracao: Declaracao, usuario=None) -> MemoriaCalculo:
    if declaracao.status != "conferida":
        raise CalculoInvalido(
            "O cálculo só pode ser gerado após encerrar a conferência. "
            "Para uma nova versão, devolva a declaração e refaça a conferência."
        )
    pendencias = declaracao.beneficiarios.filter(
        mensalidades__status_conferencia__in=["pendente", "divergente"]
    )
    if pendencias.exists():
        raise ValidacaoInvalida("Ainda há mensalidades sem conferência.")

    ano = declaracao.exercicio.ano
    folha = _folha_do_servidor(declaracao.servidor.siape, ano)
    beneficiarios = list(declaracao.beneficiarios.prefetch_related("mensalidades"))
    entradas: list[CompetenciaInput] = []
    for mes in range(1, 13):
        linha_folha = folha.get(mes)
        remuneracao = linha_folha.remuneracao if linha_folha else Decimal("0")
        recebido = linha_folha.per_capita_recebido if linha_folha else None
        bens = []
        for beneficiario in beneficiarios:
            if not beneficiario.nascimento:
                continue
            if not dependente_entra_no_calculo(declaracao, beneficiario, mes):
                continue
            mensalidade = next((m for m in beneficiario.mensalidades.all() if m.mes == mes), None)
            valor = mensalidade.valor if mensalidade else Decimal("0")
            bens.append(
                BeneficiarioCompetencia(
                    nome=beneficiario.nome,
                    tipo=beneficiario.tipo,
                    nascimento=beneficiario.nascimento,
                    mensalidade=valor,
                )
            )
        if bens:
            entradas.append(
                CompetenciaInput(
                    ano=ano,
                    mes=mes,
                    remuneracao=remuneracao,
                    recebido_total=recebido,
                    beneficiarios=bens,
                )
            )

    resultado = calcular(entradas, tabelas_vigentes())
    versao = (declaracao.memorias.order_by("-versao").values_list("versao", flat=True).first() or 0) + 1
    tipo = "aprovado" if resultado.valor_a_ressarcir >= 0 else "reposicao"
    memoria = MemoriaCalculo.objects.create(
        declaracao=declaracao,
        versao=versao,
        valor_a_ressarcir=resultado.valor_a_ressarcir,
        usou_tabelado_como_recebido=resultado.usou_tabelado_como_recebido,
        linhas=[
            {
                "ano": l.ano,
                "mes": l.mes,
                "beneficiario": l.beneficiario,
                "tipo": l.tipo,
                "idade": l.idade,
                "remuneracao": str(l.remuneracao),
                "tabelado": str(l.tabelado),
                "recebido": str(l.recebido),
                "mensalidade": str(l.mensalidade),
                "devido": str(l.devido),
                "acerto": str(l.acerto),
                "fundamento": l.fundamento,
            }
            for l in resultado.linhas
        ],
        emitida_por=usuario,
        tipo_parecer=tipo,
    )
    declaracao.status = "calculada"
    declaracao.calculada_em = timezone.now()
    declaracao.save(update_fields=["status", "calculada_em", "atualizado_em"])
    return memoria


def emitir_parecer(declaracao: Declaracao) -> MemoriaCalculo:
    if declaracao.status != "calculada":
        raise CalculoInvalido(
            "O parecer só pode ser emitido após o cálculo, e apenas uma vez. "
            "Para um novo parecer, devolva a declaração e refaça a conferência."
        )
    memoria = declaracao.memorias.order_by("-versao").first()
    if not memoria:
        raise CalculoInvalido("Calcule a memória antes de emitir o parecer.")
    if memoria.valor_a_ressarcir < 0:
        declaracao.status = "ressarcimento_pendente"
        declaracao.parecer_em = timezone.now()
        declaracao.save(update_fields=["status", "parecer_em", "atualizado_em"])
        abrir_reposicao(declaracao)
    else:
        declaracao.status = "concluida"
        declaracao.parecer_em = timezone.now()
        declaracao.save(update_fields=["status", "parecer_em", "atualizado_em"])
        invalidar_reposicao(declaracao)
    return memoria
