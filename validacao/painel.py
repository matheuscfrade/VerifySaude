"""Acompanhamento institucional das declarações (GP e administrador)."""

from django.conf import settings
from django.contrib.auth.models import Group
from django.db.models import CharField, Count, Exists, IntegerField, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce

from contas.models import TipoUsuario, Usuario
from declaracoes.models import Declaracao
from nucleo.constants import STATUS_AVALIACAO_VIGENTE, STATUS_DECLARACAO
from nucleo.escopo import aplica_campus

SITUACOES_PAINEL = (("nao_iniciada", "Não iniciada"),) + tuple(STATUS_DECLARACAO)
SITUACOES_LABEL = dict(SITUACOES_PAINEL)

ENVIADAS = frozenset(
    {
        "submetida",
        "em_conferencia",
        "conferida",
        "calculada",
        "concluida",
        "ressarcimento_pendente",
        "reposicao_quitada",
    }
)


def rotulo_avaliacao_painel(status: str | None) -> str:
    if status == "concluida":
        return "Aprovada"
    if status == "reposicao_quitada":
        return "Reposição quitada"
    if status == "ressarcimento_pendente":
        return "Reposição ao erário"
    return "—"


def universo_declarantes(usuario, campus=None):
    declara = TipoUsuario.objects.filter(usuarios=OuterRef("pk"), declara_quitacao=True, ativo=True)
    no_grupo = Group.objects.filter(user=OuterRef("pk"), name=settings.GRUPOS["SERVIDOR"])
    qs = (
        Usuario.objects.filter(is_active=True)
        .filter(Exists(declara) | Exists(no_grupo))
        .select_related("campus")
    )
    if not (usuario.is_superuser or usuario.pertence_a("administrador", "gp_reitoria")):
        if usuario.campus_id:
            qs = qs.filter(campus=usuario.campus)
        else:
            return qs.none()
    return aplica_campus(qs, campus)


def anotar_situacao(qs, exercicio):
    decs = Declaracao.objects.filter(servidor_id=OuterRef("pk"), exercicio=exercicio)
    return qs.annotate(
        dec_id=Subquery(decs.values("pk")[:1], output_field=IntegerField()),
        dec_status=Subquery(decs.values("status")[:1], output_field=CharField()),
        situacao=Coalesce(
            Subquery(decs.values("status")[:1], output_field=CharField()),
            Value("nao_iniciada"),
        ),
    )


def aplicar_filtros(qs, status="", busca="", avaliacao=""):
    if status == "enviadas":
        qs = qs.filter(situacao__in=ENVIADAS)
    elif status:
        qs = qs.filter(situacao=status)
    if avaliacao == "aprovada":
        qs = qs.filter(situacao="concluida")
    elif avaliacao == "reposicao":
        qs = qs.filter(situacao="ressarcimento_pendente")
    elif avaliacao == "quitada":
        qs = qs.filter(situacao="reposicao_quitada")
    elif avaliacao == "sem":
        qs = qs.exclude(situacao__in=STATUS_AVALIACAO_VIGENTE)
    if busca:
        qs = qs.filter(
            Q(siape__icontains=busca)
            | Q(nome__icontains=busca)
            | Q(nome_social__icontains=busca)
            | Q(first_name__icontains=busca)
            | Q(last_name__icontains=busca)
        )
    return qs


def montar_totais(qs) -> dict:
    brutos = {
        row["situacao"]: row["n"]
        for row in qs.values("situacao").annotate(n=Count("pk", distinct=True))
    }
    total = qs.count()
    barras = []
    for codigo, rotulo in SITUACOES_PAINEL:
        n = brutos.get(codigo, 0)
        barras.append(
            {
                "codigo": codigo,
                "rotulo": rotulo,
                "n": n,
                "pct": round((100 * n / total), 1) if total else 0,
            }
        )
    return {
        "total": total,
        "nao_iniciada": brutos.get("nao_iniciada", 0),
        "rascunho": brutos.get("rascunho", 0),
        "devolvida": brutos.get("devolvida", 0),
        "concluida": brutos.get("concluida", 0),
        "ressarcimento_pendente": brutos.get("ressarcimento_pendente", 0),
        "reposicao_quitada": brutos.get("reposicao_quitada", 0),
        "enviadas": sum(brutos.get(codigo, 0) for codigo in ENVIADAS),
        "barras": barras,
    }


def totais_por_campus(qs) -> list[dict]:
    linhas = []
    agrupado = (
        qs.values("campus__sigla")
        .annotate(
            total=Count("pk", distinct=True),
            nao_iniciada=Count("pk", distinct=True, filter=Q(situacao="nao_iniciada")),
            rascunho=Count("pk", distinct=True, filter=Q(situacao="rascunho")),
            enviadas=Count("pk", distinct=True, filter=Q(situacao__in=ENVIADAS)),
            concluida=Count("pk", distinct=True, filter=Q(situacao="concluida")),
            reposicao=Count("pk", distinct=True, filter=Q(situacao="ressarcimento_pendente")),
        )
        .order_by("campus__sigla")
    )
    for row in agrupado:
        total = row["total"] or 0
        linhas.append(
            {
                "sigla": row["campus__sigla"] or "—",
                "total": total,
                "nao_iniciada": row["nao_iniciada"],
                "rascunho": row["rascunho"],
                "enviadas": row["enviadas"],
                "concluida": row["concluida"],
                "reposicao": row["reposicao"],
                "pct_nao_iniciada": round(100 * row["nao_iniciada"] / total, 1) if total else 0,
                "pct_rascunho": round(100 * row["rascunho"] / total, 1) if total else 0,
                "pct_enviadas": round(100 * row["enviadas"] / total, 1) if total else 0,
            }
        )
    return linhas
