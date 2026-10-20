
from datetime import timedelta

from django.contrib import admin, messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from licencas.models import Licenca

from .models import Ativacao, CodigoAtivacaoInicial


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

    list_filter = ("status", "licenca__plano")

    search_fields = (
        "codigo_ativacao",
        "installation_id",
        "nome_computador",
        "licenca__codigo",
        "licenca__cliente__nome_razao_social",
    )

    ordering = ("-criado_em",)

    readonly_fields = (
        "codigo_ativacao",
        "installation_id",
        "data_ativacao",
        "criado_em",
        "atualizado_em",
    )


@admin.register(CodigoAtivacaoInicial)
class CodigoAtivacaoInicialAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "licenca",
        "criado_em",
        "expira_em",
        "utilizado_em",
        "revogado_em",
    )

    list_filter = ("utilizado_em", "revogado_em")

    search_fields = (
        "licenca__codigo",
        "licenca__cliente__nome_razao_social",
    )

    readonly_fields = (
        "codigo_hash",
        "criado_em",
        "utilizado_em",
        "revogado_em",
    )

    ordering = ("-criado_em",)

    def has_add_permission(self, request):
        return False

    def get_urls(self):
        urls = super().get_urls()

        urls_personalizadas = [
            path(
                "gerar/",
                self.admin_site.admin_view(self.gerar_codigo),
                name="ativacoes_codigo_inicial_gerar",
            ),
        ]

        return urls_personalizadas + urls

    
    def gerar_codigo(self, request):
        codigo_exibicao = None
        licencas = Licenca.objects.select_related(
            "cliente",
            "plano",
        ).order_by("-criado_em")

        if request.method == "POST":
            licenca_id = request.POST.get("licenca_id", "").strip()

            try:
                licenca = licencas.get(pk=licenca_id)
            except (Licenca.DoesNotExist, ValueError, TypeError):
                messages.error(
                    request,
                    "Selecione uma licença válida.",
                )
            else:
                codigo_obj = CodigoAtivacaoInicial(
                    licenca=licenca,
                    expira_em=timezone.now() + timedelta(hours=24),
                )

                codigo_exibicao = codigo_obj.definir_codigo()
                codigo_obj.save()

                messages.success(
                    request,
                    "Código inicial gerado. Copie-o agora; "
                    "o código original não será armazenado.",
                )

        context = {
            **self.admin_site.each_context(request),
            "title": "Gerar código inicial de ativação",
            "opts": self.model._meta,
            "licencas": licencas,
            "codigo_exibicao": codigo_exibicao,
        }

        return render(
            request,
            "admin/ativacoes/codigo_inicial_gerar.html",
            context,
        )
