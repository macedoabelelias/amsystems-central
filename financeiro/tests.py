from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from clientes.models import Cliente
from contratos.models import Contrato
from financeiro.models import ContaReceber
from financeiro.servicos import (
    gerar_cobranca_recorrente_inicial,
    gerar_proximas_cobrancas_recorrentes,
    simular_proximas_cobrancas_recorrentes,
    validar_contrato_para_cobranca,
)
from planos.models import Plano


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


class GerarCobrancaRecorrenteInicialTests(TestCase):

    def setUp(self):
        self.cliente = Cliente.objects.create(
            cpf_cnpj="12345678000195",
            nome_razao_social="Cliente de Teste Automatizado",
            email="teste@example.com",
        )

        self.plano = Plano.objects.create(
            codigo="PLANO-TESTE-COBRANCA",
            nome="Plano de Teste de Cobrança",
            valor_mensal=Decimal("120.00"),
            valor_anual=Decimal("1200.00"),
            maximo_maquinas=1,
        )


    def criar_contrato(
        self,
        numero="CT-COBRANCA-001",
        tipo=Contrato.TipoCobranca.MENSAL,
        inicio=date(2026, 10, 13),
        valor=Decimal("120.00"),
        fim=None,
    ):
        return Contrato.objects.create(
            numero=numero,
            cliente=self.cliente,
            plano=self.plano,
            tipo_cobranca=tipo,
            valor_implantacao=Decimal("0.00"),
            valor_recorrente=valor,
            data_inicio=inicio,
            data_fim=fim,
            status=Contrato.Status.ATIVO,
        )


    def testar_criacao_da_cobranca_inicial_mensal(self):
        contrato = self.criar_contrato()

        conta = gerar_cobranca_recorrente_inicial(contrato)

        self.assertIsNotNone(conta)
        self.assertEqual(conta.contrato, contrato)
        self.assertEqual(conta.cliente, self.cliente)
        self.assertEqual(conta.tipo, ContaReceber.Tipo.RECORRENTE)
        self.assertEqual(conta.competencia_inicio, date(2026, 10, 13))
        self.assertEqual(conta.competencia_fim, date(2026, 11, 12))
        self.assertEqual(conta.data_vencimento, date(2026, 10, 13))
        self.assertEqual(conta.valor_original, Decimal("120.00"))
        self.assertEqual(conta.status, ContaReceber.Status.PENDENTE)

    def testar_nao_duplica_cobranca_inicial(self):
        contrato = self.criar_contrato()

        primeira = gerar_cobranca_recorrente_inicial(contrato)
        segunda = gerar_cobranca_recorrente_inicial(contrato)

        self.assertEqual(primeira.pk, segunda.pk)
        self.assertEqual(
            ContaReceber.objects.filter(
                contrato=contrato,
                tipo=ContaReceber.Tipo.RECORRENTE,
                competencia_inicio=contrato.data_inicio,
            ).count(),
            1,
        )

    def testar_nao_cria_cobranca_com_valor_zero(self):
        contrato = self.criar_contrato(
            numero="CT-COBRANCA-ZERO",
            valor=Decimal("0.00"),
        )

        conta = gerar_cobranca_recorrente_inicial(contrato)

        self.assertIsNone(conta)
        self.assertFalse(
            ContaReceber.objects.filter(contrato=contrato).exists()
        )

    def testar_periodo_mensal_iniciado_no_fim_do_mes(self):
        contrato = self.criar_contrato(
            numero="CT-COBRANCA-FIM-MES",
            inicio=date(2026, 1, 31),
        )

        conta = gerar_cobranca_recorrente_inicial(contrato)

        self.assertEqual(conta.competencia_inicio, date(2026, 1, 31))
        self.assertEqual(conta.competencia_fim, date(2026, 2, 27))



    def testar_cobranca_inicial_proporcional_ao_termino(self):
        contrato = self.criar_contrato(
            numero="CT-COBRANCA-INICIAL-PROP",
            inicio=date(2026, 10, 13),
            fim=date(2026, 10, 22),
        )

        conta = gerar_cobranca_recorrente_inicial(contrato)

        self.assertEqual(conta.competencia_fim, date(2026, 10, 22))
        self.assertEqual(conta.valor_original, Decimal("38.71"))



