from django import forms

from nucleo.forms import Campo
from .models import RubricaFolha
from .rubricas import normalizar_rubrica


class RubricaFolhaForm(forms.ModelForm):
    class Meta:
        model = RubricaFolha
        fields = ("codigo", "nome", "papel", "ativo")
        widgets = {
            "codigo": Campo(),
            "nome": Campo(),
            "papel": forms.Select(attrs={"class": "campo"}),
        }

    def clean_codigo(self):
        return normalizar_rubrica(self.cleaned_data["codigo"])
