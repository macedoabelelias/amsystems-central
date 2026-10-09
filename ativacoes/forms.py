
from django import forms

from .models import Ativacao


class AtivacaoForm(forms.ModelForm):

    class Meta:
        model = Ativacao

        fields = [
            "licenca",
            "nome_computador",
            "sistema_operacional",
            "status",
            "observacoes",
        ]

        widgets = {
            "licenca": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
            "nome_computador": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ex.: PC-RECEPCAO-01",
                }
            ),
            "sistema_operacional": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ex.: Windows 11 Pro",
                }
            ),
            "status": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
            "observacoes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Informações adicionais sobre a ativação",
                }
            ),
        }

        labels = {
            "licenca": "Licença vinculada",
            "nome_computador": "Nome do computador",
            "sistema_operacional": "Sistema operacional",
            "status": "Status da ativação",
            "observacoes": "Observações",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["licenca"].queryset = (
            self.fields["licenca"]
            .queryset
            .select_related("cliente", "plano")
            .order_by("codigo")
        )

        self.fields["licenca"].empty_label = "Selecione uma licença"

        for field in self.fields.values():
            field.help_text = None
