import uuid

from django.core.exceptions import ValidationError
from django.db import models

from licencas.models import Licenca


class Ativacao(models.Model):

    class Status(models.TextChoices):
        ATIVA = "ATIVA", "Ativa"
        DESATIVADA = "DESATIVADA", "Desativada"

    licenca = models.ForeignKey(
        Licenca,
        on_delete=models.PROTECT,
        related_name="ativacoes"
    )

    codigo_ativacao = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        blank=True
    )

    installation_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    nome_computador = models.CharField(
        max_length=150
    )

    sistema_operacional = models.CharField(
        max_length=100,
        blank=True
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ATIVA
    )

    data_ativacao = models.DateTimeField(
        auto_now_add=True
    )

    ultimo_contato = models.DateTimeField(
        blank=True,
        null=True
    )

    data_desativacao = models.DateTimeField(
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

    def clean(self):

        if self.status == self.Status.ATIVA and self.licenca_id:

            quantidade_ativas = (
                Ativacao.objects
                .filter(
                    licenca_id=self.licenca_id,
                    status=self.Status.ATIVA
                )
                .exclude(pk=self.pk)
                .count()
            )

            if quantidade_ativas >= self.licenca.limite_maquinas:
                raise ValidationError(
                    {
                        "status": (
                            "Esta licença já atingiu o limite "
                            "de máquinas autorizadas."
                        )
                    }
                )

    def save(self, *args, **kwargs):

        novo = self.pk is None

        super().save(*args, **kwargs)

        if novo and not self.codigo_ativacao:
            self.codigo_ativacao = f"ATV-{self.pk:06d}"
            super().save(
                update_fields=["codigo_ativacao"]
            )

    def __str__(self):
        return (
            f"{self.codigo_ativacao} - "
            f"{self.nome_computador}"
        )

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Ativação"
        verbose_name_plural = "Ativações"