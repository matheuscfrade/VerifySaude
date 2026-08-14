from django.urls import path

from .views import LoginUsuarioView, LogoutUsuarioView

app_name = "contas"

urlpatterns = [
    path("entrar/", LoginUsuarioView.as_view(), name="login"),
    path("sair/", LogoutUsuarioView.as_view(), name="logout"),
]
