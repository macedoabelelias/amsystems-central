import re

from django import forms
from django.core.exceptions import ValidationError

from .models import Cliente


# ============================================================
# VALIDAÇÃO DE CPF
# ============================================================

def validar_cpf(cpf):

    cpf = re.sub(
        r"[^0-9]",
        "",
        cpf
    )

    if len(cpf) != 11:
        return False

    if cpf == cpf[0] * 11:
        return False

    soma = sum(
        int(cpf[i]) * (10 - i)
        for i in range(9)
    )

    resto = soma % 11

    digito1 = (
        0
        if resto < 2
        else 11 - resto
    )

    if int(cpf[9]) != digito1:
        return False

    soma = sum(
        int(cpf[i]) * (11 - i)
        for i in range(10)
    )

    resto = soma % 11

    digito2 = (
        0
        if resto < 2
        else 11 - resto
    )

    return int(cpf[10]) == digito2


# ============================================================
# CÁLCULO DO DÍGITO VERIFICADOR DO CNPJ
# ============================================================

def calcular_dv_cnpj(base):

    valores = [
        ord(caractere) - 48
        for caractere in base
    ]

    pesos = (
        [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        if len(base) == 12
        else
        [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    )

    soma = sum(
        valor * peso
        for valor, peso in zip(
            valores,
            pesos
        )
    )

    resto = soma % 11

    return (
        "0"
        if resto < 2
        else str(11 - resto)
    )


# ============================================================
# VALIDAÇÃO DE CNPJ
# ============================================================

def validar_cnpj(cnpj):

    cnpj = re.sub(
        r"[^0-9A-Z]",
        "",
        cnpj.upper()
    )

    if len(cnpj) != 14:
        return False

    if not re.fullmatch(
        r"[0-9A-Z]{12}[0-9]{2}",
        cnpj
    ):
        return False

    dv1 = calcular_dv_cnpj(
        cnpj[:12]
    )

    if cnpj[12] != dv1:
        return False

    dv2 = calcular_dv_cnpj(
        cnpj[:13]
    )

    return cnpj[13] == dv2


# ============================================================
# FORMULÁRIO DO CLIENTE
# ============================================================

class ClienteAdminForm(forms.ModelForm):

    class Meta:
        model = Cliente
        fields = "__all__"

    # ========================================================
    # JAVASCRIPT DO FORMULÁRIO
    # ========================================================

    class Media:

        js = (
            "clientes/js/cliente_form.js",
        )

    # ========================================================
    # VALIDAÇÃO CPF / CNPJ
    # ========================================================

    def clean_cpf_cnpj(self):

        valor = self.cleaned_data["cpf_cnpj"]

        # Remove máscara e converte letras para maiúsculas
        valor = valor.upper()

        valor = re.sub(
            r"[^0-9A-Z]",
            "",
            valor
        )

        tipo = self.cleaned_data.get(
            "tipo_pessoa"
        )

        # ====================================================
        # PESSOA FÍSICA
        # ====================================================

        if tipo == Cliente.TipoPessoa.FISICA:

            if not valor.isdigit():

                raise ValidationError(
                    "CPF deve conter somente números."
                )

            if len(valor) != 11:

                raise ValidationError(
                    "CPF deve possuir 11 dígitos."
                )

            if not validar_cpf(valor):

                raise ValidationError(
                    "CPF inválido."
                )

        # ====================================================
        # PESSOA JURÍDICA
        # ====================================================

        elif tipo == Cliente.TipoPessoa.JURIDICA:

            if len(valor) != 14:

                raise ValidationError(
                    "CNPJ deve possuir 14 caracteres."
                )

            if not validar_cnpj(valor):

                raise ValidationError(
                    "CNPJ inválido."
                )

        # ====================================================
        # DUPLICIDADE
        # ====================================================

        if Cliente.objects.filter(
            cpf_cnpj=valor
        ).exclude(
            pk=self.instance.pk
        ).exists():

            raise ValidationError(
                "Este CPF/CNPJ já está cadastrado."
            )

        # ====================================================
        # RETORNO SEM MÁSCARA
        # ====================================================

        return valor


# ============================================================
# FORMULÁRIO DA CENTRAL DE LICENÇA
# ============================================================

class ClienteForm(ClienteAdminForm):

    class Meta:
        model = Cliente

        fields = (
            "tipo_pessoa",
            "cpf_cnpj",
            "nome_razao_social",
            "nome_fantasia",
            "responsavel",
            "email",
            "telefone",
            "celular",
            "cep",
            "logradouro",
            "numero",
            "complemento",
            "bairro",
            "cidade",
            "estado",
            "observacoes",
            "ativo",
        )