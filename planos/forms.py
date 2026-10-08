from django import forms

from .models import Plano


class PlanoForm(forms.ModelForm):

    class Meta:

        model = Plano

        fields = [
            "codigo",
            "nome",
            "descricao",
            "tipo_cobranca",
            "valor_implantacao",
            "valor_mensal",
            "valor_anual",
            "maximo_maquinas",
            "permite_teste",
            "dias_teste",
            "ativo",
        ]

        labels = {
            "codigo": "Código",
            "nome": "Nome do Plano",
            "descricao": "Descrição",
            "tipo_cobranca": "Tipo de Cobrança",
            "valor_implantacao": "Valor de Implantação",
            "valor_mensal": "Valor Mensal",
            "valor_anual": "Valor Anual",
            "maximo_maquinas": "Máximo de Máquinas",
            "permite_teste": "Permitir período de teste",
            "dias_teste": "Dias de Teste",
            "ativo": "Plano ativo",
        }

        widgets = {

            "codigo": forms.TextInput(
                attrs={
                    "class": "plano-form-input",
                    "placeholder": "Ex.: ESSENCIAL",
                }
            ),

            "nome": forms.TextInput(
                attrs={
                    "class": "plano-form-input",
                    "placeholder": "Nome do plano",
                }
            ),

            "descricao": forms.Textarea(
                attrs={
                    "class": "plano-form-textarea",
                    "placeholder": (
                        "Descreva as principais características "
                        "e benefícios deste plano..."
                    ),
                    "rows": 4,
                }
            ),

            "tipo_cobranca": forms.Select(
                attrs={
                    "class": "plano-form-select",
                }
            ),

            "valor_implantacao": forms.NumberInput(
                attrs={
                    "class": "plano-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
                }
            ),

            "valor_mensal": forms.NumberInput(
                attrs={
                    "class": "plano-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
                }
            ),

            "valor_anual": forms.NumberInput(
                attrs={
                    "class": "plano-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
                }
            ),

            "maximo_maquinas": forms.NumberInput(
                attrs={
                    "class": "plano-form-input",
                    "placeholder": "1",
                    "min": "1",
                }
            ),

            "permite_teste": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),

            "dias_teste": forms.NumberInput(
                attrs={
                    "class": "plano-form-input",
                    "placeholder": "30",
                    "min": "0",
                }
            ),

            "ativo": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
        }