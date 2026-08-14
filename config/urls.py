from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("conta/", include("contas.urls")),
    path("declaracao/", include("declaracoes.urls")),
    path("gp/", include("validacao.urls")),
    path("importar/", include("integracoes.urls")),
    path("relatorios/", include("relatorios.urls")),
    path("", include("nucleo.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = "VerifySaúde — IFMG"
admin.site.site_title = "VerifySaúde"
admin.site.index_title = "Administração"
