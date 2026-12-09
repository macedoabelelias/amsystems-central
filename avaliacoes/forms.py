
from django import forms

from clientes.models import Cliente
from planos.models import Plano


class AvaliacaoForm(forms.Form):

    cliente = forms.ModelChoiceField(
        queryset=Cliente.objects.filter(
            ativo=True
        ).order_by("nome_razao_social"),
        label="Cliente",
        empty_label="Selecione um cliente",
        widget=forms.Select(
            attrs={"class": "form-select"}
        ),
    )

    plano = forms.ModelChoiceField(
        queryset=Plano.objects.filter(
            ativo=True,
            permite_teste=True,
        ).order_by("nome"),
        label="Plano de avaliação",
        empty_label="Selecione um plano",
        widget=forms.Select(
            attrs={"class": "form-select"}
        ),
    )

    observacoes = forms.CharField(
        label="Observações",
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Observações adicionais sobre a avaliação...",
            }
        ),
    )
