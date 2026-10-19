
from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from clientes.models import Cliente
from planos.models import Plano
from .models import HistoricoRenovacaoLicenca, Licenca


class CicloVidaLicencaTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.usuario = get_user_model().objects.create_user(
            username="teste_ciclo_licenca",
            password="senha-temporaria-teste",
        )

        cls.cliente = Cliente.objects.create(
            cpf_cnpj="12345678000195",
            nome_razao_social="Cliente de Teste Automatizado",
            email="teste@example.com",
        )

        cls.plano = Plano.objects.create(
            codigo="PLANO-TESTE-CICLO",
            nome="Plano de Teste do Ciclo",
            valor_mensal=120,
            valor_anual=1200,
            maximo_maquinas=1,
        )

    def criar_licenca(
        self,
        status=Licenca.Status.ATIVA,
        periodicidade=Licenca.Periodicidade.MENSAL,
        data_inicio=date(2026, 10, 1),
        data_fim=date(2026, 11, 1),
    ):
        return Licenca.objects.create(
            cliente=self.cliente,
            plano=self.plano,
            tipo=Licenca.Tipo.COMERCIAL,
            status=status,
            periodicidade=periodicidade,
            data_inicio=data_inicio,
            data_fim=data_fim,
            limite_maquinas=1,
        )

    def setUp(self):
        self.client.force_login(self.usuario)

    @patch("licencas.views.timezone.localdate", return_value=date(2026, 10, 19))
    def test_renovar_licenca_ativa_registra_historico(self, _hoje):
        licenca = self.criar_licenca()

        resposta = self.client.post(
            reverse("renovar_licenca", args=[licenca.id])
        )

        licenca.refresh_from_db()
        historico = HistoricoRenovacaoLicenca.objects.get(licenca=licenca)

        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(licenca.status, Licenca.Status.ATIVA)
        self.assertEqual(licenca.data_inicio, date(2026, 10, 19))
        self.assertEqual(licenca.data_fim, date(2026, 12, 1))
        self.assertEqual(historico.vencimento_anterior, date(2026, 11, 1))
        self.assertEqual(historico.vencimento_novo, date(2026, 12, 1))
        self.assertEqual(historico.usuario, self.usuario)

    @patch("licencas.views.timezone.localdate", return_value=date(2026, 10, 19))
    def test_renovar_licenca_expirada_reinicia_pelo_dia_atual(self, _hoje):
        licenca = self.criar_licenca(
            status=Licenca.Status.EXPIRADA,
            data_fim=date(2026, 10, 10),
        )

        self.client.post(reverse("renovar_licenca", args=[licenca.id]))

        licenca.refresh_from_db()
        self.assertEqual(licenca.data_fim, date(2026, 11, 19))
        self.assertEqual(licenca.status, Licenca.Status.ATIVA)

    def test_licenca_suspensa_nao_pode_ser_renovada(self):
        licenca = self.criar_licenca(status=Licenca.Status.SUSPENSA)
        vencimento_original = licenca.data_fim

        self.client.post(reverse("renovar_licenca", args=[licenca.id]))

        licenca.refresh_from_db()
        self.assertEqual(licenca.status, Licenca.Status.SUSPENSA)
        self.assertEqual(licenca.data_fim, vencimento_original)
        self.assertFalse(
            HistoricoRenovacaoLicenca.objects.filter(licenca=licenca).exists()
        )

    def test_licenca_bloqueada_nao_pode_ser_renovada(self):
        licenca = self.criar_licenca(status=Licenca.Status.BLOQUEADA)

        self.client.post(reverse("renovar_licenca", args=[licenca.id]))

        licenca.refresh_from_db()
        self.assertEqual(licenca.status, Licenca.Status.BLOQUEADA)
        self.assertFalse(
            HistoricoRenovacaoLicenca.objects.filter(licenca=licenca).exists()
        )

    def test_licenca_cancelada_nao_pode_ser_renovada(self):
        licenca = self.criar_licenca(status=Licenca.Status.CANCELADA)

        self.client.post(reverse("renovar_licenca", args=[licenca.id]))

        licenca.refresh_from_db()
        self.assertEqual(licenca.status, Licenca.Status.CANCELADA)
        self.assertFalse(
            HistoricoRenovacaoLicenca.objects.filter(licenca=licenca).exists()
        )

    def test_suspender_licenca_ativa(self):
        licenca = self.criar_licenca()
        vencimento_original = licenca.data_fim

        resposta = self.client.post(
            reverse("suspender_licenca", args=[licenca.id])
        )

        licenca.refresh_from_db()
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(licenca.status, Licenca.Status.SUSPENSA)
        self.assertEqual(licenca.data_fim, vencimento_original)

    def test_nao_suspender_licenca_que_nao_esteja_ativa(self):
        licenca = self.criar_licenca(status=Licenca.Status.EXPIRADA)

        self.client.post(reverse("suspender_licenca", args=[licenca.id]))

        licenca.refresh_from_db()
        self.assertEqual(licenca.status, Licenca.Status.EXPIRADA)

    def test_reativar_licenca_suspensa_sem_alterar_vencimento(self):
        licenca = self.criar_licenca(status=Licenca.Status.SUSPENSA)
        vencimento_original = licenca.data_fim

        resposta = self.client.post(
            reverse("reativar_licenca", args=[licenca.id])
        )

        licenca.refresh_from_db()
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(licenca.status, Licenca.Status.ATIVA)
        self.assertEqual(licenca.data_fim, vencimento_original)

    def test_reativar_licenca_bloqueada(self):
        licenca = self.criar_licenca(status=Licenca.Status.BLOQUEADA)

        self.client.post(reverse("reativar_licenca", args=[licenca.id]))

        licenca.refresh_from_db()
        self.assertEqual(licenca.status, Licenca.Status.ATIVA)

    def test_nao_reativar_licenca_ativa(self):
        licenca = self.criar_licenca()

        self.client.post(reverse("reativar_licenca", args=[licenca.id]))

        licenca.refresh_from_db()
        self.assertEqual(licenca.status, Licenca.Status.ATIVA)

    def test_requisicoes_get_nao_alteram_licenca(self):
        licenca = self.criar_licenca()

        self.client.get(reverse("suspender_licenca", args=[licenca.id]))
        self.client.get(reverse("reativar_licenca", args=[licenca.id]))
        self.client.get(reverse("renovar_licenca", args=[licenca.id]))

        licenca.refresh_from_db()
        self.assertEqual(licenca.status, Licenca.Status.ATIVA)
        self.assertEqual(licenca.data_fim, date(2026, 11, 1))
        self.assertFalse(
            HistoricoRenovacaoLicenca.objects.filter(licenca=licenca).exists()
        )
