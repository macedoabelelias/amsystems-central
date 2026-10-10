
from django.db import models
from django.db.models import Q

from clientes.models import Cliente
from contratos.models import Contrato
from licencas.models import Licenca


class ContaReceber(models.Model):

    class Tipo(models.TextChoices):
        IMPLANTACAO = "IMPLANTACAO", "Implantação"
        RECORRENTE = "RECORRENTE", "Recorrente"
        AVULSA = "AVULSA", "Avulsa"

    class Status(models.TextChoices):
        PENDENTE = "PENDENTE", "Pendente"
        PARCIAL = "PARCIAL", "Pagamento parcial"
        PAGO = "PAGO", "Pago"
        CANCELADO = "CANCELADO", "Cancelado"

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="contas_receber"
    )

    contrato = models.ForeignKey(
        Contrato,
        on_delete=models.PROTECT,
        related_name="contas_receber",
        blank=True,
        null=True
    )

    licenca = models.ForeignKey(
        Licenca,
        on_delete=models.PROTECT,
        related_name="contas_receber",
        blank=True,
        null=True
    )

    tipo = models.CharField(
        max_length=15,
        choices=Tipo.choices
    )

    descricao = models.CharField(
        max_length=200
    )

    referencia = models.CharField(
        max_length=30,
        blank=True
    )

    competencia_inicio = models.DateField(
        blank=True,
        null=True
    )

    competencia_fim = models.DateField(
        blank=True,
        null=True
    )

    data_emissao = models.DateField()

    data_vencimento = models.DateField()

    valor_original = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PENDENTE
    )

    observacoes = models.TextField(
        blank=True
    )

    criado_em = models.DateTimeField(
        auto_now_add=True
    )

    atualizado_em = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["data_vencimento", "id"]
        verbose_name = "Conta a receber"
        verbose_name_plural = "Contas a receber"
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "contrato",
                    "tipo",
                    "competencia_inicio",
                ],
                condition=Q(
                    tipo="RECORRENTE",
                    contrato__isnull=False,
                    competencia_inicio__isnull=False,
                ),
                name="uniq_conta_recorrente_contrato_inicio",
            ),
        ]

    def __str__(self):
        return f"{self.descricao} - R$ {self.valor_original}"


class Recebimento(models.Model):

    class FormaPagamento(models.TextChoices):
        PIX = "PIX", "PIX"
        DINHEIRO = "DINHEIRO", "Dinheiro"
        TRANSFERENCIA = "TRANSFERENCIA", "Transferência"
        CARTAO_CREDITO = "CARTAO_CREDITO", "Cartão de crédito"
        CARTAO_DEBITO = "CARTAO_DEBITO", "Cartão de débito"
        BOLETO = "BOLETO", "Boleto"
        OUTRO = "OUTRO", "Outro"

    conta_receber = models.ForeignKey(
        ContaReceber,
        on_delete=models.PROTECT,
        related_name="recebimentos"
    )

    data_recebimento = models.DateField()

    valor = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    forma_pagamento = models.CharField(
        max_length=20,
        choices=FormaPagamento.choices
    )

    identificacao = models.CharField(
        max_length=100,
        blank=True
    )

    observacoes = models.TextField(
        blank=True
    )

    criado_em = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-data_recebimento", "-id"]
        verbose_name = "Recebimento"
        verbose_name_plural = "Recebimentos"

    def __str__(self):
        return (
            f"Recebimento da conta {self.conta_receber_id} "
            f"- R$ {self.valor}"
        )
