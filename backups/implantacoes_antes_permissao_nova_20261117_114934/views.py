from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.core.exceptions import ValidationError
from django.utils import timezone

from .forms import (
    ImplantacaoForm,
    ContatoImplantacaoForm,
    ArquivoImplantacaoForm,
    ReinstalacaoForm,
    AcompanhamentoReinstalacaoForm,
    ResponsavelImplantacaoForm,
)

from django.views.decorators.http import require_POST
from django.core.files.storage import default_storage
from django.http import FileResponse, JsonResponse, HttpResponseForbidden
from clientes.models import Cliente

from functools import wraps
import logging

from .models import (
    Implantacao,
    HistoricoImplantacao,
    ContatoImplantacao,
    ArquivoImplantacao,
    Reinstalacao,
    AcessoImplantacao,
)


def acesso_implantacao_required(admin_only=False):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            usuario = request.user

            if usuario.is_superuser:
                return view_func(request, *args, **kwargs)

            if admin_only:
                return HttpResponseForbidden(
                    "Operação exclusiva do Administrador."
                )

            autorizado = AcessoImplantacao.objects.filter(
                usuario=usuario,
                ativo=True,
            ).exists()

            if not autorizado:
                return HttpResponseForbidden("Acesso não autorizado.")

            return view_func(request, *args, **kwargs)

        return wrapper
    return decorator


# ============================================================
# CONTROLE CENTRALIZADO DE ACESSO ÀS IMPLANTAÇÕES
# ============================================================

def queryset_implantacoes_usuario(request):
    """
    Administrador visualiza todas as implantações.
    Funcionário visualiza somente as implantações atribuídas a ele.
    """
    queryset = Implantacao.objects.all()

    if not request.user.is_superuser:
        queryset = queryset.filter(
            responsavel_implantacao=request.user
        )

    return queryset


def get_implantacao_permitida(request, pk, queryset=None):
    """
    Busca uma implantação respeitando o responsável do usuário.
    Retorna 404 quando a implantação não pertence ao funcionário.
    """
    if queryset is None:
        queryset = queryset_implantacoes_usuario(request)

    return get_object_or_404(queryset, pk=pk)


# ============================================================
# DADOS DO CLIENTE PARA IMPLANTAÇÃO
# ============================================================

@acesso_implantacao_required()
def dados_cliente_implantacao(request, cliente_id):

    if not request.user.is_superuser:
        cliente_autorizado = queryset_implantacoes_usuario(
            request
        ).filter(
            cliente_id=cliente_id
        ).exists()

        if not cliente_autorizado:
            return HttpResponseForbidden(
                "Você não possui acesso a este cliente."
            )

    cliente = get_object_or_404(
        Cliente,
        pk=cliente_id,
        ativo=True
    )

    return JsonResponse({
        "responsavel": cliente.responsavel or "",
        "email": cliente.email or "",
        "telefone": cliente.celular or cliente.telefone or "",
    })


# ============================================================
# LISTAR IMPLANTAÇÕES
# ============================================================

@acesso_implantacao_required()
def listar_implantacoes(request):

    implantacoes = (
        queryset_implantacoes_usuario(request)
        .select_related(
            "cliente",
            "contrato",
            "contrato__plano",
            "licenca",
        )
    )

    busca = request.GET.get("busca", "").strip()
    etapa = request.GET.get("etapa", "").strip()

    if busca:
        implantacoes = implantacoes.filter(
            Q(codigo__icontains=busca)
            | Q(cliente__codigo_cliente__icontains=busca)
            | Q(cliente__nome_razao_social__icontains=busca)
            | Q(cliente__nome_fantasia__icontains=busca)
            | Q(contrato__numero__icontains=busca)
        )

    etapas_validas = [
        valor for valor, rotulo in Implantacao.Etapa.choices
    ]

    if etapa in etapas_validas:
        implantacoes = implantacoes.filter(etapa=etapa)

    return render(
        request,
        "implantacoes.html",
        {
            "implantacoes": implantacoes,
            "busca": busca,
            "etapa_selecionada": etapa,
            "etapas": Implantacao.Etapa.choices,
        },
    )


# ============================================================
# NOVA IMPLANTAÇÃO
# EXCLUSIVO DO ADMINISTRADOR
# ============================================================

