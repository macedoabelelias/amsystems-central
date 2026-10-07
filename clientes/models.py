from django.db import models


class Cliente(models.Model):

    class TipoPessoa(models.TextChoices):
        FISICA = "PF", "Pessoa Física"
        JURIDICA = "PJ", "Pessoa Jurídica"

    codigo_cliente = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        blank=True
    )

    tipo_pessoa = models.CharField(
        max_length=2,
        choices=TipoPessoa.choices,
        default=TipoPessoa.JURIDICA
    )

    cpf_cnpj = models.CharField(
        max_length=18,
        unique=True
    )

    nome_razao_social = models.CharField(
        max_length=200
    )

    nome_fantasia = models.CharField(
        max_length=200,
        blank=True
    )

    responsavel = models.CharField(
        max_length=150,
        blank=True
    )

    email = models.EmailField(
        max_length=254
    )

    telefone = models.CharField(
        max_length=20,
        blank=True
    )

    celular = models.CharField(
        max_length=20,
        blank=True
    )

    cep = models.CharField(
        max_length=9,
        blank=True
    )

    logradouro = models.CharField(
        max_length=200,
        blank=True
    )

    numero = models.CharField(
        max_length=20,
        blank=True
    )

    complemento = models.CharField(
        max_length=100,
        blank=True
    )

    bairro = models.CharField(
        max_length=100,
        blank=True
    )

    cidade = models.CharField(
        max_length=100,
        blank=True
    )

    estado = models.CharField(
        max_length=2,
        blank=True
    )

    observacoes = models.TextField(
        blank=True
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

    def save(self, *args, **kwargs):

        novo = self.pk is None

        super().save(*args, **kwargs)

        if novo and not self.codigo_cliente:
            self.codigo_cliente = f"CLI-{self.pk:06d}"
            super().save(update_fields=["codigo_cliente"])


    def __str__(self):
        return f"{self.codigo_cliente} - {self.nome_razao_social}"

    class Meta:
        ordering = ["nome_razao_social"]
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"