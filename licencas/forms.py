from django import forms

from .models import Licenca


class LicencaForm(forms.ModelForm):

    class Meta:

        model = Licenca

        fields = [
            "cliente",
            "plano",
            "contrato",
            "tipo",
            "status",
            "periodicidade",
            "limite_maquinas",
            "data_inicio",
            "data_fim",
            "observacoes",
        ]

        labels = {
            "cliente": "Cliente",
            "plano": "Plano",
            "contrato": "Contrato",
            "tipo": "Tipo",
            "status": "Status",
            "periodicidade": "Periodicidade",
            "limite_maquinas": "Limite de Máquinas",
            "data_inicio": "Data de Início",
            "data_fim": "Data de Fim",
            "observacoes": "Observações",
        }

        widgets = {
            "cliente": forms.Select(
                attrs={
                    "class": "licenca-form-select"
                }
            ),
            "plano": forms.Select(
                attrs={
                    "class": "licenca-form-select"
                }
            ),
            "contrato": forms.Select(
                attrs={
                    "class": "licenca-form-select"
                }
            ),
            "tipo": forms.Select(
                attrs={
                    "class": "licenca-form-select"
                }
            ),
            "status": forms.Select(
                attrs={
                    "class": "licenca-form-select"
                }
            ),
            "periodicidade": forms.Select(
                attrs={
                    "class": "licenca-form-select"
                }
            ),
            "limite_maquinas": forms.NumberInput(
                attrs={
                    "class": "licenca-form-input",
                    "min": "1",
                    "step": "1",
                }
            ),
            "data_inicio": forms.DateInput(
                attrs={
                    "class": "licenca-form-input",
                    "type": "date",
                }
            ),
            "data_fim": forms.DateInput(
                attrs={
                    "class": "licenca-form-input",
                    "type": "date",
                }
            ),
            "observacoes": forms.Textarea(
                attrs={
                    "class": "licenca-form-textarea",
                    "placeholder": "Observações adicionais sobre a licença...",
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

        self.fields["contrato"].empty_label = (
            "Nenhum contrato"
        )

        self.fields["tipo"].choices = [
            ("", "Selecione o tipo"),
            *Licenca.Tipo.choices,
        ]

        self.fields["status"].choices = [
            ("", "Selecione o status"),
            *Licenca.Status.choices,
        ]

        self.fields["periodicidade"].choices = [
            ("", "Selecione a periodicidade"),
            *Licenca.Periodicidade.choices,
        ]