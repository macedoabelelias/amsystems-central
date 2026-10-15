
from django.core.management.base import BaseCommand, CommandError

from backups.services.backup_service import executar_backup


class Command(BaseCommand):
    help = "Executa o backup da Central de Licença."

    def add_arguments(self, parser):
        parser.add_argument(
            "--tipo",
            choices=("manual", "automatico"),
            default="automatico",
            help="Tipo de backup: manual ou automatico.",
        )

    def handle(self, *args, **options):
        tipo = options["tipo"]

        self.stdout.write(
            f"Iniciando backup {tipo}..."
        )

        try:
            resultado = executar_backup(tipo=tipo)
        except Exception as erro:
            raise CommandError(
                f"O backup falhou: {erro}"
            ) from erro

        self.stdout.write(
            self.style.SUCCESS(
                "Backup concluído com sucesso."
            )
        )

        self.stdout.write(
            f"Destino: {resultado['destino']}"
        )

        for arquivo in resultado["arquivos"]:
            self.stdout.write(
                f"- {arquivo['nome']} "
                f"({arquivo['tamanho_bytes']} bytes)"
            )

