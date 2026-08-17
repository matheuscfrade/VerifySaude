from datetime import date, datetime
from io import BytesIO

from django.db import transaction
from openpyxl import Workbook, load_workbook

from contas.models import Usuario
from nucleo.money import parse_money
from calculo.models import ValorFolhaImportado
from .models import LoteImportacao
from .seed import classificacao_ativa
from .siape_xlsx import (
    LAYOUT_MODELO,
    ORDEM_IMPORTACAO,
    FolhaMensal,
    detectar_layout,
    extrair_oficial,
    normalizar_cpf,
    normalizar_nome,
    normalizar_siape,
)

COLUNAS_FOLHA = ("siape", "competencia", "remuneracao", "per_capita_recebido", "nome")


def _nomes_compativeis(a: str, b: str) -> bool:
    ta = set(normalizar_nome(a).split())
    tb = set(normalizar_nome(b).split())
    return bool(ta and tb) and (ta <= tb or tb <= ta)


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


class IndiceUsuarios:
    def __init__(self):
        self.por_siape: dict[str, Usuario] = {}
        self.por_cpf: dict[str, Usuario] = {}
        self.por_nome_nasc: dict[tuple[str, date], Usuario] = {}
        qs = Usuario.objects.filter(is_active=True).only(
            "siape", "cpf", "nome", "nome_social", "first_name", "last_name", "data_nascimento"
        )
        for usuario in qs:
            self.por_siape[normalizar_siape(usuario.siape)] = usuario
            cpf = normalizar_cpf(usuario.cpf)
            if cpf:
                self.por_cpf[cpf] = usuario
            if usuario.data_nascimento:
                for nome in (
                    usuario.nome,
                    usuario.nome_social,
                    usuario.get_full_name(),
                    usuario.nome_exibicao(),
                ):
                    chave = normalizar_nome(nome)
                    if chave:
                        self.por_nome_nasc[(chave, usuario.data_nascimento)] = usuario

    def resolver(self, identidade) -> Usuario | None:
        siape = normalizar_siape(identidade.siape)
        if siape and siape in self.por_siape:
            return self.por_siape[siape]
        cpf = normalizar_cpf(identidade.cpf)
        if cpf and cpf in self.por_cpf:
            return self.por_cpf[cpf]
        nome = normalizar_nome(identidade.nome)
        if nome and identidade.nascimento:
            direto = self.por_nome_nasc.get((nome, identidade.nascimento))
            if direto:
                return direto
            for (cadastrado, nasc), usuario in self.por_nome_nasc.items():
                if nasc == identidade.nascimento and _nomes_compativeis(cadastrado, nome):
                    return usuario
        return None


def _gravar_linha(item: FolhaMensal, usuario: Usuario, origem: str) -> None:
    atual, _criada = ValorFolhaImportado.objects.get_or_create(
        siape=usuario.siape,
        competencia=item.competencia,
        defaults={
            "remuneracao": item.remuneracao if item.remuneracao is not None else 0,
            "per_capita_recebido": (
                item.per_capita_recebido if item.per_capita_recebido is not None else 0
            ),
            "nome": item.identidade.nome or usuario.nome_exibicao(),
            "origem": origem,
        },
    )
    mudou = False
    if item.remuneracao is not None and atual.remuneracao != item.remuneracao:
        atual.remuneracao = item.remuneracao
        mudou = True
    if (
        item.per_capita_recebido is not None
        and atual.per_capita_recebido != item.per_capita_recebido
    ):
        atual.per_capita_recebido = item.per_capita_recebido
        mudou = True
    nome = item.identidade.nome or usuario.nome_exibicao()
    if nome and atual.nome != nome:
        atual.nome = nome
        mudou = True
    if atual.origem != origem:
        atual.origem = origem
        mudou = True
    if mudou:
        atual.save()


def _importar_modelo(header, linhas, nome_arquivo: str, usuario) -> LoteImportacao:
    faltando = [c for c in COLUNAS_FOLHA if c != "nome" and c not in header]
    if faltando:
        raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(faltando)}")
    erros = []
    ok = 0
    origem = f"modelo:{nome_arquivo}"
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
        erros=erros[:200],
    )


@transaction.atomic
def importar_arquivo(arquivo, nome_arquivo: str, usuario) -> LoteImportacao:
    wb = load_workbook(arquivo, data_only=True)
    linhas = list(wb.active.iter_rows(values_only=True))
    if not linhas:
        raise ValueError("Planilha vazia.")
    layout = detectar_layout(linhas)
    if layout == LAYOUT_MODELO:
        header = [str(c).strip().lower() if c is not None else "" for c in linhas[0]]
        return _importar_modelo(header, linhas[1:], nome_arquivo, usuario)

    remuneratorias, per_capita = classificacao_ativa()
    extraidas = extrair_oficial(linhas, nome_arquivo, layout, remuneratorias, per_capita)
    indice = IndiceUsuarios()
    erros = []
    ok = 0
    origem = f"{layout}:{nome_arquivo}"
    if not extraidas:
        erros.append(
            {
                "linha": 0,
                "erro": (
                    "Nenhuma pessoa identificável. Confira se nome, CPF ou SIAPE "
                    "estão preenchidos e se a pessoa existe no cadastro."
                ),
            }
        )
    vistos = set()
    for item in extraidas:
        usuario_folha = indice.resolver(item.identidade)
        if usuario_folha is None:
            chave = (
                item.identidade.siape,
                item.identidade.cpf,
                normalizar_nome(item.identidade.nome),
                item.identidade.nascimento,
            )
            if chave in vistos:
                continue
            vistos.add(chave)
            quem = (
                item.identidade.siape
                or (f"CPF {item.identidade.cpf[-4:]}" if item.identidade.cpf else "")
                or item.identidade.nome
                or "sem identificação"
            )
            erros.append(
                {
                    "linha": item.linha,
                    "erro": f"Pessoa não encontrada no cadastro ({quem}).",
                }
            )
            continue
        try:
            _gravar_linha(item, usuario_folha, origem)
            ok += 1
        except Exception as exc:  # noqa: BLE001
            erros.append({"linha": item.linha, "erro": str(exc)})

    return LoteImportacao.objects.create(
        tipo="folha",
        arquivo_nome=nome_arquivo,
        importado_por=usuario,
        linhas_ok=ok,
        linhas_erro=len(erros),
        erros=erros[:200],
    )


def importar_folha(arquivo, nome_arquivo: str, usuario) -> LoteImportacao:
    return importar_arquivo(arquivo, nome_arquivo, usuario)


def ordem_arquivos(arquivos) -> list:
    def chave(arq):
        try:
            wb = load_workbook(arq, data_only=True, read_only=True)
            amostra = []
            for i, row in enumerate(wb.active.iter_rows(values_only=True)):
                amostra.append(row)
                if i >= 6:
                    break
            wb.close()
            arq.seek(0)
            return ORDEM_IMPORTACAO.get(detectar_layout(amostra), 9)
        except Exception:  # noqa: BLE001
            try:
                arq.seek(0)
            except Exception:  # noqa: BLE001
                pass
            return 9

    return sorted(list(arquivos), key=chave)
