from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .forms import AtivacaoForm
from .models import Ativacao


@login_required
def listar_ativacoes(request):
    busca = request.GET.get("busca", "").strip()
    status = request.GET.get("status", "").strip()

    ativacoes = Ativacao.objects.select_related(
        "licenca",
        "licenca__cliente",
        "licenca__plano",
    )

    if busca:
        ativacoes = ativacoes.filter(
            Q(codigo_ativacao__icontains=busca)
            | Q(nome_computador__icontains=busca)
            | Q(sistema_operacional__icontains=busca)
            | Q(installation_id__icontains=busca)
            | Q(licenca__codigo__icontains=busca)
            | Q(licenca__cliente__nome_razao_social__icontains=busca)
        )

    if status in dict(Ativacao.Status.choices):
        ativacoes = ativacoes.filter(status=status)

    contexto = {
        "ativacoes": ativacoes,
        "busca": busca,
        "status_selecionado": status,
        "total_ativacoes": Ativacao.objects.count(),
        "total_ativas": Ativacao.objects.filter(
            status=Ativacao.Status.ATIVA
        ).count(),
        "total_desativadas": Ativacao.objects.filter(
            status=Ativacao.Status.DESATIVADA
        ).count(),
    }

    return render(request, "ativacoes/ativacoes.html", contexto)


@login_required
def nova_ativacao(request):
    if request.method == "POST":
        form = AtivacaoForm(request.POST)

        if form.is_valid():
            ativacao = form.save()

            if ativacao.status == Ativacao.Status.DESATIVADA:
                ativacao.data_desativacao = timezone.now()
                ativacao.save(update_fields=["data_desativacao"])

            messages.success(
                request,
                f"Ativação {ativacao.codigo_ativacao} cadastrada com sucesso.",
            )
            return redirect("ativacoes")

    else:
        form = AtivacaoForm()

    return render(
        request,
        "ativacoes/ativacao_form.html",
        {
            "form": form,
            "titulo": "Nova Ativação",
            "subtitulo": "Cadastre uma nova instalação autorizada.",
            "acao": "Cadastrar ativação",
        },
    )


@login_required
def visualizar_ativacao(request, id):
    ativacao = get_object_or_404(
        Ativacao.objects.select_related(
            "licenca",
            "licenca__cliente",
            "licenca__plano",
        ),
        id=id,
    )

    return render(
        request,
        "ativacoes/ativacao_detalhes.html",
        {"ativacao": ativacao},
    )


@login_required
def editar_ativacao(request, id):
    ativacao = get_object_or_404(Ativacao, id=id)
    status_anterior = ativacao.status

    if request.method == "POST":
        form = AtivacaoForm(request.POST, instance=ativacao)

        if form.is_valid():
            ativacao = form.save()

            if (
                ativacao.status == Ativacao.Status.DESATIVADA
                and not ativacao.data_desativacao
            ):
                ativacao.data_desativacao = timezone.now()
                ativacao.save(update_fields=["data_desativacao"])

            elif (
                ativacao.status == Ativacao.Status.ATIVA
                and status_anterior == Ativacao.Status.DESATIVADA
            ):
                ativacao.data_desativacao = None
                ativacao.save(update_fields=["data_desativacao"])

            messages.success(
                request,
                f"Ativação {ativacao.codigo_ativacao} atualizada com sucesso.",
            )
            return redirect("ativacoes")

    else:
        form = AtivacaoForm(instance=ativacao)

    return render(
        request,
        "ativacoes/ativacao_form.html",
        {
            "form": form,
            "ativacao": ativacao,
            "titulo": "Editar Ativação",
            "subtitulo": "Atualize os dados da instalação.",
            "acao": "Salvar alterações",
        },
    )


@login_required
def excluir_ativacao(request, id):
    ativacao = get_object_or_404(
        Ativacao.objects.select_related("licenca", "licenca__cliente"),
        id=id,
    )

    if request.method == "POST":
        codigo = ativacao.codigo_ativacao
        ativacao.delete()

        messages.success(
            request,
            f"Ativação {codigo} excluída com sucesso.",
        )
        return redirect("ativacoes")

    return render(
        request,
        "ativacoes/ativacao_confirmar_exclusao.html",
        {"ativacao": ativacao},
    )