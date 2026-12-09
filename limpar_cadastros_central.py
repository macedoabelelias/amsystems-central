
from django.apps import apps
from django.db import transaction
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission

# Modelos que serão zerados, na ordem de dependência.
ORDEM = [
    ("financeiro", "Recebimento"),
    ("financeiro", "ContaReceber"),
    ("ativacoes", "Ativacao"),
    ("ativacoes", "CodigoAtivacaoInicial"),
    ("licencas", "HistoricoRenovacaoLicenca"),
    ("avaliacoes", "HistoricoAvaliacao"),
    ("implantacoes", "ArquivoImplantacao"),
    ("implantacoes", "Reinstalacao"),
    ("implantacoes", "ContatoImplantacao"),
    ("implantacoes", "HistoricoImplantacao"),
    ("implantacoes", "HistoricoAcessoImplantacao"),
    ("implantacoes", "AcessoImplantacao"),
    ("implantacoes", "Implantacao"),
    ("avaliacoes", "Avaliacao"),
    ("licencas", "Licenca"),
    ("contratos", "Contrato"),
    ("clientes", "Cliente"),
]

def executar():
    modelos = [apps.get_model(a, m) for a, m in ORDEM]

    Plano = apps.get_model("planos", "Plano")
    User = get_user_model()

    # Registrar o que obrigatoriamente deve permanecer.
    planos = set(Plano.objects.values_list("pk", flat=True))
    usuarios = set(User.objects.values_list("pk", flat=True))
    grupos = set(Group.objects.values_list("pk", flat=True))
    permissoes = set(Permission.objects.values_list("pk", flat=True))

    print("\n=== LIMPEZA DA CENTRAL ===")
    print("Planos preservados:", len(planos))
    print("Usuarios preservados:", len(usuarios))

    with transaction.atomic():
        for modelo in modelos:
            total = modelo.objects.count()
            modelo.objects.all().delete()
            print(f"{modelo._meta.label}: {total} registro(s) excluido(s)")

        # Conferências obrigatórias.
        for modelo in modelos:
            if modelo.objects.exists():
                raise RuntimeError(
                    f"Restaram registros em {modelo._meta.label}"
                )

        assert set(Plano.objects.values_list("pk", flat=True)) == planos
        assert set(User.objects.values_list("pk", flat=True)) == usuarios
        assert set(Group.objects.values_list("pk", flat=True)) == grupos
        assert set(Permission.objects.values_list("pk", flat=True)) == permissoes

    print("\nLIMPEZA CONCLUIDA COM SUCESSO.")
    print("Planos preservados:", Plano.objects.count())
    print("Usuarios preservados:", User.objects.count())

executar()
