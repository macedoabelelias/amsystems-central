
from decimal import Decimal

from django import forms

from .models import Contrato
from planos.models import Plano


class ContratoForm(forms.ModelForm):

    class Meta:
        model = Contrato

        fields = [
            "numero",
            "cliente",
            "plano",
            "quantidade_maquinas",
            "tipo_cobranca",
            "valor_implantacao_base",
            "contratar_criacao_logotipo",
            "valor_criacao_logotipo",
            "contratar_imagem_login",
            "valor_imagem_login",
            "valor_implantacao",
            "valor_recorrente",
            "data_inicio",
            "data_fim",
            "status",
            "data_assinatura",
            "observacoes",
        ]

        labels = {
            "numero": "Número do Contrato",
            "cliente": "Cliente",
            "plano": "Plano",
            "quantidade_maquinas": "Quantidade de Máquinas Contratadas",
            "tipo_cobranca": "Tipo de Cobrança",
            "valor_implantacao_base": "Valor da Implantação Básica",
            "contratar_criacao_logotipo": "Contratar Criação de Logotipo",
            "valor_criacao_logotipo": "Valor da Criação de Logotipo",
            "contratar_imagem_login": "Contratar Imagem Personalizada para Login",
            "valor_imagem_login": "Valor da Imagem Personalizada para Login",
            "valor_implantacao": "Total da Implantação",
            "valor_recorrente": "Valor Recorrente",
            "data_inicio": "Data de Início",
            "data_fim": "Data de Fim",
            "status": "Status",
            "data_assinatura": "Data de Assinatura",
            "observacoes": "Observações",
        }

        widgets = {
            "numero": forms.TextInput(
                attrs={
                    "class": "contrato-form-input",
                    "placeholder": "Ex.: CT-2026-0001",
                }
            ),

            "cliente": forms.Select(
                attrs={
                    "class": "contrato-form-select",
                }
            ),

            "plano": forms.Select(
                attrs={
                    "class": "contrato-form-select",
                }
            ),

            "quantidade_maquinas": forms.NumberInput(
                attrs={
                    "class": "contrato-form-input",
                    "min": "1",
                    "step": "1",
                }
            ),

            "tipo_cobranca": forms.Select(
                attrs={
                    "class": "contrato-form-select",
                }
            ),

            "valor_implantacao_base": forms.NumberInput(
                attrs={
                    "class": "contrato-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
                }
            ),

            "contratar_criacao_logotipo": forms.CheckboxInput(
                attrs={
                    "class": "contrato-form-checkbox",
                }
            ),

            "valor_criacao_logotipo": forms.NumberInput(
                attrs={
                    "class": "contrato-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
                }
            ),

            "contratar_imagem_login": forms.CheckboxInput(
                attrs={
                    "class": "contrato-form-checkbox",
                }
            ),

            "valor_imagem_login": forms.NumberInput(
                attrs={
                    "class": "contrato-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
                }
            ),

            "valor_implantacao": forms.NumberInput(
                attrs={
                    "class": "contrato-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
                    "readonly": "readonly",
                }
            ),

            "valor_recorrente": forms.NumberInput(
                attrs={
                    "class": "contrato-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
                }
            ),

            "data_inicio": forms.DateInput(
                attrs={
                    "class": "contrato-form-input",
                    "type": "date",
                }
            ),

            "data_fim": forms.DateInput(
                attrs={
                    "class": "contrato-form-input",
                    "type": "date",
                }
            ),

            "status": forms.Select(
                attrs={
                    "class": "contrato-form-select",
                }
            ),

            "data_assinatura": forms.DateInput(
                attrs={
                    "class": "contrato-form-input",
                    "type": "date",
                }
            ),

            "observacoes": forms.Textarea(
                attrs={
                    "class": "contrato-form-textarea",
                    "placeholder": "Observações adicionais sobre o contrato...",
                    "rows": 5,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["cliente"].empty_label = (
            "Selecione um cliente"
        )

        self.fields["plano"].empty_label = (
            "Selecione um plano"
        )

        self.fields["tipo_cobranca"].choices = [
            ("", "Selecione o tipo de cobrança"),
            *Contrato.TipoCobranca.choices,
        ]

    def clean(self):
        cleaned_data = super().clean()

        plano = cleaned_data.get("plano")
        tipo_cobranca = cleaned_data.get("tipo_cobranca")
        quantidade_maquinas = cleaned_data.get("quantidade_maquinas")

        # Validação do tipo de cobrança
        if plano and tipo_cobranca:
            if (
                plano.tipo_cobranca != Plano.TipoCobranca.AMBOS
                and plano.tipo_cobranca != tipo_cobranca
            ):
                self.add_error(
                    "tipo_cobranca",
                    "O tipo de cobrança selecionado não é permitido pelo plano escolhido."
                )

        # Validação da quantidade contratada
        if quantidade_maquinas is not None:

            if quantidade_maquinas < 1:
                self.add_error(
                    "quantidade_maquinas",
                    "A quantidade mínima é de 1 máquina."
                )

            if plano and quantidade_maquinas > plano.maximo_maquinas:
                self.add_error(
                    "quantidade_maquinas",
                    f"Este plano permite no máximo {plano.maximo_maquinas} máquinas."
                )

            # Impede reduzir abaixo das máquinas atualmente ativas
            if self.instance.pk:
                licenca = self.instance.licencas.filter(
                    tipo="COMERCIAL"
                ).first()

                if licenca:
                    maquinas_ativas = licenca.ativacoes.filter(
                        status="ATIVA"
                    ).count()

                    if quantidade_maquinas < maquinas_ativas:
                        self.add_error(
                            "quantidade_maquinas",
                            f"Existem {maquinas_ativas} máquinas ativas. "
                            "Não é possível reduzir a quantidade contratada abaixo desse número."
                        )

        # Valores da implantação
        valor_base = cleaned_data.get("valor_implantacao_base")
        valor_logotipo = cleaned_data.get("valor_criacao_logotipo")
        valor_imagem = cleaned_data.get("valor_imagem_login")

        contratar_logotipo = cleaned_data.get(
            "contratar_criacao_logotipo"
        )

        contratar_imagem = cleaned_data.get(
            "contratar_imagem_login"
        )

        valores = {
            "valor_implantacao_base": valor_base,
            "valor_criacao_logotipo": valor_logotipo,
            "valor_imagem_login": valor_imagem,
        }

        for campo, valor in valores.items():
            if valor is not None and valor < Decimal("0.00"):
                self.add_error(
                    campo,
                    "O valor não pode ser negativo."
                )

        # Calcula o total somente se os valores forem válidos
        if all(valor is not None and valor >= Decimal("0.00")
               for valor in valores.values()):

            total = valor_base

            if contratar_logotipo:
                total += valor_logotipo

            if contratar_imagem:
                total += valor_imagem

            cleaned_data["valor_implantacao"] = total

        return cleaned_data
