from datetime import date
from io import BytesIO

from openpyxl import Workbook, load_workbook

from nucleo.datas import parse_data
from nucleo.money import parse_money
from .models import FaixaPerCapita, TabelaPerCapita

COLUNAS_FAIXA = ("idade_min", "idade_max", "remuneracao_min", "remuneracao_max", "valor")

_ALIASES = {
    "idade_min": {"idade_min", "idade min", "idade mínima", "idade minima"},
    "idade_max": {"idade_max", "idade max", "idade máxima", "idade maxima"},
    "remuneracao_min": {"remuneracao_min", "remuneração_min", "remuneracao min", "renda min", "rem min"},
    "remuneracao_max": {"remuneracao_max", "remuneração_max", "remuneracao max", "renda max", "rem max"},
    "valor": {"valor", "valor per capita", "per capita", "valor_per_capita"},
}


def modelo_xlsx() -> bytes:
    wb = Workbook()
    meta = wb.active
    meta.title = "dados"
    meta.append(["campo", "valor"])
    meta.append(["fundamento_legal", "Portaria …"])
    meta.append(["vigencia_inicio", "01/05/2024"])
    meta.append(["vigencia_fim", ""])
    faixas = wb.create_sheet("faixas")
    faixas.append(list(COLUNAS_FAIXA))
    faixas.append([0, 18, 0, 3000, 0])
    faixas.append([19, 23, 0, 3000, 0])
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def exportar_xlsx(tabela: TabelaPerCapita) -> bytes:
    wb = Workbook()
    meta = wb.active
    meta.title = "dados"
    meta.append(["campo", "valor"])
    meta.append(["fundamento_legal", tabela.fundamento_legal])
    meta.append(["vigencia_inicio", tabela.vigencia_inicio.strftime("%d/%m/%Y")])
    meta.append(
        [
            "vigencia_fim",
            tabela.vigencia_fim.strftime("%d/%m/%Y") if tabela.vigencia_fim else "",
        ]
    )
    faixas = wb.create_sheet("faixas")
    faixas.append(list(COLUNAS_FAIXA))
    for faixa in tabela.faixas.all():
        faixas.append(
            [
                faixa.idade_min,
                faixa.idade_max,
                faixa.remuneracao_min,
                faixa.remuneracao_max,
                faixa.valor,
            ]
        )
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _norm(texto) -> str:
    return str(texto or "").strip().lower().replace("ã", "a").replace("á", "a")


def _mapear_cabecalho(row) -> dict[str, int]:
    mapa = {}
    for i, cel in enumerate(row or ()):
        nome = _norm(cel)
        for campo, aliases in _ALIASES.items():
            if nome in aliases:
                mapa[campo] = i
    return mapa


def _ler_meta(ws) -> dict:
    meta = {}
    for row in ws.iter_rows(values_only=True):
        if not row:
            continue
        chave = _norm(row[0]).replace(" ", "_")
        valor = row[1] if len(row) > 1 else None
        if chave in {"fundamento_legal", "fundamento", "portaria"}:
            meta["fundamento_legal"] = str(valor or "").strip()
        elif chave in {"vigencia_inicio", "inicio", "início"}:
            if valor not in (None, ""):
                meta["vigencia_inicio"] = parse_data(valor)
        elif chave in {"vigencia_fim", "fim"}:
            if valor not in (None, ""):
                meta["vigencia_fim"] = parse_data(valor)
    return meta


def _cel(row, indice):
    if indice is None or indice >= len(row):
        return None
    return row[indice]


def _int(valor, rotulo: str) -> int:
    if valor in (None, ""):
        raise ValueError(f"{rotulo} é obrigatório.")
    return int(valor)


def ler_faixas(ws) -> list[dict]:
    linhas = list(ws.iter_rows(values_only=True))
    cab = None
    mapa = {}
    for i, row in enumerate(linhas):
        mapa = _mapear_cabecalho(row)
        if {"idade_min", "idade_max", "remuneracao_min", "valor"} <= set(mapa):
            cab = i
            break
    if cab is None:
        raise ValueError(
            "Não achei o cabeçalho das faixas. Use as colunas: "
            "idade_min, idade_max, remuneracao_min, remuneracao_max, valor."
        )
    faixas = []
    for n, row in enumerate(linhas[cab + 1 :], start=cab + 2):
        if not row or all(c in (None, "") for c in row):
            continue
        try:
            rem_max = _cel(row, mapa.get("remuneracao_max"))
            faixas.append(
                {
                    "idade_min": _int(_cel(row, mapa["idade_min"]), "idade_min"),
                    "idade_max": _int(_cel(row, mapa["idade_max"]), "idade_max"),
                    "remuneracao_min": parse_money(_cel(row, mapa["remuneracao_min"])),
                    "remuneracao_max": parse_money(rem_max) if rem_max not in (None, "") else None,
                    "valor": parse_money(_cel(row, mapa["valor"])),
                }
            )
        except ValueError as exc:
            raise ValueError(f"Linha {n}: {exc}") from exc
    if not faixas:
        raise ValueError("A planilha não tem nenhuma faixa.")
    return faixas


def importar_tabela(arquivo, *, fundamento="", vigencia_inicio=None, vigencia_fim=None) -> TabelaPerCapita:
    wb = load_workbook(arquivo, data_only=True)
    meta = {}
    if "dados" in wb.sheetnames:
        meta = _ler_meta(wb["dados"])
    else:
        meta = _ler_meta(wb.active)
    ws_faixas = wb["faixas"] if "faixas" in wb.sheetnames else wb.active
    faixas = ler_faixas(ws_faixas)

    fundamento = (fundamento or "").strip() or meta.get("fundamento_legal") or ""
    inicio = vigencia_inicio or meta.get("vigencia_inicio")
    fim = vigencia_fim if vigencia_fim is not None else meta.get("vigencia_fim")
    if not fundamento:
        raise ValueError("Informe o fundamento legal (na tela ou na planilha).")
    if not isinstance(inicio, date):
        raise ValueError("Informe o início da vigência (na tela ou na planilha).")

    tabela, _ = TabelaPerCapita.objects.update_or_create(
        fundamento_legal=fundamento,
        vigencia_inicio=inicio,
        defaults={"vigencia_fim": fim},
    )
    tabela.faixas.all().delete()
    FaixaPerCapita.objects.bulk_create(
        [FaixaPerCapita(tabela=tabela, **faixa) for faixa in faixas]
    )
    return tabela
