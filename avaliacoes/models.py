
from django.conf import settings
from django.db import models
from django.utils import timezone

from clientes.models import Cliente
from licencas.models import Licenca


class Avaliacao(models.Model):

    class Status(models.TextChoices):
        AGUARDANDO = "AGUARDANDO", "Aguardando ativação"
        EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
        ENCERRADA = "ENCERRADA", "Encerrada"
        CONVERTIDA = "CONVERTIDA", "Convertida em contratação"
        CANCELADA = "CANCELADA", "Cancelada"

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="avaliacoes",
    )

    licenca = models.OneToOneField(
        Licenca,
        on_delete=models.PROTECT,
        related_name="avaliacao",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AGUARDANDO,
    )

    data_emissao = models.DateTimeField(
        default=timezone.now,
    )

    primeira_ativacao = models.DateTimeField(
        blank=True,
        null=True,
    )

    data_expiracao = models.DateTimeField(
        blank=True,
        null=True,
    )

    computador_autorizado = models.CharField(
        max_length=150,
        blank=True,
    )

    installation_id = models.UUIDField(
        blank=True,
        null=True,
        unique=True,
    )

    alerta_7_dias_enviado = models.BooleanField(default=False)

    alerta_3_dias_enviado = models.BooleanField(default=False)

    data_encerramento = models.DateTimeField(
        blank=True,
        null=True,
    )

    desinstalacao_confirmada = models.BooleanField(default=False)

    data_confirmacao_desinstalacao = models.DateTimeField(
        blank=True,
        null=True,
    )

    observacoes = models.TextField(blank=True)

    criado_em = models.DateTimeField(auto_now_add=True)

    atualizado_em = models.DateTimeField(auto_now=True)

    @property
    def dias_restantes(self):
        if not self.data_expiracao:
            return None

        agora = timezone.now()

        if agora >= self.data_expiracao:
            return 0

        diferenca = self.data_expiracao - agora

        return diferenca.days + (1 if diferenca.seconds else 0)

    @property
    def esta_expirada(self):
        return (
            self.data_expiracao is not None
            and timezone.now() >= self.data_expiracao
        )

    def __str__(self):
        return (
            f"Avaliação #{self.pk} - "
            f"{self.cliente.nome_razao_social}"
        )

    class Meta:
        ordering = ["-data_emissao"]
        verbose_name = "Avaliação"
        verbose_name_plural = "Avaliações"


class HistoricoAvaliacao(models.Model):

    class Tipo(models.TextChoices):
        EMISSAO = "EMISSAO", "Emissão"
        ATIVACAO = "ATIVACAO", "Primeira ativação"
        ALERTA_7_DIAS = "ALERTA_7", "Alerta de 7 dias"
        ALERTA_3_DIAS = "ALERTA_3", "Alerta de 3 dias"
        EXPIRACAO = "EXPIRACAO", "Expiração"
        CANCELAMENTO = "CANCELAMENTO", "Cancelamento"
        CONVERSAO = "CONVERSAO", "Conversão em contratação"
        DESINSTALACAO = "DESINSTALACAO", "Desinstalação confirmada"

    avaliacao = models.ForeignKey(
        Avaliacao,
        on_delete=models.PROTECT,
        related_name="historico",
    )

    tipo = models.CharField(
        max_length=20,
        choices=Tipo.choices,
    )

    descricao = models.TextField(blank=True)

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="historico_avaliacoes",
    )

    registrado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-registrado_em"]
        verbose_name = "Histórico de avaliação"
        verbose_name_plural = "Históricos de avaliações"

    def __str__(self):
        return (
            f"{self.avaliacao} - "
            f"{self.get_tipo_display()}"
        )
