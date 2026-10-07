from django.contrib import admin

from .models import Licenca


@admin.register(Licenca)
class LicencaAdmin(admin.ModelAdmin):

    list_display = (
        "codigo",
        "cliente",
        "plano",
        "tipo",
        "status",
        "periodicidade",
        "limite_maquinas",
        "data_inicio",
        "data_fim",
    )

    list_filter = (
        "tipo",
        "status",
        "periodicidade",
        "plano",
    )

    search_fields = (
        "codigo",
        "cliente__nome_razao_social",
        "cliente__codigo_cliente",
        "contrato__numero",
    )

    ordering = (
        "-criado_em",
    )

    readonly_fields = (
        "codigo",
        "criado_em",
        "atualizado_em",
    )