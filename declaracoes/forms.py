from django import forms

from nucleo.constants import MESES, PARENTESCOS
from nucleo.forms import CampoData
from .models import Anexo, BeneficiarioDeclarado, Declaracao


class Campo(forms.TextInput):
    def __init__(self, **kwargs):
        attrs = kwargs.pop("attrs", {})
        attrs.setdefault("class", "campo")
        super().__init__(attrs=attrs, **kwargs)


class DeclaracaoForm(forms.ModelForm):
    class Meta:
        model = Declaracao
        fields = [
            "operadora_nome",
            "operadora_cnpj",
            "possui_coparticipacao",
            "mudanca_plano",
            "exclusao_dependente",
            "filho_21_24",
            "dependente_economico",
            "estudante_mec",
            "exerce_atividade",
        ]
        widgets = {
            "operadora_nome": Campo(attrs={"placeholder": "Ex.: UNIMED-BH"}),
            "operadora_cnpj": Campo(attrs={"placeholder": "00.000.000/0000-00"}),
            "filho_21_24": forms.Select(attrs={"class": "campo"}),
            "dependente_economico": forms.Select(attrs={"class": "campo"}),
            "estudante_mec": forms.Select(attrs={"class": "campo"}),
            "exerce_atividade": forms.Select(attrs={"class": "campo"}),
        }


class DependenteForm(forms.ModelForm):
    nascimento = forms.DateField(
        input_formats=["%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"],
        widget=CampoData(),
    )

    class Meta:
        model = BeneficiarioDeclarado
        fields = ["nome", "parentesco", "nascimento"]
        widgets = {
            "nome": Campo(attrs={"placeholder": "Nome completo"}),
            "parentesco": forms.Select(attrs={"class": "campo"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parentesco"].choices = PARENTESCOS
        if self.instance and self.instance.nascimento:
            self.initial["nascimento"] = self.instance.nascimento.strftime("%d/%m/%Y")


class AnexoForm(forms.ModelForm):
    meses = forms.MultipleChoiceField(
        choices=MESES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Marque os meses cobertos. Use “Todos” para o ano inteiro.",
    )

    class Meta:
        model = Anexo
        fields = ["descricao", "arquivo"]
        widgets = {
            "descricao": Campo(attrs={"placeholder": "Ex.: Carta de quitação, recibo de janeiro..."}),
            "arquivo": forms.ClearableFileInput(attrs={"class": "campo", "accept": ".pdf,.jpg,.jpeg,.png"}),
        }

    def clean_meses(self):
        return [int(m) for m in self.cleaned_data.get("meses") or []]
