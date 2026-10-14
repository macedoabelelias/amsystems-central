from datetime import date
from decimal import Decimal

from django.test import TestCase

from clientes.models import Cliente
from contratos.models import Contrato
from financeiro.models import ContaReceber
from licencas.models import Licenca
from planos.models import Plano


class AtivacaoContratoTests(TestCase):

    def setUp(self):
        self.cliente = Cliente.objects.create(
            cpf_cnpj="12345678000195",
            nome_razao_social="Cliente de Teste de Ativação",
            email="ativacao@example.com",
        )

        self.plano = Plano.objects.create(
            codigo="PLANO-ATIVACAO-TESTE",
            nome="Plano de Ativação",
            valor_mensal=Decimal("120.00"),
            valor_anual=Decimal("1200.00"),
            maximo_maquinas=2,
        )

    def criar_contrato(self):
        return Contrato.objects.create(
            numero="CT-ATIVACAO-001",
            cliente=self.cliente,
            plano=self.plano,
            tipo_cobranca=Contrato.TipoCobranca.MENSAL,
            valor_implantacao=Decimal("0.00"),
            valor_recorrente=Decimal("120.00"),
            data_inicio=date(2026, 10, 13),
            status=Contrato.Status.RASCUNHO,
        )

    def testar_ativacao_cria_licenca_e_cobranca(self):
        contrato = self.criar_contrato()

        contrato.status = Contrato.Status.ATIVO
        contrato.save()

        self.assertEqual(
            Licenca.objects.filter(
                contrato=contrato,
                tipo=Licenca.Tipo.COMERCIAL,
            ).count(),
            1,
        )

        self.assertEqual(
            ContaReceber.objects.filter(
                contrato=contrato,
                tipo=ContaReceber.Tipo.RECORRENTE,
                competencia_inicio=contrato.data_inicio,
            ).count(),
            1,
        )

    def testar_salvar_contrato_ativo_nao_duplica_registros(self):
        contrato = self.criar_contrato()

        contrato.status = Contrato.Status.ATIVO
        contrato.save()

        contrato.observacoes = "Atualização de teste"
        contrato.save()

        self.assertEqual(
            Licenca.objects.filter(
                contrato=contrato,
                tipo=Licenca.Tipo.COMERCIAL,
            ).count(),
            1,
        )

        self.assertEqual(
            ContaReceber.objects.filter(
                contrato=contrato,
                tipo=ContaReceber.Tipo.RECORRENTE,
                competencia_inicio=contrato.data_inicio,
            ).count(),
            1,
        )
