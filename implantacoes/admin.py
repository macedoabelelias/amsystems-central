from django.contrib import admin
from .models import AcessoImplantacao, HistoricoAcessoImplantacao


@admin.register(AcessoImplantacao)
class AcessoImplantacaoAdmin(admin.ModelAdmin):
    list_display = (
        "usuario",
        "ativo",
        "concedido_por",
        "concedido_em",
        "atualizado_em",
    )
    list_filter = ("ativo",)
    search_fields = (
        "usuario__username",
        "usuario__first_name",
        "usuario__last_name",
    )
    readonly_fields = (
        "usuario",
        "concedido_por",
        "concedido_em",
        "atualizado_em",
    )

    def save_model(self, request, obj, form, change):
        estado_anterior = None

        if change:
            anterior = AcessoImplantacao.objects.get(pk=obj.pk)
            estado_anterior = anterior.ativo
        else:
            obj.concedido_por = request.user

        super().save_model(request, obj, form, change)

        if not change or estado_anterior != obj.ativo:
            acao = (
                HistoricoAcessoImplantacao.CONCEDIDO
                if obj.ativo
                else HistoricoAcessoImplantacao.REVOGADO
            )

            HistoricoAcessoImplantacao.objects.create(
                usuario=obj.usuario,
                acao=acao,
                realizado_por=request.user,
            )

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HistoricoAcessoImplantacao)
class HistoricoAcessoImplantacaoAdmin(admin.ModelAdmin):
    list_display = (
        "usuario",
        "acao",
        "realizado_por",
        "realizado_em",
    )
    list_filter = ("acao", "realizado_em")
    search_fields = (
        "usuario__username",
        "realizado_por__username",
    )
    readonly_fields = (
        "usuario",
        "acao",
        "realizado_por",
        "realizado_em",
        "observacao",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
