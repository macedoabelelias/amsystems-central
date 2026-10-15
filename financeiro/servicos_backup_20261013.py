
from django.db import transaction
from django.utils import timezone

from financeiro.models import Recebimento

from decimal import Decimal
from datetime import date

from django.core.exceptions import ValidationError
from django.db.models import Sum

from contratos.models import Contrato
from financeiro.models import ContaReceber


ZERO = Decimal("0.00")


def validar_contrato_para_cobranca(contrato):
    """
    Valida se um contrato pode gerar cobranças financeiras.
    Não cria cobranças nem altera registros.
    """

    if not isinstance(contrato, Contrato):
        raise ValidationError(
            "O contrato informado é inválido."
        )

    numero = (contrato.numero or "").strip().upper()

    if "TESTE" in numero:
        raise ValidationError(
            "Contratos de teste não podem gerar cobranças."
        )

    if contrato.status != Contrato.Status.ATIVO:
        raise ValidationError(
            "Somente contratos ativos podem gerar cobranças."
        )

    if contrato.valor_recorrente < ZERO:
        raise ValidationError(
            "O valor recorrente não pode ser negativo."
        )

    if contrato.valor_implantacao < ZERO:
        raise ValidationError(
            "O valor da implantação não pode ser negativo."
        )

    return True


def total_recebido(conta):
    """
    Retorna a soma dos recebimentos registrados para uma conta.
    """

    resultado = conta.recebimentos.aggregate(
        total=Sum("valor")
    )

    return resultado["total"] or ZERO


def saldo_conta(conta):
    """
    Retorna o saldo pendente da conta, sem permitir saldo negativo.
    """

    saldo = conta.valor_original - total_recebido(conta)

    return max(saldo, ZERO)


def resumo_financeiro(contas=None):
    """
    Calcula os totais das contas a receber.

    Contas canceladas são excluídas dos indicadores.
    Os valores recebidos são calculados a partir dos
    registros de recebimento vinculados às contas.
    """

    if contas is None:
        contas = ContaReceber.objects.all()

    contas_validas = contas.exclude(
        status=ContaReceber.Status.CANCELADO
    )

    total_original = ZERO
    total_pago = ZERO
    total_pendente = ZERO

    for conta in contas_validas.prefetch_related("recebimentos"):
        recebido = sum(
            (
                recebimento.valor
                for recebimento in conta.recebimentos.all()
            ),
            ZERO,
        )

        total_original += conta.valor_original
        total_pago += recebido
        total_pendente += max(
            conta.valor_original - recebido,
            ZERO,
        )

    return {
        "total_contas": total_original,
        "total_recebido": total_pago,
        "total_pendente": total_pendente,
    }


def registrar_recebimento(
    conta_id,
    valor,
    forma_pagamento,
    data_recebimento=None,
    identificacao="",
    observacoes="",
):
    """
    Registra um recebimento parcial ou total de uma conta.

    Bloqueia contas canceladas ou quitadas e impede
    recebimentos superiores ao saldo pendente.
    """

    from decimal import Decimal, InvalidOperation
    from django.core.exceptions import ValidationError

    try:
        valor = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError("Informe um valor válido.")

    if not valor.is_finite() or valor <= ZERO:
        raise ValidationError(
            "O valor do recebimento deve ser maior que zero."
        )

    if valor != valor.quantize(Decimal("0.01")):
        raise ValidationError(
            "O recebimento deve ter no máximo duas casas decimais."
        )

    formas_validas = {
        escolha[0]
        for escolha in Recebimento.FormaPagamento.choices
    }

    if forma_pagamento not in formas_validas:
        raise ValidationError(
            "Selecione uma forma de pagamento válida."
        )

    
    if data_recebimento is None or data_recebimento == "":
        data_recebimento = timezone.localdate()

    elif isinstance(data_recebimento, str):
        try:
            data_recebimento = date.fromisoformat(data_recebimento)
        except ValueError:
            raise ValidationError(
                "Informe uma data de recebimento válida."
            )

    if not isinstance(data_recebimento, date):
        raise ValidationError(
            "Informe uma data de recebimento válida."
        )


    with transaction.atomic():
        conta = (
            ContaReceber.objects
            .select_for_update()
            .get(pk=conta_id)
        )

        if conta.status == ContaReceber.Status.CANCELADO:
            raise ValidationError(
                "Não é permitido receber uma conta cancelada."
            )

        if conta.status == ContaReceber.Status.PAGO:
            raise ValidationError(
                "Esta conta já está quitada."
            )

        saldo_atual = saldo_conta(conta)

        if saldo_atual <= ZERO:
            raise ValidationError(
                "Esta conta não possui saldo pendente."
            )

        if valor > saldo_atual:
            raise ValidationError(
                f"O recebimento excede o saldo pendente "
                f"de R$ {saldo_atual:.2f}."
            )

        recebimento = Recebimento.objects.create(
            conta_receber=conta,
            data_recebimento=data_recebimento,
            valor=valor,
            forma_pagamento=forma_pagamento,
            identificacao=identificacao.strip(),
            observacoes=observacoes.strip(),
        )

        novo_saldo = saldo_atual - valor

        if novo_saldo == ZERO:
            conta.status = ContaReceber.Status.PAGO
        else:
            conta.status = ContaReceber.Status.PARCIAL

        conta.save(update_fields=["status", "atualizado_em"])

        return recebimento

