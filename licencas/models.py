
from django.conf import settings
from django.db import models

from clientes.models import Cliente
from planos.models import Plano
from contratos.models import Contrato


class Licenca(models.Model):

    class Tipo(models.TextChoices):
        TESTE = "TESTE", "Teste"
        COMERCIAL = "COMERCIAL", "Comercial"

    class Status(models.TextChoices):
        EM_TESTE = "EM_TESTE", "Em teste"
        ATIVA = "ATIVA", "Ativa"
        SUSPENSA = "SUSPENSA", "Suspensa"
        EXPIRADA = "EXPIRADA", "Expirada"
        CANCELADA = "CANCELADA", "Cancelada"
        BLOQUEADA = "BLOQUEADA", "Bloqueada"

    class Periodicidade(models.TextChoices):
        MENSAL = "MENSAL", "Mensal"
        ANUAL = "ANUAL", "Anual"

    codigo = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        blank=True
    )

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="licencas"
    )

    plano = models.ForeignKey(
        Plano,
        on_delete=models.PROTECT,
        related_name="licencas"
    )

    contrato = models.ForeignKey(
        Contrato,
        on_delete=models.PROTECT,
        related_name="licencas",
        blank=True,
        null=True
    )

    tipo = models.CharField(
        max_length=10,
        choices=Tipo.choices
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices
    )

    periodicidade = models.CharField(
        max_length=10,
        choices=Periodicidade.choices,
        blank=True
    )

    limite_maquinas = models.PositiveIntegerField(
        default=1
    )

    data_inicio = models.DateField()

    data_fim = models.DateField(
        blank=True,
        null=True
    )

    observacoes = models.TextField(
        blank=True
    )

    # Controle administrativo de arquivamento
    arquivada = models.BooleanField(
        default=False,
        verbose_name="Arquivada"
    )

    arquivada_em = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Arquivada em"
    )

    arquivada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="licencas_arquivadas",
        verbose_name="Arquivada por"
    )

    criado_em = models.DateTimeField(
        auto_now_add=True
    )

    atualizado_em = models.DateTimeField(
        auto_now=True
    )

    def save(self, *args, **kwargs):

        novo = self.pk is None

        super().save(*args, **kwargs)

        if novo and not self.codigo:
            self.codigo = f"LIC-{self.pk:06d}"
            super().save(
                update_fields=["codigo"]
            )

    def __str__(self):
        return f"{self.codigo} - {self.cliente.nome_razao_social}"

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Licença"
        verbose_name_plural = "Licenças"
        permissions = [
            ("renovar_licenca", "Pode renovar licenças"),
            ("suspender_licenca", "Pode suspender licenças"),
            ("reativar_licenca", "Pode reativar licenças"),
        ]


class HistoricoRenovacaoLicenca(models.Model):

    licenca = models.ForeignKey(
        Licenca,
        on_delete=models.PROTECT,
        related_name="historico_renovacoes"
    )

    vencimento_anterior = models.DateField(
        blank=True,
        null=True
    )

    vencimento_novo = models.DateField()

    realizado_em = models.DateTimeField(
        auto_now_add=True
    )

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="renovacoes_licencas"
    )

    observacoes = models.TextField(
        blank=True
    )

    class Meta:
        ordering = ["-realizado_em"]
        verbose_name = "Histórico de renovação"
        verbose_name_plural = "Históricos de renovações"

    def __str__(self):
        return (
            f"{self.licenca.codigo} - "
            f"Renovação em {self.realizado_em:%d/%m/%Y}"
        )
