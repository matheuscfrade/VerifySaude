from django.conf import settings
from django.db import models


class CampusScopedQuerySet(models.QuerySet):
    """Filtra por campus do usuário, salvo admin e GP da Reitoria."""

    def visiveis_para(self, usuario):
        if not usuario.is_authenticated:
            return self.none()
        # Admin e GP da Reitoria *podem* ver todos; a tela aplica o filtro padrão (Reitoria).
        if usuario.is_superuser or usuario.pertence_a(
            settings.GRUPOS["ADMINISTRADOR"],
            settings.GRUPOS["GP_REITORIA"],
        ):
            return self
        if usuario.campus_id is None:
            return self.none()
        return self.filter(campus=usuario.campus)
