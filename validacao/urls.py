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
]
