from django.contrib import admin

from .models import Contrato


@admin.register(Contrato)
class ContratoAdmin(admin.ModelAdmin):

    list_display = (
        "numero",
        "cliente",
        "plano",
        "tipo_cobranca",
        "valor_recorrente",
        "data_inicio",
        "data_fim",
        "status",
    )

    list_filter = (
        "tipo_cobranca",
        "status",
        "plano",
    )

    search_fields = (
        "numero",
        "cliente__nome_razao_social",
        "cliente__codigo_cliente",
    )

    ordering = (
        "-criado_em",
    )

    readonly_fields = (
        "criado_em",
        "atualizado_em",
    )