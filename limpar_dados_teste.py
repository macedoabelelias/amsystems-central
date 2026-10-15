from django.db import transaction
from clientes.models import Cliente
from planos.models import Plano
from contratos.models import Contrato
from licencas.models import Licenca, HistoricoRenovacaoLicenca
from ativacoes.models import Ativacao
from financeiro.models import ContaReceber, Recebimento

esperados = {
    Cliente: 3,
    Plano: 3,
    Contrato: 2,
    Licenca: 3,
    HistoricoRenovacaoLicenca: 2,
    Ativacao: 4,
    ContaReceber: 0,
    Recebimento: 0,
}

print("\n=== CONFERENCIA PREVIA ===")
for modelo, esperado in esperados.items():
    atual = modelo.objects.count()
    print(f"{modelo._meta.label}: {atual} (esperado: {esperado})")
    if atual != esperado:
        raise RuntimeError(
            f"Operacao cancelada: quantidade inesperada em "
            f"{modelo._meta.label}. Nenhum registro foi excluido."
        )

ordem = [
    Recebimento,
    ContaReceber,
    Ativacao,
    HistoricoRenovacaoLicenca,
    Licenca,
    Contrato,
    Cliente,
    Plano,
]

with transaction.atomic():
    print("\n=== EXCLUSAO DOS DADOS DE TESTE ===")
    for modelo in ordem:
        total, detalhes = modelo.objects.all().delete()
        print(f"{modelo._meta.label}: {total} registro(s) removido(s)")

    restantes = {
        modelo._meta.label: modelo.objects.count()
        for modelo in esperados
    }
    if any(restantes.values()):
        raise RuntimeError(
            f"Ainda existem registros. Operacao revertida: {restantes}"
        )

print("\nLIMPEZA CONCLUIDA COM SUCESSO.")
print("Usuarios e permissoes nao foram selecionados para exclusao.")