class GerarProximasCobrancasRecorrentesTests(TestCase):

    def setUp(self):
        self.cliente = Cliente.objects.create(
            cpf_cnpj="98765432000110",
            nome_razao_social="Cliente Teste Próximas Cobranças",
            email="proximas@example.com",
        )

        self.plano = Plano.objects.create(
            codigo="PLANO-PROXIMAS-001",
            nome="Plano Próximas Cobranças",
            valor_mensal=Decimal("120.00"),
            valor_anual=Decimal("1200.00"),
            maximo_maquinas=1,
        )

    def criar_contrato(
        self,
        numero,
        inicio,
        tipo=Contrato.TipoCobranca.MENSAL,
        valor=Decimal("120.00"),
        fim=None,
    ):
        contrato = Contrato.objects.create(
            numero=numero,
            cliente=self.cliente,
            plano=self.plano,
            tipo_cobranca=tipo,
            valor_implantacao=Decimal("0.00"),
            valor_recorrente=valor,
            data_inicio=inicio,
            data_fim=fim,
            status=Contrato.Status.ATIVO,
        )

        gerar_cobranca_recorrente_inicial(contrato)
        return contrato

    def test_nao_gera_cobranca_antes_da_competencia(self):
        contrato = self.criar_contrato(
            "CT-PROX-ANTECIPADA",
            date(2026, 9, 13),
        )

        contas = gerar_proximas_cobrancas_recorrentes(
            date(2026, 10, 12)
        )

        self.assertFalse(
            any(conta.contrato_id == contrato.pk for conta in contas)
        )

    def test_gera_cobranca_mensal_no_inicio_da_competencia(self):
        contrato = self.criar_contrato(
            "CT-PROX-MENSAL",
            date(2026, 9, 13),
        )

        contas = gerar_proximas_cobrancas_recorrentes(
            date(2026, 10, 13)
        )

        conta = ContaReceber.objects.get(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
            competencia_inicio=date(2026, 10, 13),
        )

        self.assertEqual(conta.valor_original, Decimal("120.00"))
        self.assertEqual(conta.competencia_fim, date(2026, 11, 12))
        self.assertIn(conta, contas)

    def test_calcula_valor_proporcional_no_ultimo_periodo(self):
        contrato = self.criar_contrato(
            "CT-PROX-PROPORCIONAL",
            date(2026, 9, 13),
            fim=date(2026, 10, 22),
        )

        contas = gerar_proximas_cobrancas_recorrentes(
            date(2026, 10, 13)
        )

        conta = ContaReceber.objects.get(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
            competencia_inicio=date(2026, 10, 13),
        )

        # De 13 a 22 de outubro: 10 dias de uma competência de 31 dias.
        self.assertEqual(conta.competencia_fim, date(2026, 10, 22))
        self.assertEqual(conta.valor_original, Decimal("38.71"))
        self.assertIn(conta, contas)

    def test_nao_duplica_proxima_cobranca(self):
        contrato = self.criar_contrato(
            "CT-PROX-SEM-DUPLICAR",
            date(2026, 9, 13),
        )

        gerar_proximas_cobrancas_recorrentes(date(2026, 10, 13))
        gerar_proximas_cobrancas_recorrentes(date(2026, 10, 13))

        quantidade = ContaReceber.objects.filter(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
            competencia_inicio=date(2026, 10, 13),
        ).count()

        self.assertEqual(quantidade, 1)

    def test_gera_cobranca_anual_na_data_correta(self):
        contrato = self.criar_contrato(
            "CT-PROX-ANUAL",
            date(2025, 10, 13),
            tipo=Contrato.TipoCobranca.ANUAL,
            valor=Decimal("1200.00"),
        )

        contas = gerar_proximas_cobrancas_recorrentes(
            date(2026, 10, 13)
        )

        conta = ContaReceber.objects.get(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
            competencia_inicio=date(2026, 10, 13),
        )

        self.assertEqual(conta.valor_original, Decimal("1200.00"))
        self.assertEqual(conta.competencia_fim, date(2027, 10, 12))
        self.assertIn(conta, contas)


    def test_recupera_todas_as_competencias_atrasadas_sem_duplicar(self):
        contrato = self.criar_contrato(
            "CT-PROX-RECUPERACAO",
            date(2026, 7, 13),
        )

        # Recupera as competências de agosto, setembro e outubro.
        contas = gerar_proximas_cobrancas_recorrentes(
            date(2026, 10, 13)
        )

        datas_esperadas = [
            date(2026, 8, 13),
            date(2026, 9, 13),
            date(2026, 10, 13),
        ]

        datas_geradas = sorted(
            conta.competencia_inicio
            for conta in contas
            if conta.contrato_id == contrato.pk
        )

        self.assertEqual(datas_geradas, datas_esperadas)

        # Executar novamente não deve criar duplicatas.
        gerar_proximas_cobrancas_recorrentes(
            date(2026, 10, 13)
        )

        for data_competencia in datas_esperadas:
            quantidade = ContaReceber.objects.filter(
                contrato=contrato,
                tipo=ContaReceber.Tipo.RECORRENTE,
                competencia_inicio=data_competencia,
            ).count()

            self.assertEqual(quantidade, 1)


    def test_simulacao_corresponde_a_geracao_real(self):
        contrato = self.criar_contrato(
            "CT-PROX-COMPATIBILIDADE",
            date(2026, 7, 13),
        )

        data_referencia = date(2026, 10, 13)

        simuladas = simular_proximas_cobrancas_recorrentes(
            data_referencia
        )

        simuladas_contrato = [
            item
            for item in simuladas
            if item["contrato"].pk == contrato.pk
        ]

        # A simulação não deve gravar as cobranças previstas.
        quantidade_antes = ContaReceber.objects.filter(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
        ).count()

        geradas = gerar_proximas_cobrancas_recorrentes(
            data_referencia
        )

        geradas_contrato = [
            conta
            for conta in geradas
            if conta.contrato_id == contrato.pk
        ]

        self.assertEqual(
            quantidade_antes,
            1,
            "A simulação não deve gravar cobranças.",
        )

        resultado_simulado = [
            (
                item["competencia_inicio"],
                item["competencia_fim"],
                item["valor_original"],
            )
            for item in simuladas_contrato
        ]

        resultado_gerado = [
            (
                conta.competencia_inicio,
                conta.competencia_fim,
                conta.valor_original,
            )
            for conta in geradas_contrato
        ]

        self.assertEqual(
            resultado_simulado,
            resultado_gerado,
        )


    def test_simulacao_ignora_contratos_de_teste(self):
        contrato = Contrato.objects.create(
            numero="CT-TESTE-SIMULACAO",
            cliente=self.cliente,
            plano=self.plano,
            tipo_cobranca=Contrato.TipoCobranca.MENSAL,
            valor_implantacao=Decimal("0.00"),
            valor_recorrente=Decimal("120.00"),
            data_inicio=date(2026, 7, 13),
            data_fim=None,
            status=Contrato.Status.RASCUNHO,
        )

        Contrato.objects.filter(pk=contrato.pk).update(
            status=Contrato.Status.ATIVO
        )
        contrato.refresh_from_db()

        previstas = simular_proximas_cobrancas_recorrentes(
            date(2026, 10, 13)
        )

        self.assertFalse(
            any(
                item["contrato"].pk == contrato.pk
                for item in previstas
            )
        )

        quantidade = ContaReceber.objects.filter(
            contrato=contrato,
            tipo=ContaReceber.Tipo.RECORRENTE,
        ).count()

        self.assertEqual(quantidade, 0)
