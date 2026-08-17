from django.urls import path

from . import views

app_name = "integracoes"

urlpatterns = [
    path("", views.importar, name="importar"),
    path("modelo/folha.xlsx", views.modelo_folha, name="modelo_folha"),
    path("lote/<int:pk>/excluir/", views.excluir_lote, name="lote_excluir"),
    path("folha/<int:pk>/excluir/", views.excluir_folha, name="folha_excluir"),
    path("folha/siape/", views.excluir_folha_siape, name="folha_excluir_siape"),
]
