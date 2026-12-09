
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    ImplantacaoForm,
    ContatoImplantacaoForm,
    ArquivoImplantacaoForm,
)

from django.views.decorators.http import require_POST

from django.core.files.storage import default_storage
from django.http import FileResponse
import logging

from .models import (
    Implantacao,
    HistoricoImplantacao,
    ContatoImplantacao,
    ArquivoImplantacao,
)


@login_required
def listar_implantacoes(request):
    implantacoes = (
        Implantacao.objects
        .select_related(
            "contrato",
            "contrato__cliente",
            "contrato__plano",
            "licenca",
        )
        .all()
    )

    busca = request.GET.get("busca", "").strip()
    etapa = request.GET.get("etapa", "").strip()

    if busca:
        implantacoes = implantacoes.filter(
            Q(codigo__icontains=busca)
            | Q(contrato__numero__icontains=busca)
            | Q(
                contrato__cliente__nome_razao_social__icontains=busca
            )
            | Q(
                contrato__cliente__nome_fantasia__icontains=busca
            )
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


@login_required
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
                messages.error(
                    request,
                    "Este contrato já possui uma implantação inicial.",
                )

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


@login_required
def detalhes_implantacao(request, pk):
    implantacao = get_object_or_404(
        Implantacao.objects
        .select_related(
            "contrato",
            "contrato__cliente",
            "contrato__plano",
            "licenca",
            "criado_por",
            "atualizado_por",
        )
        .prefetch_related(
            "historico__usuario",
            "contatos__usuario",
            "arquivos__enviado_por",
            "reinstalacoes__responsavel",
        ),
        pk=pk,
    )

    return render(
        request,
        "implantacao_detalhes.html",
        {
            "implantacao": implantacao,
            "etapas": Implantacao.Etapa.choices,
        },
    )

@login_required
def novo_contato_implantacao(request, pk):
    implantacao = get_object_or_404(Implantacao, pk=pk)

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



@login_required
def novo_arquivo_implantacao(request, pk):
    implantacao = get_object_or_404(
        Implantacao,
        pk=pk,
    )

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


@login_required
@require_POST
def alterar_etapa_implantacao(request, pk):
    try:
        with transaction.atomic():
            implantacao = get_object_or_404(
                Implantacao.objects.select_for_update(),
                pk=pk,
            )

            nova_etapa = request.POST.get("etapa", "").strip()
            descricao = request.POST.get("descricao", "").strip()

            etapas_validas = dict(Implantacao.Etapa.choices)

            if nova_etapa not in etapas_validas:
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

@login_required
def baixar_arquivo_implantacao(request, pk, arquivo_id):
    arquivo = get_object_or_404(
        ArquivoImplantacao,
        pk=arquivo_id,
        implantacao_id=pk,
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