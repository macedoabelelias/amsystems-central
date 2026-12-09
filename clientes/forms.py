
import re

from django import forms
from django.core.exceptions import ValidationError

from .models import Cliente


# ============================================================
# NORMALIZAÇÃO DE DOCUMENTOS
# ============================================================

def normalizar_cpf(valor):
    """Remove caracteres que não sejam números."""
    return re.sub(r"[^0-9]", "", str(valor or ""))


def normalizar_cnpj(valor):
    """Remove máscara e converte letras para maiúsculas."""
    return re.sub(
        r"[^0-9A-Z]",
        "",
        str(valor or "").upper()
    )


# ============================================================
# VALIDAÇÃO DE CPF
# ============================================================

def validar_cpf(cpf):

    cpf = normalizar_cpf(cpf)

    if len(cpf) != 11:
        return False

    # Rejeita sequências repetidas.
    if cpf == cpf[0] * 11:
        return False

    soma = sum(
        int(cpf[i]) * (10 - i)
        for i in range(9)
    )

    resto = soma % 11

    digito1 = 0 if resto < 2 else 11 - resto

    if int(cpf[9]) != digito1:
        return False

    soma = sum(
        int(cpf[i]) * (11 - i)
        for i in range(10)
    )

    resto = soma % 11

    digito2 = 0 if resto < 2 else 11 - resto

    return int(cpf[10]) == digito2


# ============================================================
# CÁLCULO DO DÍGITO VERIFICADOR DO CNPJ
# ============================================================

def calcular_dv_cnpj(base):

    if len(base) not in (12, 13):
        raise ValueError(
            "A base do CNPJ deve possuir 12 ou 13 caracteres."
        )

    # Regra do CNPJ alfanumérico:
    # cada caractere é convertido pelo valor ASCII - 48.
    valores = [
        ord(caractere) - 48
        for caractere in base
    ]

    pesos = (
        [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        if len(base) == 12
        else [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    )

    soma = sum(
        valor * peso
        for valor, peso in zip(valores, pesos)
    )

    resto = soma % 11

    return "0" if resto < 2 else str(11 - resto)


# ============================================================
# VALIDAÇÃO DE CNPJ
# ============================================================

def validar_cnpj(cnpj):

    cnpj = normalizar_cnpj(cnpj)

    # O CNPJ possui 12 caracteres alfanuméricos
    # seguidos de dois dígitos verificadores numéricos.
    if not re.fullmatch(
        r"[0-9A-Z]{12}[0-9]{2}",
        cnpj
    ):
        return False

    # Rejeita bases compostas por um único caractere repetido.
    if len(set(cnpj[:12])) == 1:
        return False

    dv1 = calcular_dv_cnpj(cnpj[:12])

    if cnpj[12] != dv1:
        return False

    dv2 = calcular_dv_cnpj(cnpj[:13])

    if cnpj[13] != dv2:
        return False

    return True


# ============================================================
# FORMULÁRIO ADMINISTRATIVO DO CLIENTE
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

        valor = self.cleaned_data.get("cpf_cnpj")

        tipo = self.cleaned_data.get("tipo_pessoa")

        if not valor:
            raise ValidationError(
                "Informe o CPF ou CNPJ."
            )

        # ====================================================
        # NORMALIZAÇÃO CONFORME TIPO DE PESSOA
        # ====================================================

        if tipo == Cliente.TipoPessoa.FISICA:

            valor = normalizar_cpf(valor)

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
                    "CPF inválido. Verifique os dígitos informados."
                )

        elif tipo == Cliente.TipoPessoa.JURIDICA:

            valor = normalizar_cnpj(valor)

            if len(valor) != 14:
                raise ValidationError(
                    "CNPJ deve possuir 14 caracteres."
                )

            if not validar_cnpj(valor):
                raise ValidationError(
                    "CNPJ inválido. Verifique os caracteres e dígitos verificadores."
                )

        else:
            raise ValidationError(
                "Selecione o tipo de pessoa."
            )

        # ====================================================
        # VERIFICAÇÃO DE DUPLICIDADE
        # ====================================================

        consulta = Cliente.objects.filter(
            cpf_cnpj=valor
        )

        # Na edição, não considera o próprio cliente.
        # No cadastro novo, não exclui nenhum registro.
        if self.instance.pk:
            consulta = consulta.exclude(
                pk=self.instance.pk
            )

        if consulta.exists():
            raise ValidationError(
                "Este CPF/CNPJ já está cadastrado."
            )

        # ====================================================
        # RETORNO NORMALIZADO, SEM MÁSCARA
        # ====================================================

        return valor


# ============================================================
# FORMULÁRIO DA CENTRAL DE LICENÇAS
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
