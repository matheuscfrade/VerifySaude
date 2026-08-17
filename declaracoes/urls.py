from django.urls import path

from . import views

app_name = "declaracoes"

urlpatterns = [
    path("", views.lista, name="minha"),
    path("iniciar/", views.iniciar, name="iniciar"),
    path("<int:pk>/", views.minha_declaracao, name="detalhe"),
    path("<int:pk>/dependente/", views.adicionar_dependente_view, name="dependente_novo"),
    path("<int:pk>/dependente/<int:dep_pk>/excluir/", views.remover_dependente, name="dependente_excluir"),
    path("<int:pk>/anexo/", views.enviar_anexo, name="anexo_novo"),
    path("<int:pk>/anexo/<int:anexo_pk>/excluir/", views.excluir_anexo, name="anexo_excluir"),
    path("<int:pk>/reposicao/manifestar/", views.manifestar_reposicao, name="reposicao_manifestar"),
]
