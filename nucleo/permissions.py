from functools import wraps

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def gp_required(view):
    @wraps(view)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.eh_gp():
            raise PermissionDenied("Acesso restrito à Gestão de Pessoas.")
        return view(request, *args, **kwargs)

    return _wrapped


def cadastro_required(view):
    @wraps(view)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.pode_gerir_cadastros():
            raise PermissionDenied("Acesso restrito aos cadastros institucionais.")
        return view(request, *args, **kwargs)

    return _wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.eh_administrador():
            raise PermissionDenied("Acesso restrito ao administrador.")
        return view(request, *args, **kwargs)

    return _wrapped


def admin_ou_gp_required(view):
    @wraps(view)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.pertence_a(
            settings.GRUPOS["ADMINISTRADOR"],
            settings.GRUPOS["GP_REITORIA"],
            settings.GRUPOS["GP_CAMPUS"],
        ):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return _wrapped
