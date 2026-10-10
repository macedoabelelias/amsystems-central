
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from financeiro.models import ContaReceber
from financeiro.servicos import registrar_recebimento

from django.contrib.auth.decorators import login_required


ZERO = Decimal("0.00")


@login_required
def listar_contas_receber(request):
    contas = (
        ContaReceber.objects
        .select_related("cliente", "contrato", "licenca")
        .prefetch_related("recebimentos")
        .order_by("data_vencimento", "id")
    )

    busca = request.GET.get("busca", "").strip()
    status = request.GET.get("status", "").strip()
    vencimento = request.GET.get("vencimento", "").strip()

    if busca:
        contas = contas.filter(
            Q(cliente__nome_razao_social__icontains=busca)
            | Q(cliente__codigo_cliente__icontains=busca)
            | Q(descricao__icontains=busca)
            | Q(referencia__icontains=busca)
            | Q(contrato__numero__icontains=busca)
        )

    if status in dict(ContaReceber.Status.choices):
        contas = contas.filter(status=status)

    hoje = timezone.localdate()

    if vencimento == "vencidas":
        contas = contas.filter(
            data_vencimento__lt=hoje
        ).exclude(
            status__in=[
                ContaReceber.Status.PAGO,
                ContaReceber.Status.CANCELADO,
            ]
        )

    elif vencimento == "a_vencer":
        contas = contas.filter(
            data_vencimento__gte=hoje
        ).exclude(
            status__in=[
                ContaReceber.Status.PAGO,
                ContaReceber.Status.CANCELADO,
            ]
        )

    contas = contas.exclude(
        status=ContaReceber.Status.CANCELADO
    )

    total_original = ZERO
    total_recebido = ZERO
    total_pendente = ZERO

    for conta in contas:
        recebido = sum(
            (
                item.valor
                for item in conta.recebimentos.all()
            ),
            ZERO,
        )

        saldo = max(
            conta.valor_original - recebido,
            ZERO,
        )

        conta.total_recebido = recebido
        conta.saldo_pendente = saldo

        total_original += conta.valor_original
        total_recebido += recebido
        total_pendente += saldo

    contexto = {
        "contas": contas,
        "busca": busca,
        "status": status,
        "vencimento": vencimento,
        "total_original": total_original,
        "total_recebido": total_recebido,
        "total_pendente": total_pendente,
        "opcoes_status": ContaReceber.Status.choices,
        "hoje": hoje,
    }

    return render(
        request,
        "financeiro/contas_receber.html",
        contexto,
    )


@login_required
@require_POST
def registrar_pagamento_view(request, conta_id):
    conta = get_object_or_404(
        ContaReceber,
        pk=conta_id,
    )

    try:
        registrar_recebimento(
            conta_id=conta.pk,
            valor=request.POST.get("valor", ""),
            forma_pagamento=request.POST.get(
                "forma_pagamento", ""
            ),
            data_recebimento=(
                request.POST.get("data_recebimento") or None
            ),
            identificacao=request.POST.get(
                "identificacao", ""
            ),
            observacoes=request.POST.get(
                "observacoes", ""
            ),
        )

        messages.success(
            request,
            "Recebimento registrado com sucesso.",
        )

    except ValidationError as exc:
        for erro in exc.messages:
            messages.error(request, erro)

    except (DatabaseError, ValueError):
        messages.error(
            request,
            "Não foi possível registrar o recebimento. "
            "Verifique os dados e tente novamente.",
        )

    return redirect("contas_receber")
