from django.urls import path

from . import views

app_name = "integracoes"

urlpatterns = [
    path("", views.importar, name="importar"),
    path("modelo/folha.xlsx", views.modelo_folha, name="modelo_folha"),
]
