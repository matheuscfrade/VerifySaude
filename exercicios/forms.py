from datetime import date

from django import forms

from nucleo.forms import CampoData
from .models import Exercicio
from .services import sugerir_ano


class ExercicioForm(forms.ModelForm):
    class Meta:
        model = Exercicio
        fields = ("ano", "prazo_submissao", "aberto")
        widgets = {
            "ano": forms.NumberInput(attrs={"class": "campo", "min": "2000"}),
            "prazo_submissao": CampoData(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            ano = sugerir_ano()
            self.initial.setdefault("ano", ano)
            self.initial.setdefault("prazo_submissao", date(ano + 1, 5, 30))
            self.initial.setdefault("aberto", True)
        self.fields["aberto"].label = "Abrir este exercício (torna-o o período corrente)"
        self.fields["prazo_submissao"].required = False
        self.fields["prazo_submissao"].input_formats = ["%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"]
