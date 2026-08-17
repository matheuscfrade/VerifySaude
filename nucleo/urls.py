from django.urls import path

from calculo import views_cadastro as calculo_cad
from contas import views_cadastro as contas_cad
from exercicios import views as exercicios_cad
from integracoes import views as integracoes_cad

from . import views

app_name = "nucleo"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("cadastros/campi/", views.lista_campi, name="campi"),
    path("cadastros/campi/novo/", views.editar_campus, name="campus_novo"),
    path("cadastros/campi/<int:pk>/", views.editar_campus, name="campus_editar"),
    path("cadastros/campi/<int:pk>/excluir/", views.excluir_campus, name="campus_excluir"),
    path("cadastros/tipos/", contas_cad.lista_tipos, name="tipos"),
    path("cadastros/tipos/novo/", contas_cad.editar_tipo, name="tipo_novo"),
    path("cadastros/tipos/<int:pk>/", contas_cad.editar_tipo, name="tipo_editar"),
    path("cadastros/tipos/<int:pk>/excluir/", contas_cad.excluir_tipo, name="tipo_excluir"),
    path("cadastros/usuarios/", contas_cad.lista_usuarios, name="usuarios"),
    path("cadastros/usuarios/novo/", contas_cad.editar_usuario, name="usuario_novo"),
    path("cadastros/usuarios/<int:pk>/", contas_cad.editar_usuario, name="usuario_editar"),
    path("cadastros/usuarios/<int:pk>/excluir/", contas_cad.excluir_usuario, name="usuario_excluir"),
    path("cadastros/per-capita/", calculo_cad.lista_tabelas, name="tabelas"),
    path("cadastros/per-capita/nova/", calculo_cad.editar_tabela, name="tabela_nova"),
    path("cadastros/per-capita/importar/", calculo_cad.importar_tabela_view, name="tabela_importar"),
    path("cadastros/per-capita/modelo.xlsx", calculo_cad.modelo_tabela, name="tabela_modelo"),
    path("cadastros/per-capita/<int:pk>/", calculo_cad.editar_tabela, name="tabela_editar"),
    path("cadastros/per-capita/<int:pk>/exportar.xlsx", calculo_cad.exportar_tabela, name="tabela_exportar"),
    path("cadastros/per-capita/<int:pk>/excluir/", calculo_cad.excluir_tabela, name="tabela_excluir"),
    path("cadastros/rubricas/", integracoes_cad.lista_rubricas, name="rubricas"),
    path("cadastros/rubricas/nova/", integracoes_cad.editar_rubrica, name="rubrica_nova"),
    path("cadastros/rubricas/oficiais/", integracoes_cad.carregar_rubricas_oficiais, name="rubricas_oficiais"),
    path("cadastros/rubricas/<int:pk>/", integracoes_cad.editar_rubrica, name="rubrica_editar"),
    path("cadastros/rubricas/<int:pk>/excluir/", integracoes_cad.excluir_rubrica, name="rubrica_excluir"),
    path("cadastros/exercicios/", exercicios_cad.lista, name="exercicios"),
    path("cadastros/exercicios/novo/", exercicios_cad.editar, name="exercicio_novo"),
    path("cadastros/exercicios/<int:pk>/", exercicios_cad.editar, name="exercicio_editar"),
    path("cadastros/exercicios/<int:pk>/abrir/", exercicios_cad.abrir, name="exercicio_abrir"),
    path("cadastros/exercicios/<int:pk>/fechar/", exercicios_cad.fechar, name="exercicio_fechar"),
    path("cadastros/exercicios/<int:pk>/excluir/", exercicios_cad.excluir, name="exercicio_excluir"),
]
