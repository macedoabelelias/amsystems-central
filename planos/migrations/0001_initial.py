from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Plano",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "codigo",
                    models.CharField(
                        max_length=30,
                        unique=True,
                    ),
                ),
                (
                    "nome",
                    models.CharField(
                        max_length=100,
                    ),
                ),
                (
                    "descricao",
                    models.TextField(
                        blank=True,
                    ),
                ),
                (
                    "tipo_cobranca",
                    models.CharField(
                        choices=[
                            ("MENSAL", "Mensal"),
                            ("ANUAL", "Anual"),
                            ("AMBOS", "Mensal e Anual"),
                        ],
                        default="AMBOS",
                        max_length=10,
                    ),
                ),
                (
                    "valor_mensal",
                    models.DecimalField(
                        decimal_places=2,
                        default=0,
                        max_digits=10,
                    ),
                ),
                (
                    "valor_anual",
                    models.DecimalField(
                        decimal_places=2,
                        default=0,
                        max_digits=10,
                    ),
                ),
                (
                    "maximo_maquinas",
                    models.PositiveIntegerField(
                        default=1,
                    ),
                ),
                (
                    "permite_teste",
                    models.BooleanField(
                        default=True,
                    ),
                ),
                (
                    "dias_teste",
                    models.PositiveIntegerField(
                        default=30,
                    ),
                ),
                (
                    "ativo",
                    models.BooleanField(
                        default=True,
                    ),
                ),
                (
                    "criado_em",
                    models.DateTimeField(
                        auto_now_add=True,
                    ),
                ),
                (
                    "atualizado_em",
                    models.DateTimeField(
                        auto_now=True,
                    ),
                ),
            ],
            options={
                "verbose_name": "Plano",
                "verbose_name_plural": "Planos",
                "ordering": ["nome"],
            },
        ),
    ]