@acesso_implantacao_required(admin_only=True)
def nova_implantacao(request):

    if request.method == "POST":
        form = ImplantacaoForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    implantacao = form.save(commit=False)
                    implantacao.criado_por = request.user
                    implantacao.atualizado_por = request.user
                    implantacao.full_clean()
                    implantacao.save()

                    HistoricoImplantacao.objects.create(
                        implantacao=implantacao,
                        etapa_anterior="",
                        etapa_nova=implantacao.etapa,
                        descricao="Implantação inicial cadastrada.",
                        usuario=request.user,
                    )

                messages.success(
                    request,
                    "Implantação cadastrada com sucesso.",
                )

                return redirect(
                    "detalhes_implantacao",
                    pk=implantacao.pk,
                )

            except IntegrityError:
                form.add_error(
                    "contrato",
                    "Este contrato já possui uma implantação associada."
                )

            except ValidationError as erro:
                if hasattr(erro, "message_dict"):
                    for campo, erros in erro.message_dict.items():
                        for mensagem in erros:
                            form.add_error(campo, mensagem)
                else:
                    form.add_error(None, erro)

    else:
        form = ImplantacaoForm()

    return render(
        request,
        "implantacao_form.html",
        {
            "form": form,
            "titulo": "Nova implantação",
        },
    )


# ============================================================
# DETALHES DA IMPLANTAÇÃO
# ============================================================

@acesso_implantacao_required()
def detalhes_implantacao(request, pk):

    implantacao = get_implantacao_permitida(
        request,
        pk,
        queryset=(
            queryset_implantacoes_usuario(request)
            .select_related(
                "cliente",
                "contrato",
                "contrato__plano",
                "licenca",
                "criado_por",
                "atualizado_por",
                "responsavel_implantacao",
            )
            .prefetch_related(
                "historico__usuario",
                "contatos__usuario",
                "arquivos__enviado_por",
                "reinstalacoes__responsavel",
            )
        ),
    )

    return render(
        request,
        "implantacao_detalhes.html",
                {
            "implantacao": implantacao,
            "etapas": Implantacao.Etapa.choices,
            "form_responsavel": ResponsavelImplantacaoForm(
                instance=implantacao
            ),
        },
    )

# ============================================================
# ATRIBUIR RESPONSÁVEL PELA IMPLANTAÇÃO
# EXCLUSIVO DO ADMINISTRADOR
# ============================================================

@acesso_implantacao_required(admin_only=True)
@require_POST
def atribuir_responsavel_implantacao(request, pk):

    with transaction.atomic():

        implantacao = get_object_or_404(
            Implantacao.objects.select_for_update(),
            pk=pk,
        )

        responsavel_anterior = implantacao.responsavel_implantacao

        form = ResponsavelImplantacaoForm(
            request.POST,
            instance=implantacao,
        )

        if form.is_valid():

            implantacao = form.save(commit=False)
            novo_responsavel = implantacao.responsavel_implantacao

            id_anterior = (
                responsavel_anterior.pk
                if responsavel_anterior else None
            )

            id_novo = (
                novo_responsavel.pk
                if novo_responsavel else None
            )

            if id_anterior != id_novo:

                implantacao.atualizado_por = request.user
                implantacao.save()

                nome_anterior = (
                    responsavel_anterior.get_full_name()
                    or responsavel_anterior.username
                    if responsavel_anterior
                    else "Nenhum responsável"
                )

                nome_novo = (
                    novo_responsavel.get_full_name()
                    or novo_responsavel.username
                    if novo_responsavel
                    else "Nenhum responsável"
                )

                HistoricoImplantacao.objects.create(
                    implantacao=implantacao,
                    etapa_anterior="",
                    etapa_nova="",
                    descricao=(
                        f"Responsável pela implantação alterado "
                        f"de {nome_anterior} para {nome_novo}."
                    ),
                    usuario=request.user,
                )

                messages.success(
                    request,
                    "Responsável pela implantação atualizado com sucesso.",
                )

            else:
                messages.info(
                    request,
                    "Nenhuma alteração de responsável foi realizada.",
                )

        else:
            for erros in form.errors.values():
                for erro in erros:
                    messages.error(request, erro)

    return redirect(
        "detalhes_implantacao",
        pk=pk,
    )

# ============================================================
# NOVO CONTATO
# ============================================================

@acesso_implantacao_required()
def novo_contato_implantacao(request, pk):

    implantacao = get_implantacao_permitida(request, pk)

    if request.method == "POST":
        form = ContatoImplantacaoForm(request.POST)

        if form.is_valid():
            contato = form.save(commit=False)
            contato.implantacao = implantacao
            contato.usuario = request.user
            contato.save()

            messages.success(
                request,
                "Contato registrado com sucesso.",
            )

            return redirect(
                "detalhes_implantacao",
                pk=implantacao.pk,
            )

    else:
        form = ContatoImplantacaoForm()

    return render(
        request,
        "implantacao_contato_form.html",
        {
            "form": form,
            "implantacao": implantacao,
        },
    )


# ============================================================
# NOVA REINSTALAÇÃO
# ============================================================

