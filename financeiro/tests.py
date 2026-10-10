
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from contratos.models import Contrato
from financeiro.servicos import validar_contrato_para_cobranca


class ValidarContratoParaCobrancaTests(TestCase):

    def testar_bloqueio_contrato_de_teste(self):
        contrato = Contrato(
            numero="CT-TESTE-AUTOMATIZADO",
            valor_implantacao=Decimal("500.00"),
            valor_recorrente=Decimal("120.00"),
            status=Contrato.Status.ATIVO,
        )

        with self.assertRaisesMessage(
            ValidationError,
            "Contratos de teste não podem gerar cobranças.",
        ):
            validar_contrato_para_cobranca(contrato)

    def testar_bloqueio_contrato_inativo(self):
        contrato = Contrato(
            numero="CT-VALIDACAO-INATIVO",
            valor_implantacao=Decimal("500.00"),
            valor_recorrente=Decimal("120.00"),
            status=Contrato.Status.SUSPENSO,
        )

        with self.assertRaisesMessage(
            ValidationError,
            "Somente contratos ativos podem gerar cobranças.",
        ):
            validar_contrato_para_cobranca(contrato)

    def testar_bloqueio_valor_recorrente_negativo(self):
        contrato = Contrato(
            numero="CT-VALIDACAO-NEGATIVO",
            valor_implantacao=Decimal("0.00"),
            valor_recorrente=Decimal("-10.00"),
            status=Contrato.Status.ATIVO,
        )

        with self.assertRaisesMessage(
            ValidationError,
            "O valor recorrente não pode ser negativo.",
        ):
            validar_contrato_para_cobranca(contrato)

    def testar_bloqueio_implantacao_negativa(self):
        contrato = Contrato(
            numero="CT-VALIDACAO-IMPLANTACAO",
            valor_implantacao=Decimal("-1.00"),
            valor_recorrente=Decimal("120.00"),
            status=Contrato.Status.ATIVO,
        )

        with self.assertRaisesMessage(
            ValidationError,
            "O valor da implantação não pode ser negativo.",
        ):
            validar_contrato_para_cobranca(contrato)
