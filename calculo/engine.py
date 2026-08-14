"""Motor puro de cálculo da quitação de saúde.

Sem I/O e sem Django. Espelha a planilha oficial e o processo SEI 2025.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable, Sequence

CENTAVO = Decimal("0.01")
ZERO = Decimal("0.00")


def _q(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def idade_em(nascimento: date, referencia: date) -> int:
    """Idade civil na data de referência (último dia da competência)."""
    if referencia < nascimento:
        return 0
    anos = referencia.year - nascimento.year
    if (referencia.month, referencia.day) < (nascimento.month, nascimento.day):
        anos -= 1
    return max(anos, 0)


def ultimo_dia(ano: int, mes: int) -> date:
    return date(ano, mes, calendar.monthrange(ano, mes)[1])


@dataclass(frozen=True)
class FaixaPerCapita:
    idade_min: int
    idade_max: int
    remuneracao_min: Decimal
    remuneracao_max: Decimal | None
    valor: Decimal


@dataclass(frozen=True)
class TabelaVigente:
    vigencia_inicio: date
    vigencia_fim: date | None
    fundamento_legal: str
    faixas: tuple[FaixaPerCapita, ...]

    def cobre(self, competencia: date) -> bool:
        if competencia < self.vigencia_inicio:
            return False
        if self.vigencia_fim is None:
            return True
        return competencia <= self.vigencia_fim

    def lookup(self, remuneracao: Decimal, idade: int) -> Decimal:
        if remuneracao <= 0:
            return ZERO
        for faixa in self.faixas:
            if not (faixa.idade_min <= idade <= faixa.idade_max):
                continue
            if remuneracao < faixa.remuneracao_min:
                continue
            if faixa.remuneracao_max is not None and remuneracao > faixa.remuneracao_max:
                continue
            return _q(faixa.valor)
        raise ValueError(
            f"Nenhuma faixa per capita para idade={idade} remuneração={remuneracao}"
        )


@dataclass(frozen=True)
class BeneficiarioCompetencia:
    nome: str
    tipo: str
    nascimento: date
    mensalidade: Decimal


@dataclass(frozen=True)
class CompetenciaInput:
    ano: int
    mes: int
    remuneracao: Decimal
    beneficiarios: Sequence[BeneficiarioCompetencia]
    recebido_total: Decimal | None = None


@dataclass(frozen=True)
class LinhaCalculo:
    ano: int
    mes: int
    beneficiario: str
    tipo: str
    idade: int
    remuneracao: Decimal
    tabelado: Decimal
    recebido: Decimal
    mensalidade: Decimal
    devido: Decimal
    acerto: Decimal
    fundamento: str


@dataclass
class MemoriaCalculo:
    linhas: list[LinhaCalculo] = field(default_factory=list)
    usou_tabelado_como_recebido: bool = False

    @property
    def valor_a_ressarcir(self) -> Decimal:
        return _q(sum((linha.acerto for linha in self.linhas), ZERO))


def tabela_para(competencia: date, tabelas: Iterable[TabelaVigente]) -> TabelaVigente:
    vigentes = [t for t in tabelas if t.cobre(competencia)]
    if not vigentes:
        raise ValueError(f"Não há tabela per capita vigente em {competencia.isoformat()}")
    vigentes.sort(key=lambda t: t.vigencia_inicio, reverse=True)
    return vigentes[0]


def calcular(
    competencias: Sequence[CompetenciaInput],
    tabelas: Sequence[TabelaVigente],
) -> MemoriaCalculo:
    memoria = MemoriaCalculo()
    for competencia in competencias:
        referencia = ultimo_dia(competencia.ano, competencia.mes)
        tabela = tabela_para(referencia, tabelas)
        linhas_mes: list[LinhaCalculo] = []
        for beneficiario in competencia.beneficiarios:
            idade = idade_em(beneficiario.nascimento, referencia)
            tabelado = tabela.lookup(competencia.remuneracao, idade)
            devido = min(_q(beneficiario.mensalidade), tabelado)
            linhas_mes.append(
                LinhaCalculo(
                    ano=competencia.ano,
                    mes=competencia.mes,
                    beneficiario=beneficiario.nome,
                    tipo=beneficiario.tipo,
                    idade=idade,
                    remuneracao=_q(competencia.remuneracao),
                    tabelado=tabelado,
                    recebido=ZERO,
                    mensalidade=_q(beneficiario.mensalidade),
                    devido=devido,
                    acerto=ZERO,
                    fundamento=tabela.fundamento_legal,
                )
            )

        if competencia.recebido_total is None:
            recebido_total = _q(sum((l.tabelado for l in linhas_mes), ZERO))
            memoria.usou_tabelado_como_recebido = True
        else:
            recebido_total = _q(competencia.recebido_total)

        devido_total = _q(sum((l.devido for l in linhas_mes), ZERO))
        acerto_mes = _q(devido_total - recebido_total)

        # Rateia o recebido/acerto no titular quando há um único valor mensal da folha.
        # Com um beneficiário, acerto = devido − recebido (regra da planilha).
        if len(linhas_mes) == 1:
            unica = linhas_mes[0]
            linhas_mes[0] = LinhaCalculo(
                **{
                    **unica.__dict__,
                    "recebido": recebido_total,
                    "acerto": acerto_mes,
                }
            )
        else:
            restante = recebido_total
            for i, linha in enumerate(linhas_mes):
                if i == len(linhas_mes) - 1:
                    recebido_b = restante
                else:
                    recebido_b = linha.tabelado
                    restante = _q(restante - recebido_b)
                linhas_mes[i] = LinhaCalculo(
                    **{
                        **linha.__dict__,
                        "recebido": recebido_b,
                        "acerto": _q(linha.devido - recebido_b),
                    }
                )
        memoria.linhas.extend(linhas_mes)
    return memoria