@acesso_implantacao_required()
def nova_reinstalacao(request, pk):

    implantacao = get_implantacao_permitida(request, pk)

    if request.method == "POST":
        form = ReinstalacaoForm(request.POST)

        if form.is_valid():
            reinstalacao = form.save(commit=False)
            reinstalacao.implantacao = implantacao
            reinstalacao.status = Reinstalacao.Status.ABERTA

            try:
                reinstalacao.full_clean()

                with transaction.atomic():
                    reinstalacao.save()

                messages.success(
                    request,
                    "Solicitação de reinstalação registrada com sucesso.",
                )

                return redirect(
                    "detalhes_implantacao",
                    pk=implantacao.pk,
                )

            except ValidationError as erro:
                if hasattr(erro, "message_dict"):
                    for campo, erros in erro.message_dict.items():
                        for mensagem in erros:
                            form.add_error(campo, mensagem)
                else:
                    form.add_error(None, erro)

    else:
        form = ReinstalacaoForm()

    return render(
        request,
        "implantacao_reinstalacao_form.html",
        {
            "form": form,
            "implantacao": implantacao,
        },
    )


# ============================================================
# EXCLUIR CONTATO
# EXCLUSIVO DO ADMINISTRADOR
# ============================================================

@acesso_implantacao_required(admin_only=True)
@require_POST
def excluir_contato_implantacao(request, pk, contato_id):

    implantacao = get_implantacao_permitida(request, pk)

    contato = get_object_or_404(
        ContatoImplantacao,
        pk=contato_id,
        implantacao=implantacao,
    )

    contato.delete()

    messages.success(
        request,
        "Contato excluído com sucesso.",
    )

    return redirect(
        "detalhes_implantacao",
        pk=implantacao.pk,
    )


# ============================================================
# NOVO ARQUIVO
# ============================================================

@acesso_implantacao_required()
def novo_arquivo_implantacao(request, pk):

    implantacao = get_implantacao_permitida(request, pk)

    if request.method == "POST":
        form = ArquivoImplantacaoForm(
            request.POST,
            request.FILES,
            implantacao=implantacao,
        )

        if form.is_valid():
            arquivo = form.save(commit=False)
            arquivo.implantacao = implantacao
            arquivo.enviado_por = request.user

            try:
                arquivo.full_clean()

                with transaction.atomic():
                    arquivo.save()

                messages.success(
                    request,
                    "Arquivo enviado com sucesso.",
                )

                return redirect(
                    "detalhes_implantacao",
                    pk=implantacao.pk,
                )

            except Exception:
                if (
                    arquivo.arquivo
                    and arquivo.arquivo.name
                    and arquivo.arquivo._committed
                ):
                    try:
                        default_storage.delete(
                            arquivo.arquivo.name
                        )
                    except Exception:
                        logging.exception(
                            "Falha ao remover arquivo após "
                            "erro no envio da implantação %s.",
                            implantacao.pk,
                        )

                logging.exception(
                    "Falha ao enviar arquivo da implantação %s.",
                    implantacao.pk,
                )

                messages.error(
                    request,
                    "Não foi possível armazenar o arquivo. "
                    "Verifique o arquivo e tente novamente.",
                )

    else:
        form = ArquivoImplantacaoForm(
            implantacao=implantacao,
        )

    return render(
        request,
        "implantacao_arquivo_form.html",
        {
            "form": form,
            "implantacao": implantacao,
        },
    )


# ============================================================
# ALTERAR ETAPA
# ============================================================

@acesso_implantacao_required()
@require_POST
def alterar_etapa_implantacao(request, pk):

    try:
        with transaction.atomic():

            implantacao = get_implantacao_permitida(
                request,
                pk,
                queryset=(
                    queryset_implantacoes_usuario(request)
                    .select_for_update()
                ),
            )

            nova_etapa = request.POST.get("etapa", "").strip()
            descricao = request.POST.get("descricao", "").strip()

            etapas_validas = dict(Implantacao.Etapa.choices)

            if (
                nova_etapa == Implantacao.Etapa.CONCLUIDA
                and not request.user.is_superuser
            ):
                messages.error(
                    request,
                    "Somente o Administrador pode concluir uma implantação.",
                )

            elif nova_etapa not in etapas_validas:
                messages.error(request, "Etapa inválida.")

            elif nova_etapa == implantacao.etapa:
                messages.warning(
                    request,
                    "A implantação já está nesta etapa.",
                )

            else:
                etapa_anterior = implantacao.etapa

                implantacao.etapa = nova_etapa
                implantacao.atualizado_por = request.user
                implantacao.save()

                HistoricoImplantacao.objects.create(
                    implantacao=implantacao,
                    etapa_anterior=etapa_anterior,
                    etapa_nova=nova_etapa,
                    descricao=(
                        descricao
                        or "Etapa da implantação atualizada."
                    ),
                    usuario=request.user,
                )

                messages.success(
                    request,
                    "Etapa da implantação atualizada com sucesso.",
                )

    except IntegrityError:
        messages.error(
            request,
            "Não foi possível registrar a alteração por um conflito no banco de dados.",
        )

    return redirect("detalhes_implantacao", pk=pk)


