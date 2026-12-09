from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

from avaliacoes.views import listar_avaliacoes, nova_avaliacao

from implantacoes.views import (
    listar_implantacoes,
    nova_implantacao,
    detalhes_implantacao,
    nova_reinstalacao,
    acompanhar_reinstalacao,
    alterar_etapa_implantacao,
    novo_contato_implantacao,
    excluir_contato_implantacao,
    novo_arquivo_implantacao,
    baixar_arquivo_implantacao,
    dados_cliente_implantacao,
    atribuir_responsavel_implantacao,
)

from implantacoes.acesso_views import (
    gerenciar_funcionarios_implantacao,
    alterar_acesso_funcionario_implantacao,
)

from .views import (
    administracao,
    conta_administrador,
    dashboard,
    clientes,
    novo_cliente,
    editar_cliente,
    alterar_status_cliente,
    planos,
    novo_plano,
)

from planos.views import (
    visualizar_plano,
    editar_plano,
    excluir_plano,
)

from backups.views import (
    pagina_backups,
    executar_backup_manual,
    restaurar_backup,
)

from contratos.views import (
    listar_contratos,
    novo_contrato,
    visualizar_contrato,
    editar_contrato,
    excluir_contrato,
    encerrar_contrato,
)

from licencas.views import (
    listar_licencas,
    nova_licenca,
    visualizar_licenca,
    editar_licenca,
    excluir_licenca,
    arquivar_licenca,
    listar_licencas_arquivadas,
    restaurar_licenca,
    renovar_licenca,
    suspender_licenca,
    reativar_licenca,    
)

from ativacoes.views import (
    listar_ativacoes,
    nova_ativacao,
    buscar_ativacoes_licenca,
    visualizar_ativacao,
    editar_ativacao,
    excluir_ativacao,
    gerar_codigo_inicial,
    api_ativar_instalacao,
    api_consultar_licenca,
    revogar_codigo_inicial,
)

from financeiro.views import (
    listar_contas_receber,
    registrar_pagamento_view,
)



