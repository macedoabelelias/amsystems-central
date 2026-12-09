
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import Contrato
from licencas.models import Licenca
from financeiro.servicos import gerar_cobranca_recorrente_inicial


@receiver(post_save, sender=Contrato)
def sincronizar_licenca_comercial(sender, instance, **kwargs):
    """
    Mantém uma única licença comercial por contrato,
    sincronizando dados, quantidade de máquinas e status.
    """

    if "TESTE" in (instance.numero or "").strip().upper():
        return

    with transaction.atomic():

        licenca = Licenca.objects.filter(
            contrato=instance,
            tipo=Licenca.Tipo.COMERCIAL,
        ).first()

        hoje = timezone.localdate()

        # Define o status correspondente da licença.
        if instance.status == Contrato.Status.ATIVO:

            if instance.data_fim and instance.data_fim < hoje:
                status_licenca = Licenca.Status.EXPIRADA
            else:
                status_licenca = Licenca.Status.ATIVA

        elif instance.status == Contrato.Status.SUSPENSO:
            status_licenca = Licenca.Status.SUSPENSA

        elif instance.status in [
            Contrato.Status.ENCERRADO,
            Contrato.Status.CANCELADO,
        ]:
            status_licenca = Licenca.Status.CANCELADA

        else:
            return

        # Não cria licença para contratos suspensos,
        # encerrados ou cancelados que ainda não possuam licença.
        if licenca is None:

            if status_licenca != Licenca.Status.ATIVA:
                return

            licenca = Licenca(
                contrato=instance,
                tipo=Licenca.Tipo.COMERCIAL,
            )

        # Conta as máquinas atualmente ativas.
        quantidade_ativas = licenca.ativacoes.filter(
            status="ATIVA"
        ).count()

        # Atualiza os dados contratuais.
        licenca.cliente = instance.cliente
        licenca.plano = instance.plano
        licenca.status = status_licenca

        licenca.periodicidade = (
            Licenca.Periodicidade.MENSAL
            if instance.tipo_cobranca == Contrato.TipoCobranca.MENSAL
            else Licenca.Periodicidade.ANUAL
        )

        # Nunca reduz o limite abaixo das máquinas em uso.
        if instance.quantidade_maquinas >= quantidade_ativas:
            licenca.limite_maquinas = instance.quantidade_maquinas

        licenca.data_inicio = instance.data_inicio
        licenca.data_fim = instance.data_fim

        licenca.save()

        # Gera a cobrança inicial somente para contrato ativo
        # e licença dentro da vigência.
        if (
            instance.status == Contrato.Status.ATIVO
            and licenca.status == Licenca.Status.ATIVA
        ):
            gerar_cobranca_recorrente_inicial(instance)
