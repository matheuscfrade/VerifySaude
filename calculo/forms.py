from django import forms
from django.forms import inlineformset_factory

from nucleo.forms import Campo, CampoData
from .models import FaixaPerCapita, TabelaPerCapita


class TabelaPerCapitaForm(forms.ModelForm):
    class Meta:
        model = TabelaPerCapita
        fields = ("fundamento_legal", "vigencia_inicio", "vigencia_fim")
        widgets = {
            "fundamento_legal": Campo(),
            "vigencia_inicio": CampoData(),
            "vigencia_fim": CampoData(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nome in ("vigencia_inicio", "vigencia_fim"):
            self.fields[nome].input_formats = ["%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"]


class FaixaPerCapitaForm(forms.ModelForm):
    class Meta:
        model = FaixaPerCapita
        fields = ("idade_min", "idade_max", "remuneracao_min", "remuneracao_max", "valor")
        widgets = {
            "idade_min": forms.NumberInput(attrs={"class": "campo campo--mini"}),
            "idade_max": forms.NumberInput(attrs={"class": "campo campo--mini"}),
            "remuneracao_min": forms.NumberInput(attrs={"class": "campo campo--valor", "step": "0.01"}),
            "remuneracao_max": forms.NumberInput(attrs={"class": "campo campo--valor", "step": "0.01"}),
            "valor": forms.NumberInput(attrs={"class": "campo campo--valor", "step": "0.01"}),
        }


class ImportarTabelaForm(forms.Form):
    fundamento_legal = forms.CharField(
        required=False,
        widget=Campo(),
        help_text="Se vazio, usa o valor da aba dados da planilha.",
    )
    vigencia_inicio = forms.DateField(required=False, widget=CampoData(), input_formats=["%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"])
    vigencia_fim = forms.DateField(required=False, widget=CampoData(), input_formats=["%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"])
    arquivo = forms.FileField(widget=forms.ClearableFileInput(attrs={"class": "campo", "accept": ".xlsx"}))


FaixaFormSet = inlineformset_factory(
    TabelaPerCapita,
    FaixaPerCapita,
    form=FaixaPerCapitaForm,
    extra=4,
    can_delete=True,
)
