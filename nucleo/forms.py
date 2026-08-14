from django import forms

from .models import Campus, Setor


class Campo(forms.TextInput):
    def __init__(self, **kwargs):
        attrs = kwargs.pop("attrs", {})
        attrs.setdefault("class", "campo")
        super().__init__(attrs=attrs, **kwargs)


class CampoData(forms.DateInput):
    def __init__(self, **kwargs):
        attrs = kwargs.pop("attrs", {})
        attrs.setdefault("class", "campo")
        attrs.setdefault("placeholder", "dd/mm/aaaa")
        attrs.setdefault("autocomplete", "off")
        attrs.setdefault("inputmode", "numeric")
        attrs.setdefault("maxlength", "10")
        attrs["data-campo-data"] = "1"
        kwargs["attrs"] = attrs
        kwargs.setdefault("format", "%d/%m/%Y")
        super().__init__(**kwargs)


class CampusForm(forms.ModelForm):
    class Meta:
        model = Campus
        fields = ("sigla", "nome", "ativo")
        widgets = {
            "sigla": Campo(),
            "nome": Campo(),
        }


class SetorForm(forms.ModelForm):
    class Meta:
        model = Setor
        fields = ("campus", "sigla", "nome", "gestao_pessoas", "ativo")
        widgets = {
            "campus": forms.Select(attrs={"class": "campo"}),
            "sigla": Campo(),
            "nome": Campo(),
        }
