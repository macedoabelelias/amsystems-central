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
            "tipo_cobranca",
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
            "tipo_cobranca": "Tipo de Cobrança",
            "valor_implantacao": "Valor de Implantação",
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

            "tipo_cobranca": forms.Select(
                attrs={
                    "class": "contrato-form-select",
                }
            ),

            "valor_implantacao": forms.NumberInput(
                attrs={
                    "class": "contrato-form-input",
                    "placeholder": "0,00",
                    "step": "0.01",
                    "min": "0",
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

        # CLIENTE
        self.fields["cliente"].empty_label = "Selecione um cliente"

        # PLANO
        self.fields["plano"].empty_label = "Selecione um plano"

        # TIPO DE COBRANÇA
        self.fields["tipo_cobranca"].choices = [
            ("", "Selecione o tipo de cobrança"),
            *Contrato.TipoCobranca.choices,
        ]



    def clean(self):

        cleaned_data = super().clean()

        plano = cleaned_data.get("plano")
        tipo_cobranca = cleaned_data.get("tipo_cobranca")

        if plano and tipo_cobranca:

            if (
                plano.tipo_cobranca != Plano.TipoCobranca.AMBOS
                and plano.tipo_cobranca != tipo_cobranca
            ):
                self.add_error(
                    "tipo_cobranca",
                    "O tipo de cobrança selecionado não é permitido pelo plano escolhido."
                )

        return cleaned_data


        # ============================================================
        # CLIENTE
        # ============================================================

        self.fields["cliente"].empty_label = (
            "Selecione um cliente"
        )


        # ============================================================
        # PLANO
        # ============================================================

        self.fields["plano"].empty_label = (
            "Selecione um plano"
        )


        # ============================================================
        # TIPO DE COBRANÇA
        # ============================================================

        self.fields["tipo_cobranca"].choices = [
            (
                "",
                "Selecione o tipo de cobrança"
            ),
            *Contrato.TipoCobranca.choices,
        ]