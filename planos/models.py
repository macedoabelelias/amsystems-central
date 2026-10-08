from django.db import models


class Plano(models.Model):

    class TipoCobranca(models.TextChoices):
        MENSAL = "MENSAL", "Mensal"
        ANUAL = "ANUAL", "Anual"
        AMBOS = "AMBOS", "Mensal e Anual"

    codigo = models.CharField(
        max_length=30,
        unique=True
    )

    nome = models.CharField(
        max_length=100
    )

    descricao = models.TextField(
        blank=True
    )

    tipo_cobranca = models.CharField(
        max_length=10,
        choices=TipoCobranca.choices,
        default=TipoCobranca.AMBOS
    )

    valor_mensal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    valor_anual = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    maximo_maquinas = models.PositiveIntegerField(
        default=1
    )

    permite_teste = models.BooleanField(
        default=True
    )

    dias_teste = models.PositiveIntegerField(
        default=30
    )

    ativo = models.BooleanField(
        default=True
    )

    criado_em = models.DateTimeField(
        auto_now_add=True
    )

    atualizado_em = models.DateTimeField(
        auto_now=True
    )

    valor_implantacao = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    def __str__(self):
        return f"{self.codigo} - {self.nome}"

    class Meta:
        ordering = ["nome"]
        verbose_name = "Plano"
        verbose_name_plural = "Planos"