from django.contrib import admin

from .models import Ativacao


@admin.register(Ativacao)
class AtivacaoAdmin(admin.ModelAdmin):

    list_display = (
        "codigo_ativacao",
        "licenca",
        "nome_computador",
        "status",
        "data_ativacao",
        "ultimo_contato",
        "data_desativacao",
    )

    list_filter = (
        "status",
        "licenca__plano",
    )

    search_fields = (
        "codigo_ativacao",
        "installation_id",
        "nome_computador",
        "licenca__codigo",
        "licenca__cliente__nome_razao_social",
    )

    ordering = (
        "-criado_em",
    )

    readonly_fields = (
        "codigo_ativacao",
        "installation_id",
        "data_ativacao",
        "criado_em",
        "atualizado_em",
    )