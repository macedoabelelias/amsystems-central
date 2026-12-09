from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password


class FuncionarioImplantacaoForm(forms.Form):
    first_name = forms.CharField(
        label="Nome",
        max_length=150,
    )
    last_name = forms.CharField(
        label="Sobrenome",
        max_length=150,
        required=False,
    )
    username = forms.CharField(
        label="Nome de usuário",
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    email = forms.EmailField(
        label="E-mail",
    )
    password = forms.CharField(
        label="Senha inicial",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()

        User = get_user_model()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                "Este nome de usuário já está cadastrado."
            )

        return username

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password