urlpatterns = [

    path(
        "",
        dashboard,
        name="dashboard",
    ),

    path(
        "clientes/",
        clientes,
        name="clientes",
    ),

    path(
        "clientes/novo/",
        novo_cliente,
        name="novo_cliente",
    ),

    path(
        "clientes/<int:id>/editar/",
        editar_cliente,
        name="editar_cliente",
    ),

        path(
        "clientes/<int:id>/status/",
        alterar_status_cliente,
        name="alterar_status_cliente",
    ),

    path(
        "planos/",
        planos,
        name="planos",
    ),

    path(
        "planos/novo/",
        novo_plano,
        name="novo_plano",
    ),

    path(
        "planos/<int:id>/visualizar/",
        visualizar_plano,
        name="visualizar_plano",
    ),

    path(
        "planos/<int:id>/editar/",
        editar_plano,
        name="editar_plano",
    ),

    path(
        "planos/<int:id>/excluir/",
        excluir_plano,
        name="excluir_plano",
    ),

    path(
        "contratos/",
        listar_contratos,
        name="contratos",
    ),

    path(
        "contratos/novo/",
        novo_contrato,
        name="novo_contrato",
    ),

    path(
        "contratos/<int:id>/visualizar/",
        visualizar_contrato,
        name="visualizar_contrato",
    ),

    path(
        "contratos/<int:id>/editar/",
        editar_contrato,
        name="editar_contrato",
    ),

    path(
        "contratos/<int:id>/excluir/",
        excluir_contrato,
        name="excluir_contrato",
    ),

    path(
        "contratos/<int:id>/encerrar/",
        encerrar_contrato,
        name="encerrar_contrato",
    ),

        # IMPLANTAÇÕES

    path(
        "implantacoes/",
        listar_implantacoes,
        name="implantacoes",
    ),

    path(
        "implantacoes/nova/",
        nova_implantacao,
        name="nova_implantacao",
    ),

    path(
        "implantacoes/<int:pk>/",
        detalhes_implantacao,
        name="detalhes_implantacao",
    ),

    path(
    	"implantacoes/<int:pk>/reinstalacao/nova/",
    	nova_reinstalacao,
    	name="nova_reinstalacao",
    ),

    path(
        "implantacoes/<int:pk>/reinstalacao/<int:reinstalacao_id>/",
        acompanhar_reinstalacao,
        name="acompanhar_reinstalacao",
    ),

    path(
        "implantacoes/funcionarios/",
        gerenciar_funcionarios_implantacao,
        name="gerenciar_funcionarios_implantacao",
    ),

    path(
        "implantacoes/funcionarios/<int:pk>/acesso/",
        alterar_acesso_funcionario_implantacao,
        name="alterar_acesso_funcionario_implantacao",
    ),

    path(
        "implantacoes/cliente/<int:cliente_id>/dados/",
        dados_cliente_implantacao,
        name="dados_cliente_implantacao",
    ),


    path(
        "implantacoes/<int:pk>/arquivos/novo/",
        novo_arquivo_implantacao,
        name="novo_arquivo_implantacao",
    ),

    path(
        "implantacoes/<int:pk>/arquivos/<int:arquivo_id>/baixar/",
        baixar_arquivo_implantacao,
        name="baixar_arquivo_implantacao",
    ),

    path(
        "implantacoes/<int:pk>/contato/novo/",
        novo_contato_implantacao,
        name="novo_contato_implantacao",
    ),

    path(
    	"implantacoes/<int:pk>/contato/<int:contato_id>/excluir/",
    	excluir_contato_implantacao,
    	name="excluir_contato_implantacao",
    ),

    path(
        "implantacoes/<int:pk>/alterar-etapa/",
        alterar_etapa_implantacao,
        name="alterar_etapa_implantacao",
    ),

    path(
        "implantacoes/<int:pk>/responsavel/",
        atribuir_responsavel_implantacao,
        name="atribuir_responsavel_implantacao",
    ), 

    path(
        "licencas/",
        listar_licencas,
        name="licencas",
    ),

    path(
        "licencas/novo/",
        nova_licenca,
        name="nova_licenca",
    ),

    path(
        "licencas/<int:id>/visualizar/",
        visualizar_licenca,
        name="visualizar_licenca",
    ),

    path(
    	"licencas/<int:id>/renovar/",
    	renovar_licenca,
    	name="renovar_licenca",
    ),

    path(
        "licencas/<int:id>/suspender/",
        suspender_licenca,
        name="suspender_licenca",
    ),

    path(
        "licencas/<int:id>/reativar/",
        reativar_licenca,
        name="reativar_licenca",
    ),

    path(
        "licencas/<int:id>/editar/",
        editar_licenca,
        name="editar_licenca",
    ),

    path(
        "licencas/<int:id>/excluir/",
        excluir_licenca,
        name="excluir_licenca",
    ),

    path(
        "licencas/arquivadas/",
        listar_licencas_arquivadas,
        name="licencas_arquivadas",
    ),

    path(
        "licencas/<int:id>/restaurar/",
        restaurar_licenca,
        name="restaurar_licenca",
    ),

    path(
        "licencas/<int:id>/arquivar/",
        arquivar_licenca,
        name="arquivar_licenca",
    ),

    path("ativacoes/", listar_ativacoes, name="ativacoes"),
    path("ativacoes/nova/", nova_ativacao, name="nova_ativacao"),

    path(
        "ativacoes/buscar-computadores/",
        buscar_ativacoes_licenca,
        name="buscar_ativacoes_licenca",
    ),

    path("ativacoes/<int:id>/visualizar/", visualizar_ativacao, name="visualizar_ativacao"),
    path("ativacoes/<int:id>/editar/", editar_ativacao, name="editar_ativacao"),
    path("ativacoes/<int:id>/excluir/", excluir_ativacao, name="excluir_ativacao"),

    path(
        "ativacoes/codigos-iniciais/",
        gerar_codigo_inicial,
        name="gerar_codigo_inicial",
    ),

    path(
        "ativacoes/codigos-iniciais/<int:id>/revogar/",
        revogar_codigo_inicial,
        name="revogar_codigo_inicial",
    ),

    path(
        "api/ativacoes/ativar/",
        api_ativar_instalacao,
        name="api_ativar_instalacao",
    ),

    path(
        "api/licencas/consultar/",
        api_consultar_licenca,
        name="api_consultar_licenca",
    ),

    path(
        "avaliacoes/",
        listar_avaliacoes,
        name="avaliacoes",
    ),

    path(
    	"avaliacoes/nova/",
    	nova_avaliacao,
    	name="nova_avaliacao",
    ),

    path(
        "financeiro/contas-receber/",
        listar_contas_receber,
        name="contas_receber",
    ),

    path(
    	"financeiro/contas-receber/<int:conta_id>/registrar-pagamento/",
    	registrar_pagamento_view,
    	name="registrar_pagamento",
    ),


    path(
        "accounts/password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="registration/password_reset_form.html",
            email_template_name="registration/password_reset_email.html",
            subject_template_name="registration/password_reset_subject.txt",
            success_url="/accounts/password-reset/done/",
        ),
        name="password_reset",
    ),

    path(
        "accounts/password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="registration/password_reset_done.html",
        ),
        name="password_reset_done",
    ),

    path(
        "accounts/reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="registration/password_reset_confirm.html",
            success_url="/accounts/reset/done/",
        ),
        name="password_reset_confirm",
    ),

    path(
        "accounts/reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="registration/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),


    path(
        "accounts/login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html"
        ),
        name="login",
    ),

    path(
        "accounts/logout/",
        auth_views.LogoutView.as_view(
            next_page="login"
        ),
        name="logout",
    ),

    path(
    	"administracao/",
    	administracao,
    	name="administracao",
    ),

    path(
        "administracao/conta/",
        conta_administrador,
        name="conta_administrador",
    ),

    path(
    	"backups/",
    	pagina_backups,
    	name="backups",
    ),

    path(
        "backups/executar/",
        executar_backup_manual,
        name="executar_backup_manual",
    ),

    
    path(
        "backups/restaurar/",
        restaurar_backup,
        name="restaurar_backup",
    ),


    path(
        "admin/",
        admin.site.urls,
    ),

    path(
        "meu-perfil/",
        views.meu_perfil,
        name="meu_perfil",
    ),
]
