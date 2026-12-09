
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone

from licencas.models import Licenca

from .forms import AvaliacaoForm
from .models import Avaliacao, HistoricoAvaliacao


@login_required
def listar_avaliacoes(request):
    from django.db.models import Q

    avaliacoes = Avaliacao.objects.select_related(
        "cliente",
        "licenca",
    ).all()

    busca = request.GET.get("busca", "").strip()
    status = request.GET.get("status", "").strip()

    if busca:
        avaliacoes = avaliacoes.filter(
            Q(cliente__nome_razao_social__icontains=busca)
            | Q(cliente__codigo_cliente__icontains=busca)
            | Q(licenca__codigo__icontains=busca)
            | Q(computador_autorizado__icontains=busca)
        )

    status_validos = [
        escolha[0] for escolha in Avaliacao.Status.choices
    ]

    if status in status_validos:
        avaliacoes = avaliacoes.filter(status=status)
    else:
        status = ""

    return render(
        request,
        "avaliacoes.html",
        {
            "avaliacoes": avaliacoes,
            "busca": busca,
            "status": status,
            "status_choices": Avaliacao.Status.choices,
        },
    )


@login_required
def nova_avaliacao(request):

    if request.method == "POST":
        form = AvaliacaoForm(request.POST)

        if form.is_valid():
            cliente = form.cleaned_data["cliente"]
            plano = form.cleaned_data["plano"]
            observacoes = form.cleaned_data["observacoes"]

            with transaction.atomic():

                plano = type(plano).objects.select_for_update().get(
                    pk=plano.pk
                )

                if not plano.ativo or not plano.permite_teste:
                    form.add_error(
                        "plano",
                        "Este plano não está disponível para avaliação.",
                    )
                else:
                    licenca = Licenca.objects.create(
                        cliente=cliente,
                        plano=plano,
                        contrato=None,
                        tipo=Licenca.Tipo.TESTE,
                        status=Licenca.Status.EM_TESTE,
                        periodicidade="",
                        limite_maquinas=1,
                        data_inicio=timezone.localdate(),
                        data_fim=None,
                        observacoes=observacoes,
                    )

                    avaliacao = Avaliacao.objects.create(
                        cliente=cliente,
                        licenca=licenca,
                        status=Avaliacao.Status.AGUARDANDO,
                        observacoes=observacoes,
                    )

                    HistoricoAvaliacao.objects.create(
                        avaliacao=avaliacao,
                        tipo=HistoricoAvaliacao.Tipo.EMISSAO,
                        descricao=(
                            "Avaliação emitida. "
                            "A contagem dos 30 dias começará "
                            "na primeira ativação bem-sucedida."
                        ),
                        usuario=request.user,
                    )

                    messages.success(
                        request,
                        f"Avaliação emitida com sucesso para {cliente.nome_razao_social}.",
                    )

                    return redirect("avaliacoes")

    else:
        form = AvaliacaoForm()

    return render(
        request,
        "avaliacoes_form.html",
        {
            "form": form,
            "titulo": "Nova Avaliação",
        },
    )
