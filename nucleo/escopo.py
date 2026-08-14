"""Regras de visibilidade por tipo de usuário.

- Servidor: só a própria declaração (nas views de declaração).
- GP do campus: só o campus de lotação.
- GP da Reitoria: por padrão a Reitoria; pode escolher outro campus.
- Administrador: vê tudo; pode filtrar por campus.
"""

from nucleo.models import Campus

SIGLA_REITORIA = "REI"


def eh_administrador(usuario) -> bool:
    if hasattr(usuario, "eh_administrador"):
        return bool(usuario.eh_administrador())
    return bool(usuario.is_superuser or usuario.pertence_a("administrador"))


def eh_gp_reitoria(usuario) -> bool:
    return usuario.pertence_a("gp_reitoria")


def pode_escolher_campus(usuario) -> bool:
    return eh_administrador(usuario) or eh_gp_reitoria(usuario)


def campi_para_seletor(usuario):
    if pode_escolher_campus(usuario):
        return Campus.objects.filter(ativo=True).order_by("sigla")
    if usuario.campus_id:
        return Campus.objects.filter(pk=usuario.campus_id)
    return Campus.objects.none()


def campus_reitoria():
    return Campus.objects.filter(sigla=SIGLA_REITORIA).first()


def campus_selecionado(request):
    """Campus efetivo da listagem, ou None = todos."""
    usuario = request.user
    if not pode_escolher_campus(usuario):
        return usuario.campus

    bruto = request.GET.get("campus")
    if bruto == "todos" or (eh_administrador(usuario) and not bruto):
        return None
    if bruto:
        return Campus.objects.filter(pk=bruto).first()
    if eh_gp_reitoria(usuario) and not eh_administrador(usuario):
        return campus_reitoria() or usuario.campus
    return None


def aplica_campus(qs, campus, campo="campus"):
    if campus is None:
        return qs
    return qs.filter(**{campo: campus})
