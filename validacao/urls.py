from django.urls import path

from . import views

app_name = "validacao"

urlpatterns = [
    path("", views.fila, name="fila"),
    path("acompanhamento/", views.painel, name="painel"),
    path("<int:pk>/", views.detalhe, name="detalhe"),
    path("<int:pk>/conferir/", views.conferir, name="conferir"),
    path("<int:pk>/todos-ok/", views.todos_ok, name="todos_ok"),
    path("<int:pk>/finalizar/", views.finalizar, name="finalizar"),
    path("<int:pk>/devolver/", views.devolver_view, name="devolver"),
    path("<int:pk>/calcular/", views.calcular_view, name="calcular"),
    path("<int:pk>/emitir/", views.emitir_view, name="emitir"),
    path("<int:pk>/excluir/", views.excluir_declaracao, name="excluir"),
    path("<int:pk>/reposicao/notificar/", views.notificar_reposicao, name="reposicao_notificar"),
    path("<int:pk>/reposicao/homologar/", views.homologar_reposicao, name="reposicao_homologar"),
    path("<int:pk>/reposicao/pagamento/", views.pagamento_reposicao, name="reposicao_pagamento"),
    path(
        "<int:pk>/reposicao/lancamento/<int:lancamento_pk>/excluir/",
        views.excluir_lancamento_view,
        name="reposicao_lancamento_excluir",
    ),
]
