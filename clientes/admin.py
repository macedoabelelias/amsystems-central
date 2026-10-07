from django.contrib import admin

from .forms import ClienteAdminForm
from .models import Cliente


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):

    form = ClienteAdminForm

    list_display = (
        "codigo_cliente",
        "tipo_pessoa",
        "cpf_cnpj",
        "nome_razao_social",
        "email",
        "ativo",
        "criado_em",
    )

    list_filter = (
        "tipo_pessoa",
        "ativo",
    )

    search_fields = (
        "codigo_cliente",
        "cpf_cnpj",
        "nome_razao_social",
        "nome_fantasia",
        "email",
    )

    ordering = (
        "nome_razao_social",
    )

    readonly_fields = (
        "codigo_cliente",
        "criado_em",
        "atualizado_em",
    )