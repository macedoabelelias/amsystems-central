from django.db import transaction
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.contrib.admin.models import LogEntry
from django.contrib.sessions.models import Session

from clientes.models import Cliente
from planos.models import Plano
from contratos.models import Contrato
from licencas.models import Licenca, HistoricoRenovacaoLicenca
from ativacoes.models import Ativacao, CodigoAtivacaoInicial
from financeiro.models import ContaReceber, Recebimento

esperados = {
    Cliente: 1,
    Plano: 4,
    Contrato: 1,
    Licenca: 1,
    HistoricoRenovacaoLicenca: 1,
    Ativacao: 1,
    CodigoAtivacaoInicial: 3,
    ContaReceber: 1,
    Recebimento: 1,
}

preservar = {
    "usuarios": get_user_model().objects.count(),
    "grupos": Group.objects.count(),
    "permissoes": Permission.objects.count(),
    "tipos_conteudo": ContentType.objects.count(),
}

ordem = [
    Recebimento,
    ContaReceber,
    Ativacao,
    CodigoAtivacaoInicial,
    HistoricoRenovacaoLicenca,
    Licenca,
    Contrato,
    Cliente,
    Plano,
]

print("\n=== CONFERENCIA PREVIA ===")

for modelo, esperado in esperados.items():
    atual = modelo.objects.count()
    print(f"{modelo._meta.label}: {atual}")
    if atual != esperado:
        raise RuntimeError("Quantidade inesperada. Operacao cancelada.")

with transaction.atomic():
    print("\n=== EXCLUSAO ===")

    for modelo in ordem:
        total, _ = modelo.objects.all().delete()
        print(f"{modelo._meta.label}: {total} removido(s)")

    print("Logs administrativos:", LogEntry.objects.all().delete()[0])
    print("Sessoes:", Session.objects.all().delete()[0])

    for modelo in esperados:
        if modelo.objects.exists():
            raise RuntimeError(f"Restaram registros: {modelo._meta.label}")

    atual = {
        "usuarios": get_user_model().objects.count(),
        "grupos": Group.objects.count(),
        "permissoes": Permission.objects.count(),
        "tipos_conteudo": ContentType.objects.count(),
    }

    if atual != preservar:
        raise RuntimeError("A estrutura de usuarios e permissoes foi alterada.")

print("\nLIMPEZA CONCLUIDA COM SUCESSO.")
