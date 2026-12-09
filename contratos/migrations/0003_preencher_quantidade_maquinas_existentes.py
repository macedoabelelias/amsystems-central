
from django.db import migrations


def preencher_quantidade_maquinas(apps, schema_editor):
    Contrato = apps.get_model("contratos", "Contrato")

    banco = schema_editor.connection.alias

    contratos = (
        Contrato.objects.using(banco)
        .select_related("plano")
        .iterator()
    )

    for contrato in contratos:
        contrato.quantidade_maquinas = contrato.plano.maximo_maquinas
        contrato.save(
            using=banco,
            update_fields=["quantidade_maquinas"],
        )


class Migration(migrations.Migration):

    dependencies = [
        ("contratos", "0002_contrato_quantidade_maquinas"),
    ]

    operations = [
        migrations.RunPython(
            preencher_quantidade_maquinas,
            migrations.RunPython.noop,
        ),
    ]

