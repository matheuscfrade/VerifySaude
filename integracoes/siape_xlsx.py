"""Leitura das planilhas oficiais de ficha financeira e per capita SIAPE."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from nucleo.datas import parse_data
from nucleo.money import parse_money
from .rubricas import RUBRICA_PER_CAPITA, normalizar_rubrica

MESES_ABREV = {
    "jan": 1,
    "fev": 2,
    "mar": 3,
    "abr": 4,
    "mai": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "set": 9,
    "out": 10,
    "nov": 11,
    "dez": 12,
}

LAYOUT_MODELO = "modelo"
LAYOUT_FICHA_SERVIDOR = "ficha_servidor"
LAYOUT_FICHA_PENSIONISTA = "ficha_pensionista"
LAYOUT_PER_CAPITA_SERVIDOR = "per_capita_servidor"
LAYOUT_PER_CAPITA_PENSIONISTA = "per_capita_pensionista"

ORDEM_IMPORTACAO = {
    LAYOUT_MODELO: 0,
    LAYOUT_PER_CAPITA_SERVIDOR: 1,
    LAYOUT_PER_CAPITA_PENSIONISTA: 1,
    LAYOUT_FICHA_SERVIDOR: 2,
    LAYOUT_FICHA_PENSIONISTA: 2,
}


@dataclass
class Identidade:
    nome: str = ""
    nascimento: date | None = None
    cpf: str = ""
    siape: str = ""

    def vazia(self) -> bool:
        return not (self.nome or self.cpf or self.siape)


@dataclass
class FolhaMensal:
    competencia: date
    remuneracao: Decimal | None = None
    per_capita_recebido: Decimal | None = None
    identidade: Identidade = field(default_factory=Identidade)
    origem: str = ""
    linha: int = 0


def _sem_acento(texto: str) -> str:
    nfd = unicodedata.normalize("NFD", texto)
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn")


def normalizar_nome(valor) -> str:
    texto = _sem_acento(str(valor or "").upper())
    return " ".join(texto.split())


def normalizar_cpf(valor) -> str:
    if valor is None or valor == "":
        return ""
    if isinstance(valor, float):
        valor = int(valor)
    digitos = re.sub(r"\D", "", str(valor))
    if not digitos:
        return ""
    return digitos.zfill(11)[-11:]


def normalizar_siape(valor) -> str:
    if valor is None or valor == "":
        return ""
    if isinstance(valor, float):
        valor = int(valor)
    texto = str(valor).strip()
    if texto.endswith(".0") and texto[:-2].isdigit():
        texto = texto[:-2]
    return texto


def _celulas_texto(row) -> list[str]:
    return [str(c or "").strip() for c in (row or ())]


def _texto_planilha(linhas: list) -> str:
    partes = []
    for row in linhas[:6]:
        partes.extend(_celulas_texto(row))
    return _sem_acento(" | ".join(p.upper() for p in partes if p))


def ano_do_contexto(nome_arquivo: str, linhas: list) -> int | None:
    for row in linhas[:6]:
        for cel in row or ():
            achado = re.search(r"(20\d{2})", str(cel or ""))
            if achado:
                return int(achado.group(1))
    achado = re.search(r"(20\d{2})", nome_arquivo or "")
    if achado:
        return int(achado.group(1))
    try:
        from exercicios.services import obter_exercicio_corrente

        exercicio = obter_exercicio_corrente()
        if exercicio:
            return exercicio.ano
    except Exception:  # noqa: BLE001
        pass
    return None


def parse_mes_rotulo(valor, ano_padrao: int | None) -> tuple[int, int] | None:
    texto = _sem_acento(str(valor or "").strip().lower())
    if not texto or texto in {"total", "mes", "mes base", "rubrica"}:
        return None
    ano = ano_padrao
    achado_ano = re.search(r"(20\d{2})", texto)
    if achado_ano:
        ano = int(achado_ano.group(1))
        texto = texto.replace(achado_ano.group(1), "").strip()
    chave = texto[:3]
    mes = MESES_ABREV.get(chave)
    if not mes or not ano:
        return None
    return ano, mes


def detectar_layout(linhas: list) -> str:
    if not linhas:
        raise ValueError("Planilha vazia.")
    cab = [str(c).strip().lower() if c is not None else "" for c in linhas[0]]
    if {"siape", "competencia", "remuneracao", "per_capita_recebido"}.issubset(set(cab)):
        return LAYOUT_MODELO
    blob = _texto_planilha(linhas)
    if "CPF SERVIDOR" in blob:
        return LAYOUT_PER_CAPITA_SERVIDOR
    if "CPF BENEFICIARIO" in blob or "CPF BENEFICIÁRIO" in _texto_planilha(linhas):
        return LAYOUT_PER_CAPITA_PENSIONISTA
    if "NOME SERVIDOR" in blob and "COD RUBRICA" in blob:
        return LAYOUT_FICHA_SERVIDOR
    if "NOME BENEFICIARIO" in blob or "VINCULO PENSAO" in blob:
        return LAYOUT_FICHA_PENSIONISTA
    raise ValueError(
        "Layout não reconhecido. Envie o modelo simples (siape, competencia, "
        "remuneracao, per_capita_recebido) ou as planilhas oficiais de ficha "
        "financeira / per capita."
    )


def _parece_linha_tipos(row) -> bool:
    textos = [_sem_acento(str(c or "").upper()) for c in (row or ())]
    return any(t.startswith("RENDIM") or t.startswith("DESCONTO") for t in textos)


def _colunas_rendim(row_meses, row_tipos, ano_padrao: int | None) -> list[tuple[int, date]]:
    meses = list(row_meses or ())
    tipos = list(row_tipos or ()) if _parece_linha_tipos(row_tipos) else []
    saida: list[tuple[int, date]] = []
    i = 0
    while i < len(meses):
        parsed = parse_mes_rotulo(meses[i], ano_padrao)
        tipo = _sem_acento(str(tipos[i] or "").strip().upper()) if i < len(tipos) else ""
        if parsed and (not tipo or tipo.startswith("RENDIM")):
            ano, mes = parsed
            saida.append((i, date(ano, mes, 1)))
            prox_tipo = (
                _sem_acento(str(tipos[i + 1] or "").strip().upper()) if i + 1 < len(tipos) else ""
            )
            prox_rotulo = meses[i + 1] if i + 1 < len(meses) else None
            if prox_tipo.startswith("DESCONTO") or (
                prox_rotulo in (None, "") and i + 1 < len(meses)
            ):
                i += 2
                continue
        i += 1
    return saida


def _nascimento(valor):
    if valor in (None, ""):
        return None
    try:
        return parse_data(valor)
    except ValueError:
        if isinstance(valor, datetime):
            return valor.date()
        if isinstance(valor, date):
            return valor
        return None


def _valor_celula(row, indice):
    if indice >= len(row):
        return None
    return row[indice]


def _achar_linha_cabecalho(linhas: list, *marcadores: str) -> int:
    for i, row in enumerate(linhas[:8]):
        blob = _sem_acento(" ".join(_celulas_texto(row)).upper())
        if all(_sem_acento(m.upper()) in blob for m in marcadores):
            return i
    raise ValueError("Não foi possível localizar o cabeçalho da planilha.")


def _indice_coluna(row, *nomes: str) -> int | None:
    celulas = [_sem_acento(c.upper()) for c in _celulas_texto(row)]
    for nome in nomes:
        alvo = _sem_acento(nome.upper())
        for i, cel in enumerate(celulas):
            if cel == alvo or alvo in cel:
                return i
    return None


def _ler_identidade(row, idx_nome, idx_nasc, idx_cpf, idx_siape) -> Identidade:
    siape = normalizar_siape(_valor_celula(row, idx_siape)) if idx_siape is not None else ""
    if siape and (not siape.isdigit() or len(siape) < 5):
        siape = ""
    return Identidade(
        nome=str(_valor_celula(row, idx_nome) or "").strip() if idx_nome is not None else "",
        nascimento=_nascimento(_valor_celula(row, idx_nasc)) if idx_nasc is not None else None,
        cpf=normalizar_cpf(_valor_celula(row, idx_cpf)) if idx_cpf is not None else "",
        siape=siape,
    )


def extrair_oficial(
    linhas: list,
    nome_arquivo: str,
    layout: str,
    remuneratorias: set[str] | None = None,
    per_capita: set[str] | None = None,
) -> list[FolhaMensal]:
    from .rubricas import CODIGOS_REMUNERATORIOS

    if remuneratorias is None:
        remuneratorias = set(CODIGOS_REMUNERATORIOS)
    if per_capita is None:
        per_capita = {RUBRICA_PER_CAPITA}

    cab = _achar_linha_cabecalho(linhas, "COD RUBRICA")
    if cab + 1 >= len(linhas):
        return []
    row_meses = linhas[cab]
    tem_tipos = cab + 1 < len(linhas) and _parece_linha_tipos(linhas[cab + 1])
    row_tipos = linhas[cab + 1] if tem_tipos else []
    inicio_dados = cab + 2 if tem_tipos else cab + 1
    ano = ano_do_contexto(nome_arquivo, linhas)
    colunas = _colunas_rendim(row_meses, row_tipos, ano)
    if not colunas:
        raise ValueError("Nenhuma coluna de mês encontrada na planilha.")

    idx_nome = _indice_coluna(row_meses, "NOME SERVIDOR", "NOME BENEFICIÁRIO", "NOME BENEFICIARIO")
    idx_nasc = _indice_coluna(row_meses, "DATA NASCIMENTO")
    idx_cpf = _indice_coluna(row_meses, "CPF SERVIDOR", "CPF BENEFICIÁRIO", "CPF BENEFICIARIO", "CPF")
    idx_siape = _indice_coluna(row_meses, "SIAPE", "MATRICULA", "MATRÍCULA", "VÍNCULO SERVIDOR")
    idx_cod = _indice_coluna(row_meses, "COD RUBRICA")
    if idx_cod is None:
        raise ValueError("Coluna COD RUBRICA não encontrada.")

    so_per_capita = layout in {LAYOUT_PER_CAPITA_SERVIDOR, LAYOUT_PER_CAPITA_PENSIONISTA}
    codigo_pc = next(iter(per_capita), RUBRICA_PER_CAPITA)
    acumulado: dict[tuple, dict[date, FolhaMensal]] = {}
    atual = Identidade()
    linha_pessoa = inicio_dados + 1

    for i, row in enumerate(linhas[inicio_dados:], start=inicio_dados + 1):
        if not row or all(c in (None, "") for c in row):
            continue
        lida = _ler_identidade(row, idx_nome, idx_nasc, idx_cpf, idx_siape)
        if not lida.vazia():
            atual = lida
            linha_pessoa = i
        if atual.vazia():
            continue
        codigo = normalizar_rubrica(_valor_celula(row, idx_cod))
        if so_per_capita and codigo not in per_capita:
            if codigo and codigo != "00000":
                continue
            codigo = codigo_pc
        if codigo not in remuneratorias and codigo not in per_capita:
            continue
        chave = (atual.siape, atual.cpf, normalizar_nome(atual.nome), atual.nascimento)
        pessoa = acumulado.setdefault(chave, {})
        for col, competencia in colunas:
            bruto = _valor_celula(row, col)
            if bruto in (None, ""):
                valor = Decimal("0.00")
            else:
                try:
                    valor = parse_money(bruto)
                except ValueError:
                    continue
            item = pessoa.get(competencia)
            if item is None:
                item = FolhaMensal(
                    competencia=competencia,
                    remuneracao=None if so_per_capita else Decimal("0.00"),
                    per_capita_recebido=Decimal("0.00"),
                    identidade=atual,
                    origem=f"{layout}:{nome_arquivo}",
                    linha=linha_pessoa,
                )
                pessoa[competencia] = item
            if codigo in per_capita:
                item.per_capita_recebido = (item.per_capita_recebido or Decimal("0.00")) + valor
            elif codigo in remuneratorias and not so_per_capita:
                item.remuneracao = (item.remuneracao or Decimal("0.00")) + valor

    saida: list[FolhaMensal] = []
    for meses in acumulado.values():
        saida.extend(meses.values())
    return saida
