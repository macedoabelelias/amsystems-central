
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




def gerar_cobranca_recorrente_inicial(contrato):
    """
    Gera a primeira cobrança recorrente de um contrato ativo.
    Respeita a data final do contrato e calcula o valor proporcional
    quando o contrato termina antes do fim da competência.
    Reutiliza a cobrança existente se a competência já estiver registrada.
    """
    import calendar
    from datetime import timedelta
    from decimal import ROUND_HALF_UP

    from django.db import IntegrityError
    from django.utils import timezone

    from financeiro.models import ContaReceber

    validar_contrato_para_cobranca(contrato)

    if contrato.valor_recorrente == ZERO:
        return None

    competencia_inicio = contrato.data_inicio

    if contrato.tipo_cobranca == Contrato.TipoCobranca.MENSAL:
        ano = competencia_inicio.year
        mes = competencia_inicio.month + 1

        if mes > 12:
            mes = 1
            ano += 1

        ultimo_dia = calendar.monthrange(ano, mes)[1]
        dia = min(competencia_inicio.day, ultimo_dia)

        proxima_data = competencia_inicio.replace(
            year=ano,
            month=mes,
            day=dia,
        )

    elif contrato.tipo_cobranca == Contrato.TipoCobranca.ANUAL:
        try:
            proxima_data = competencia_inicio.replace(
                year=competencia_inicio.year + 1,
            )
        except ValueError:
            proxima_data = competencia_inicio.replace(
                year=competencia_inicio.year + 1,
                day=28,
            )

    else:
        raise ValidationError(
            "Periodicidade de cobrança do contrato inválida."
        )

    competencia_fim = proxima_data - timedelta(days=1)
    fim_cobrado = competencia_fim

    if contrato.data_fim is not None:
        fim_cobrado = min(competencia_fim, contrato.data_fim)

    dias_periodo = (competencia_fim - competencia_inicio).days + 1
    dias_cobrados = (fim_cobrado - competencia_inicio).days + 1

    if dias_periodo <= 0 or dias_cobrados <= 0:
        return None

    valor = (
        contrato.valor_recorrente
        * Decimal(dias_cobrados)
        / Decimal(dias_periodo)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    if valor <= ZERO:
        return None

    dados_cobranca = {
        "cliente": contrato.cliente,
        "licenca": None,
        "descricao": (
            f"Cobrança recorrente do contrato {contrato.numero}"
        ),
        "referencia": contrato.numero,
        "competencia_fim": fim_cobrado,
        "data_emissao": timezone.localdate(),
        "data_vencimento": competencia_inicio,
        "valor_original": valor,
        "status": ContaReceber.Status.PENDENTE,
    }

    try:
        with transaction.atomic():
            conta, criada = ContaReceber.objects.get_or_create(
                contrato=contrato,
                tipo=ContaReceber.Tipo.RECORRENTE,
                competencia_inicio=competencia_inicio,
                defaults=dados_cobranca,
            )
            return conta

    except IntegrityError:
        return ContaReceber.objects.get(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
            competencia_inicio=competencia_inicio,
        )



def gerar_proximas_cobrancas_recorrentes(data_referencia=None):
    """
    Recupera todas as competências recorrentes que já começaram
    e ainda não possuem cobrança, sem duplicar registros existentes.
    """
    import calendar
    from datetime import timedelta
    from decimal import ROUND_HALF_UP

    from django.db import IntegrityError
    from django.utils import timezone

    hoje = data_referencia or timezone.localdate()
    centavos = Decimal("0.01")
    criadas = []

    def data_mensal(data_base, meses):
        indice = data_base.year * 12 + data_base.month - 1 + meses
        ano = indice // 12
        mes = indice % 12 + 1
        dia = min(data_base.day, calendar.monthrange(ano, mes)[1])
        return date(ano, mes, dia)

    def data_anual(data_base, anos):
        try:
            return data_base.replace(year=data_base.year + anos)
        except ValueError:
            # Ex.: aniversário em 29 de fevereiro.
            return data_base.replace(
                year=data_base.year + anos,
                day=28,
            )

    contratos = Contrato.objects.filter(
        status=Contrato.Status.ATIVO,
        valor_recorrente__gt=ZERO,
    ).select_related("cliente", "plano")

    for contrato in contratos:
        try:
            validar_contrato_para_cobranca(contrato)
        except ValidationError:
            continue

        inicio_original = contrato.data_inicio

        # A cobrança inicial deve existir antes da recuperação.
        primeira = ContaReceber.objects.filter(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
            competencia_inicio=inicio_original,
        ).exists()

        if not primeira:
            continue

        if contrato.tipo_cobranca == Contrato.TipoCobranca.MENSAL:
            calcular_data = data_mensal
        elif contrato.tipo_cobranca == Contrato.TipoCobranca.ANUAL:
            calcular_data = data_anual
        else:
            continue

        periodo = 1

        while True:
            inicio = calcular_data(inicio_original, periodo)

            # Não gerar competências que ainda não começaram.
            if inicio > hoje:
                break

            # Não gerar competências posteriores ao fim do contrato.
            if contrato.data_fim and inicio > contrato.data_fim:
                break

            proximo_inicio = calcular_data(
                inicio_original,
                periodo + 1,
            )

            fim_periodo = proximo_inicio - timedelta(days=1)
            fim_cobrado = fim_periodo

            if contrato.data_fim:
                fim_cobrado = min(fim_periodo, contrato.data_fim)

            existe = ContaReceber.objects.filter(
                contrato=contrato,
                tipo=ContaReceber.Tipo.RECORRENTE,
                competencia_inicio=inicio,
            ).exists()

            if not existe:
                dias_periodo = (fim_periodo - inicio).days + 1
                dias_cobrados = (fim_cobrado - inicio).days + 1

                if dias_periodo > 0 and dias_cobrados > 0:
                    valor = (
                        contrato.valor_recorrente
                        * Decimal(dias_cobrados)
                        / Decimal(dias_periodo)
                    ).quantize(
                        centavos,
                        rounding=ROUND_HALF_UP,
                    )

                    if valor > ZERO:
                        dados = {
                            "cliente": contrato.cliente,
                            "licenca": None,
                            "descricao": (
                                "Cobrança recorrente do contrato "
                                f"{contrato.numero}"
                            ),
                            "referencia": contrato.numero,
                            "competencia_fim": fim_cobrado,
                            "data_emissao": hoje,
                            "data_vencimento": inicio,
                            "valor_original": valor,
                            "status": ContaReceber.Status.PENDENTE,
                        }

                        try:
                            with transaction.atomic():
                                conta, criada = (
                                    ContaReceber.objects.get_or_create(
                                        contrato=contrato,
                                        tipo=ContaReceber.Tipo.RECORRENTE,
                                        competencia_inicio=inicio,
                                        defaults=dados,
                                    )
                                )

                                if criada:
                                    criadas.append(conta)

                        except IntegrityError:
                            # Evita duplicação em caso de concorrência.
                            pass

            periodo += 1

    return criadas


def simular_proximas_cobrancas_recorrentes(data_referencia=None):
    """
    Lista as cobranças recorrentes que seriam geradas,
    sem criar ou alterar registros financeiros.
    """
    import calendar
    from datetime import timedelta
    from decimal import ROUND_HALF_UP

    from django.utils import timezone

    hoje = data_referencia or timezone.localdate()
    centavos = Decimal("0.01")
    previstas = []

    def data_mensal(data_base, meses):
        indice = data_base.year * 12 + data_base.month - 1 + meses
        ano = indice // 12
        mes = indice % 12 + 1
        dia = min(data_base.day, calendar.monthrange(ano, mes)[1])
        return date(ano, mes, dia)

    def data_anual(data_base, anos):
        try:
            return data_base.replace(year=data_base.year + anos)
        except ValueError:
            return data_base.replace(
                year=data_base.year + anos,
                day=28,
            )

    contratos = Contrato.objects.filter(
        status=Contrato.Status.ATIVO,
        valor_recorrente__gt=ZERO,
    ).select_related("cliente", "plano")

    for contrato in contratos:
        try:
            validar_contrato_para_cobranca(contrato)
        except ValidationError:
            continue

        inicio_original = contrato.data_inicio

        primeira_existe = ContaReceber.objects.filter(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
            competencia_inicio=inicio_original,
        ).exists()

        if not primeira_existe:
            continue

        if contrato.tipo_cobranca == Contrato.TipoCobranca.MENSAL:
            calcular_data = data_mensal
        elif contrato.tipo_cobranca == Contrato.TipoCobranca.ANUAL:
            calcular_data = data_anual
        else:
            continue

        periodo = 1

        while True:
            inicio = calcular_data(inicio_original, periodo)

            if inicio > hoje:
                break

            if contrato.data_fim and inicio > contrato.data_fim:
                break

            proximo_inicio = calcular_data(
                inicio_original,
                periodo + 1,
            )

            fim_periodo = proximo_inicio - timedelta(days=1)
            fim_cobrado = fim_periodo

            if contrato.data_fim:
                fim_cobrado = min(fim_periodo, contrato.data_fim)

            existe = ContaReceber.objects.filter(
                contrato=contrato,
                tipo=ContaReceber.Tipo.RECORRENTE,
                competencia_inicio=inicio,
            ).exists()

            if not existe:
                dias_periodo = (fim_periodo - inicio).days + 1
                dias_cobrados = (fim_cobrado - inicio).days + 1

                if dias_periodo > 0 and dias_cobrados > 0:
                    valor = (
                        contrato.valor_recorrente
                        * Decimal(dias_cobrados)
                        / Decimal(dias_periodo)
                    ).quantize(
                        centavos,
                        rounding=ROUND_HALF_UP,
                    )

                    if valor > ZERO:
                        previstas.append({
                            "contrato": contrato,
                            "cliente": contrato.cliente,
                            "competencia_inicio": inicio,
                            "competencia_fim": fim_cobrado,
                            "data_vencimento": inicio,
                            "valor_original": valor,
                        })

            periodo += 1

    return previstas
