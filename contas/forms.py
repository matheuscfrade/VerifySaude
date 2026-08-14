from django import forms
from django.contrib.auth.forms import AuthenticationForm

from nucleo.forms import Campo, CampoData
from nucleo.models import Campus
from pessoas.models import Servidor

from .models import TipoUsuario, Usuario


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Matrícula SIAPE"
        self.fields["username"].widget.attrs.update(
            {"autofocus": True, "class": "campo", "placeholder": "Informe a matrícula SIAPE"}
        )
        self.fields["password"].widget.attrs.update({"class": "campo", "placeholder": "Senha"})


class TipoUsuarioForm(forms.ModelForm):
    class Meta:
        model = TipoUsuario
        fields = (
            "codigo",
            "nome",
            "descricao",
            "declara_quitacao",
            "confere_campus",
            "confere_todos_campi",
            "gerencia_cadastros",
            "gerencia_usuarios",
            "ativo",
        )
        widgets = {
            "codigo": Campo(),
            "nome": Campo(),
            "descricao": forms.Textarea(attrs={"class": "campo", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.sistema:
            self.fields["codigo"].disabled = True


class UsuarioCadastroForm(forms.ModelForm):
    senha = forms.CharField(required=False, widget=forms.PasswordInput(attrs={"class": "campo"}))
    tipos = forms.ModelMultipleChoiceField(
        queryset=TipoUsuario.objects.filter(ativo=True),
        widget=forms.CheckboxSelectMultiple,
        required=True,
    )

    class Meta:
        model = Usuario
        fields = (
            "siape",
            "nome",
            "nome_social",
            "cpf",
            "email",
            "data_nascimento",
            "campus",
            "tipos",
            "is_active",
        )
        widgets = {
            "siape": Campo(),
            "nome": Campo(attrs={"placeholder": "Nome completo", "autocomplete": "name"}),
            "nome_social": Campo(),
            "cpf": Campo(),
            "email": Campo(),
            "data_nascimento": CampoData(),
            "campus": forms.Select(attrs={"class": "campo"}),
        }

    def __init__(self, *args, campi=None, **kwargs):
        super().__init__(*args, **kwargs)
        campi = campi if campi is not None else Campus.objects.filter(ativo=True)
        self.fields["campus"].queryset = campi
        self.fields["nome"].required = True
        self.fields["data_nascimento"].input_formats = ["%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"]
        if self.instance.pk and not (self.initial.get("nome") or "").strip():
            self.initial["nome"] = self.instance.get_full_name()
        if self.instance.pk:
            self.fields["senha"].help_text = "Deixe em branco para manter a senha atual."
        else:
            self.fields["senha"].required = False
            self.fields["senha"].help_text = "Se vazio, a senha inicial será ifmg + SIAPE."

    def save(self, commit=True):
        usuario = super().save(commit=False)
        senha = self.cleaned_data.get("senha")
        if senha:
            usuario.set_password(senha)
        elif not usuario.pk:
            usuario.set_password(f"ifmg{usuario.siape}")
        if commit:
            usuario.save()
            self.save_m2m()
            usuario.sincronizar_grupos()
            Servidor.objects.update_or_create(
                siape=usuario.siape,
                defaults={
                    "usuario": usuario,
                    "campus": usuario.campus,
                    "ativo": usuario.is_active,
                },
            )
        return usuario
