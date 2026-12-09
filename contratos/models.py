from django.db import models

from clientes.models import Cliente
from planos.models import Plano


class Contrato(models.Model):

    class TipoCobranca(models.TextChoices):
        MENSAL = "MENSAL", "Mensal"
        ANUAL = "ANUAL", "Anual"

    class Status(models.TextChoices):
        RASCUNHO = "RASCUNHO", "Rascunho"
        AGUARDANDO_ASSINATURA = (
            "AGUARDANDO_ASSINATURA",
            "Aguardando assinatura"
        )
        ATIVO = "ATIVO", "Ativo"
        SUSPENSO = "SUSPENSO", "Suspenso"
        ENCERRADO = "ENCERRADO", "Encerrado"
        CANCELADO = "CANCELADO", "Cancelado"

    numero = models.CharField(
        max_length=30,
        unique=True
    )

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="contratos"
    )

    plano = models.ForeignKey(
        Plano,
        on_delete=models.PROTECT,
        related_name="contratos"
    )

    quantidade_maquinas = models.PositiveIntegerField(
        default=1,
        verbose_name="Quantidade de máquinas contratadas",
    )

    tipo_cobranca = models.CharField(
        max_length=10,
        choices=TipoCobranca.choices
    )

    valor_implantacao = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )


    valor_implantacao_base = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Valor da Implantação Básica",
    )

    contratar_criacao_logotipo = models.BooleanField(
        default=False,
        verbose_name="Contratação de Criação de Logotipo",
    )

    valor_criacao_logotipo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Valor da Criação de Logotipo",
    )

    contratar_imagem_login = models.BooleanField(
        default=False,
        verbose_name="Contratação de Imagem Personalizada para Login",
    )

    valor_imagem_login = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Valor da Imagem Personalizada para Login",
    )


    valor_recorrente = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    data_inicio = models.DateField()

    data_fim = models.DateField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=25,
        choices=Status.choices,
        default=Status.RASCUNHO
    )

    data_assinatura = models.DateField(
        blank=True,
        null=True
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

    def __str__(self):
        return f"{self.numero} - {self.cliente.nome_razao_social}"

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Contrato"
        verbose_name_plural = "Contratos"