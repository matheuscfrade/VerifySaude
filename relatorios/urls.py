from django.urls import path

from . import views

app_name = "relatorios"

urlpatterns = [
    path("<int:pk>/memoria/", views.memoria, name="memoria"),
    path("<int:pk>/parecer/", views.parecer, name="parecer"),
    path("<int:pk>/nota-tecnica/", views.parecer, name="nota_tecnica"),
    path("<int:pk>/decisao/", views.decisao, name="decisao"),
]
