
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Contrato
from licencas.models import Licenca
from financeiro.servicos import gerar_cobranca_recorrente_inicial


@receiver(post_save, sender=Contrato)
def criar_licenca_comercial_ao_ativar(sender, instance, **kwargs):
    """
    Cria a licença comercial e a primeira cobrança recorrente
    quando o contrato estiver ativo.
    """

    if instance.status != Contrato.Status.ATIVO:
        return
    if "TESTE" in (instance.numero or "").strip().upper():
        return

    with transaction.atomic():
        # Evita criar uma segunda licença comercial para o contrato.
        Licenca.objects.get_or_create(
            contrato=instance,
            tipo=Licenca.Tipo.COMERCIAL,
            defaults={
                "cliente": instance.cliente,
                "plano": instance.plano,
                "status": Licenca.Status.ATIVA,
                "periodicidade": (
                    Licenca.Periodicidade.MENSAL
                    if instance.tipo_cobranca == Contrato.TipoCobranca.MENSAL
                    else Licenca.Periodicidade.ANUAL
                ),
                "limite_maquinas": instance.plano.maximo_maquinas,
                "data_inicio": instance.data_inicio,
                "data_fim": instance.data_fim,
            },
        )

        # Cria a primeira cobrança sem duplicar a competência.
        gerar_cobranca_recorrente_inicial(instance)
