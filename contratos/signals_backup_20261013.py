from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Contrato
from licencas.models import Licenca


@receiver(post_save, sender=Contrato)
def criar_licenca_comercial_ao_ativar(sender, instance, **kwargs):

    if instance.status != Contrato.Status.ATIVO:
        return

    # Não cria uma segunda licença comercial para o mesmo contrato.
    if Licenca.objects.filter(
        contrato=instance,
        tipo=Licenca.Tipo.COMERCIAL,
    ).exists():
        return

    periodicidade = (
        Licenca.Periodicidade.MENSAL
        if instance.tipo_cobranca == Contrato.TipoCobranca.MENSAL
        else Licenca.Periodicidade.ANUAL
    )

    Licenca.objects.create(
        cliente=instance.cliente,
        plano=instance.plano,
        contrato=instance,
        tipo=Licenca.Tipo.COMERCIAL,
        status=Licenca.Status.ATIVA,
        periodicidade=periodicidade,
        limite_maquinas=instance.plano.maximo_maquinas,
        data_inicio=instance.data_inicio,
        data_fim=instance.data_fim,
    )