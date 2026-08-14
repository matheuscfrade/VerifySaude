from datetime import date, datetime
from io import BytesIO

from django.db import transaction
from openpyxl import Workbook, load_workbook

from nucleo.money import parse_money
from calculo.models import ValorFolhaImportado
from .models import LoteImportacao

COLUNAS_FOLHA = ("siape", "competencia", "remuneracao", "per_capita_recebido", "nome")


def modelo_xlsx(colunas) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(list(colunas))
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _celulas(ws):
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return [], []
    header = [str(c).strip().lower() if c is not None else "" for c in rows[0]]
    return header, rows[1:]


def _competencia(valor) -> date:
    if isinstance(valor, datetime):
        return date(valor.year, valor.month, 1)
    if isinstance(valor, date):
        return date(valor.year, valor.month, 1)
    texto = str(valor).strip()
    for fmt in ("%Y-%m", "%Y/%m", "%m/%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(texto, fmt)
            return date(dt.year, dt.month, 1)
        except ValueError:
            continue
    raise ValueError(f"Competência inválida: {valor!r}")


@transaction.atomic
def importar_folha(arquivo, nome_arquivo: str, usuario) -> LoteImportacao:
    wb = load_workbook(arquivo, data_only=True)
    header, linhas = _celulas(wb.active)
    faltando = [c for c in COLUNAS_FOLHA if c != "nome" and c not in header]
    if faltando:
        raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(faltando)}")

    erros = []
    ok = 0
    origem = f"arquivo:{nome_arquivo}"
    for i, row in enumerate(linhas, start=2):
        dados = {header[idx]: row[idx] if idx < len(row) else None for idx in range(len(header))}
        if not any(dados.values()):
            continue
        try:
            siape = str(dados["siape"]).strip()
            competencia = _competencia(dados["competencia"])
            ValorFolhaImportado.objects.update_or_create(
                siape=siape,
                competencia=competencia,
                defaults={
                    "remuneracao": parse_money(dados["remuneracao"]),
                    "per_capita_recebido": parse_money(dados["per_capita_recebido"]),
                    "nome": str(dados.get("nome") or ""),
                    "origem": origem,
                },
            )
            ok += 1
        except Exception as exc:  # noqa: BLE001
            erros.append({"linha": i, "erro": str(exc)})

    return LoteImportacao.objects.create(
        tipo="folha",
        arquivo_nome=nome_arquivo,
        importado_por=usuario,
        linhas_ok=ok,
        linhas_erro=len(erros),
        erros=erros,
    )
