from django.contrib import admin

from .models import Plano


@admin.register(Plano)
class PlanoAdmin(admin.ModelAdmin):

    list_display = (
        "codigo",
        "nome",
        "tipo_cobranca",
        "valor_implantacao",
        "valor_mensal",
        "valor_anual",
        "maximo_maquinas",
        "dias_teste",
        "permite_teste",
        "ativo",
    )
    list_filter = (
        "tipo_cobranca",
        "permite_teste",
        "ativo",
    )

    search_fields = (
        "codigo",
        "nome",
        "descricao",
    )

    ordering = (
        "nome",
    )

    readonly_fields = (
        "criado_em",
        "atualizado_em",
    )