# ============================================================
# BAIXAR ARQUIVO
# ============================================================

@acesso_implantacao_required()
def baixar_arquivo_implantacao(request, pk, arquivo_id):

    implantacao = get_implantacao_permitida(request, pk)

    arquivo = get_object_or_404(
        ArquivoImplantacao,
        pk=arquivo_id,
        implantacao=implantacao,
    )

    if not arquivo.arquivo:
        messages.error(request, "Arquivo não encontrado.")
        return redirect("detalhes_implantacao", pk=pk)

    try:
        arquivo_aberto = default_storage.open(
            arquivo.arquivo.name,
            "rb",
        )
    except FileNotFoundError:
        messages.error(request, "O arquivo não está disponível.")
        return redirect("detalhes_implantacao", pk=pk)

    nome_arquivo = arquivo.arquivo.name.rsplit("/", 1)[-1]

    return FileResponse(
        arquivo_aberto,
        as_attachment=True,
        filename=nome_arquivo,
    )


# ============================================================
# ACOMPANHAR REINSTALAÇÃO
# ============================================================

@acesso_implantacao_required()
def acompanhar_reinstalacao(request, pk, reinstalacao_id):

    implantacao = get_implantacao_permitida(request, pk)

    if request.method == "POST":
        try:
            with transaction.atomic():

                reinstalacao = get_object_or_404(
                    Reinstalacao.objects.select_for_update(),
                    pk=reinstalacao_id,
                    implantacao=implantacao,
                )

                status_finais = [
                    Reinstalacao.Status.CONCLUIDA,
                    Reinstalacao.Status.CANCELADA,
                ]

                if reinstalacao.status in status_finais:
                    messages.warning(
                        request,
                        "Esta reinstalação já foi encerrada e não pode ser alterada.",
                    )

                    return render(
                        request,
                        "implantacao_reinstalacao_detalhes.html",
                        {
                            "implantacao": implantacao,
                            "reinstalacao": reinstalacao,
                            "form": None,
                            "somente_leitura": True,
                        },
                    )

                form = AcompanhamentoReinstalacaoForm(
                    request.POST,
                    instance=reinstalacao,
                )

                if form.is_valid():
                    reinstalacao_atualizada = form.save(commit=False)

                    if (
                        reinstalacao_atualizada.status
                        == Reinstalacao.Status.CONCLUIDA
                    ):
                        if not reinstalacao.data_conclusao:
                            reinstalacao_atualizada.data_conclusao = (
                                timezone.now()
                            )

                    elif (
                        reinstalacao_atualizada.status
                        == Reinstalacao.Status.CANCELADA
                    ):
                        reinstalacao_atualizada.data_conclusao = None

                    else:
                        reinstalacao_atualizada.data_conclusao = None

                    reinstalacao_atualizada.full_clean()
                    reinstalacao_atualizada.save()

                    messages.success(
                        request,
                        "Acompanhamento da reinstalação atualizado com sucesso.",
                    )

                    return redirect(
                        "acompanhar_reinstalacao",
                        pk=implantacao.pk,
                        reinstalacao_id=reinstalacao.pk,
                    )

        except ValidationError as erro:
            if hasattr(erro, "message_dict"):
                for campo, erros in erro.message_dict.items():
                    for mensagem in erros:
                        form.add_error(campo, mensagem)
            else:
                form.add_error(None, erro)

    else:
        reinstalacao = get_object_or_404(
            Reinstalacao,
            pk=reinstalacao_id,
            implantacao=implantacao,
        )

        status_finais = [
            Reinstalacao.Status.CONCLUIDA,
            Reinstalacao.Status.CANCELADA,
        ]

        if reinstalacao.status in status_finais:
            messages.warning(
                request,
                "Esta reinstalação já foi encerrada e não pode ser alterada.",
            )

            return render(
                request,
                "implantacao_reinstalacao_detalhes.html",
                {
                    "implantacao": implantacao,
                    "reinstalacao": reinstalacao,
                    "form": None,
                    "somente_leitura": True,
                },
            )

        form = AcompanhamentoReinstalacaoForm(
            instance=reinstalacao,
        )

    return render(
        request,
        "implantacao_reinstalacao_detalhes.html",
        {
            "implantacao": implantacao,
            "reinstalacao": reinstalacao,
            "form": form,
            "somente_leitura": False,
        },
    )