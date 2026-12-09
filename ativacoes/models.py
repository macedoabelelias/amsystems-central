

import hashlib
import secrets
import uuid
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from licencas.models import Licenca
from django.core.exceptions import ValidationError





class Ativacao(models.Model):

    class Status(models.TextChoices):
        ATIVA = "ATIVA", "Ativa"
        DESATIVADA = "DESATIVADA", "Desativada"

    licenca = models.ForeignKey(
        Licenca,
        on_delete=models.PROTECT,
        related_name="ativacoes",
    )

    codigo_ativacao = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        blank=True,
    )

    installation_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    credencial_hash = models.CharField(
        max_length=64,
        blank=True,
        default="",
        editable=False,
    )

    nome_computador = models.CharField(max_length=150)

    sistema_operacional = models.CharField(
        max_length=100,
        blank=True,
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ATIVA,
    )

    data_ativacao = models.DateTimeField(auto_now_add=True)

    ultimo_contato = models.DateTimeField(
        blank=True,
        null=True,
    )

    data_desativacao = models.DateTimeField(
        blank=True,
        null=True,
    )

    observacoes = models.TextField(blank=True)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()

        if (
            self.status == self.Status.ATIVA
            and self.licenca_id
        ):
            quantidade_ativas = (
                Ativacao.objects.filter(
                    licenca_id=self.licenca_id,
                    status=self.Status.ATIVA,
                )
                .exclude(pk=self.pk)
                .count()
            )

            if quantidade_ativas >= self.licenca.limite_maquinas:
                raise ValidationError({
                    "status": (
                        "Esta licença já atingiu o limite "
                        "de máquinas autorizadas."
                    )
                })

    def save(self, *args, **kwargs):
        with transaction.atomic():
            self.full_clean()

            novo = self.pk is None

            super().save(*args, **kwargs)

            if novo and not self.codigo_ativacao:
                self.codigo_ativacao = f"ATV-{self.pk:06d}"

                super().save(
                    update_fields=["codigo_ativacao"]
                )

    def __str__(self):
        return f"{self.codigo_ativacao} - {self.nome_computador}"

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Ativação"
        verbose_name_plural = "Ativações"



class CodigoAtivacaoInicial(models.Model):
    licenca = models.ForeignKey(
        Licenca,
        on_delete=models.PROTECT,
        related_name="codigos_ativacao_inicial",
    )

    codigo_hash = models.CharField(
        max_length=64,
        unique=True,
        editable=False,
    )

    criado_em = models.DateTimeField(auto_now_add=True)
    expira_em = models.DateTimeField()
    utilizado_em = models.DateTimeField(null=True, blank=True)
    revogado_em = models.DateTimeField(null=True, blank=True)

    @staticmethod
    def calcular_hash(codigo):
        return hashlib.sha256(codigo.encode("utf-8")).hexdigest()

    def definir_codigo(self):
        """Gera um código inicial aleatório e guarda apenas seu hash."""
        codigo = secrets.token_urlsafe(32)
        self.codigo_hash = self.calcular_hash(codigo)
        return codigo

    def verificar_codigo(self, codigo):
        return secrets.compare_digest(
            self.codigo_hash,
            self.calcular_hash(codigo),
        )

    @property
    def esta_disponivel(self):
        agora = timezone.now()
        return (
            self.utilizado_em is None
            and self.revogado_em is None
            and self.expira_em > agora
        )

    def __str__(self):
        return f"Código inicial — {self.licenca.codigo}"

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Código inicial de ativação"
        verbose_name_plural = "Códigos iniciais de ativação"
        permissions = [
            ("gerar_codigo_inicial", "Pode gerar códigos iniciais"),
            ("revogar_codigo_inicial", "Pode revogar códigos iniciais"),
        ]
