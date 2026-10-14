
from django.core.management.base import BaseCommand, CommandError

from financeiro.servicos import (
    gerar_proximas_cobrancas_recorrentes,
    simular_proximas_cobrancas_recorrentes,
)


class Command(BaseCommand):
    help = "Gera ou simula cobranças recorrentes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Simula as cobranças sem gravar registros.",
        )

    def handle(self, *args, **options):
        try:
            if options["dry_run"]:
                cobrancas = simular_proximas_cobrancas_recorrentes()
                simulacao = True
            else:
                cobrancas = gerar_proximas_cobrancas_recorrentes()
                simulacao = False

        except Exception as erro:
            raise CommandError(
                f"Falha ao processar cobranças recorrentes: {erro}"
            ) from erro

        quantidade = len(cobrancas)

        if simulacao:
            self.stdout.write(
                self.style.WARNING(
                    "MODO DE SIMULAÇÃO: nenhuma cobrança foi gravada."
                )
            )

        if quantidade == 0:
            self.stdout.write(
                self.style.SUCCESS(
                    "Nenhuma nova cobrança recorrente prevista."
                )
            )
            return

        acao = "prevista(s)" if simulacao else "gerada(s)"

        self.stdout.write(
            self.style.SUCCESS(
                f"{quantidade} cobrança(s) recorrente(s) {acao}."
            )
        )

        for cobranca in cobrancas:
            if simulacao:
                contrato = cobranca["contrato"]
                cliente = cobranca["cliente"]
                valor = cobranca["valor_original"]
                inicio = cobranca["competencia_inicio"]
                fim = cobranca["competencia_fim"]
            else:
                contrato = cobranca.contrato
                cliente = cobranca.cliente
                valor = cobranca.valor_original
                inicio = cobranca.competencia_inicio
                fim = cobranca.competencia_fim

            self.stdout.write(
                f"- Contrato: {contrato.numero} | "
                f"Cliente: {cliente} | "
                f"Valor: R$ {valor:.2f} | "
                f"Competência: {inicio} a {fim}"
            )
