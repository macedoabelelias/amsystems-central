from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from avaliacoes.models import Avaliacao, HistoricoAvaliacao


class Command(BaseCommand):
    help = "Processa prazos, alertas e encerramentos das avaliacoes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Simula o processamento sem gravar alteracoes ou enviar e-mails.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        agora = timezone.now()

        if dry_run:
            self.stdout.write(
                self.style.WARNING("Modo de simulacao: nenhuma alteracao sera gravada.")
            )

        self.stdout.write("Iniciando processamento das avaliacoes...")

        encerradas = 0
        alertas_7 = 0
        alertas_3 = 0
        erros = 0

        avaliacoes = Avaliacao.objects.filter(
            status__in=[
                Avaliacao.Status.AGUARDANDO,
                Avaliacao.Status.EM_ANDAMENTO,
            ]
        ).select_related("cliente", "licenca")

        for item in avaliacoes:
            try:
                with transaction.atomic():
                    avaliacao = (
                        Avaliacao.objects
                        .select_for_update()
                        .select_related("cliente", "licenca")
                        .get(pk=item.pk)
                    )

                    if avaliacao.status not in (
                        Avaliacao.Status.AGUARDANDO,
                        Avaliacao.Status.EM_ANDAMENTO,
                    ):
                        continue

                    agora = timezone.now()

                    # 1. Avaliacao emitida e nao ativada em ate 7 dias.
                    if (
                        avaliacao.status == Avaliacao.Status.AGUARDANDO
                        and avaliacao.primeira_ativacao is None
                        and avaliacao.data_emissao <= agora - timedelta(days=7)
                    ):
                        self.stdout.write(
                            f"Avaliacao #{avaliacao.pk}: expiracao por falta de ativacao."
                        )

                        if not dry_run:
                            avaliacao.status = Avaliacao.Status.ENCERRADA
                            avaliacao.data_encerramento = agora
                            avaliacao.save(
                                update_fields=[
                                    "status",
                                    "data_encerramento",
                                    "atualizado_em",
                                ]
                            )

                            HistoricoAvaliacao.objects.create(
                                avaliacao=avaliacao,
                                tipo=HistoricoAvaliacao.Tipo.EXPIRACAO,
                                descricao=(
                                    "Avaliacao encerrada automaticamente por falta "
                                    "de ativacao dentro do prazo de 7 dias."
                                ),
                            )

                        encerradas += 1
                        continue

                    # Avaliacoes aguardando ativacao nao recebem alertas.
                    if avaliacao.status != Avaliacao.Status.EM_ANDAMENTO:
                        continue

                    # 2. Encerramento de avaliacao cujo prazo terminou.
                    if avaliacao.esta_expirada:
                        self.stdout.write(
                            f"Avaliacao #{avaliacao.pk}: prazo de 30 dias encerrado."
                        )

                        if not dry_run:
                            avaliacao.status = Avaliacao.Status.ENCERRADA
                            avaliacao.data_encerramento = agora
                            avaliacao.save(
                                update_fields=[
                                    "status",
                                    "data_encerramento",
                                    "atualizado_em",
                                ]
                            )

                            HistoricoAvaliacao.objects.create(
                                avaliacao=avaliacao,
                                tipo=HistoricoAvaliacao.Tipo.EXPIRACAO,
                                descricao=(
                                    "Avaliacao encerrada automaticamente pelo "
                                    "vencimento do prazo de 30 dias."
                                ),
                            )

                        encerradas += 1
                        continue

                    dias = avaliacao.dias_restantes

                    # 3. Alerta de 7 dias.
                    if 4 <= dias <= 7 and not avaliacao.alerta_7_dias_enviado:
                        self.stdout.write(
                            f"Avaliacao #{avaliacao.pk}: alerta de 7 dias."
                        )

                        if not dry_run:
                            enviado = send_mail(
                                subject="AM Systems - Avaliacao: 7 dias restantes",
                                message=(
                                    f"Ola, {avaliacao.cliente.nome_razao_social}.\n\n"
                                    "Sua avaliacao do AM Systems esta em andamento "
                                    f"e restam aproximadamente {dias} dias.\n\n"
                                    "Entre em contato com nossa equipe para conhecer "
                                    "as opcoes de contratacao.\n\n"
                                    "AM Systems"
                                ),
                                from_email=None,
                                recipient_list=[avaliacao.cliente.email],
                                fail_silently=False,
                            )

                            if enviado:
                                avaliacao.alerta_7_dias_enviado = True
                                avaliacao.save(
                                    update_fields=[
                                        "alerta_7_dias_enviado",
                                        "atualizado_em",
                                    ]
                                )

                                HistoricoAvaliacao.objects.create(
                                    avaliacao=avaliacao,
                                    tipo=HistoricoAvaliacao.Tipo.ALERTA_7_DIAS,
                                    descricao="Alerta de 7 dias enviado ao cliente.",
                                )
                                alertas_7 += 1

                    # 4. Alerta de 3 dias.
                    if dias <= 3 and not avaliacao.alerta_3_dias_enviado:
                        self.stdout.write(
                            f"Avaliacao #{avaliacao.pk}: alerta de 3 dias."
                        )

                        if not dry_run:
                            enviado = send_mail(
                                subject="AM Systems - Avaliacao: 3 dias restantes",
                                message=(
                                    f"Ola, {avaliacao.cliente.nome_razao_social}.\n\n"
                                    "Sua avaliacao do AM Systems esta chegando ao fim. "
                                    f"Restam aproximadamente {dias} dias.\n\n"
                                    "Entre em contato com nossa equipe para tratar "
                                    "da continuidade do sistema.\n\n"
                                    "AM Systems"
                                ),
                                from_email=None,
                                recipient_list=[avaliacao.cliente.email],
                                fail_silently=False,
                            )

                            if enviado:
                                avaliacao.alerta_3_dias_enviado = True
                                avaliacao.save(
                                    update_fields=[
                                        "alerta_3_dias_enviado",
                                        "atualizado_em",
                                    ]
                                )

                                HistoricoAvaliacao.objects.create(
                                    avaliacao=avaliacao,
                                    tipo=HistoricoAvaliacao.Tipo.ALERTA_3_DIAS,
                                    descricao="Alerta de 3 dias enviado ao cliente.",
                                )
                                alertas_3 += 1

            except Exception as erro:
                erros += 1
                self.stderr.write(
                    self.style.ERROR(
                        f"Erro ao processar avaliacao #{item.pk}: {erro}"
                    )
                )

        self.stdout.write("")
        self.stdout.write("Resumo do processamento:")
        self.stdout.write(f"- Avaliacoes encerradas: {encerradas}")
        self.stdout.write(f"- Alertas de 7 dias: {alertas_7}")
        self.stdout.write(f"- Alertas de 3 dias: {alertas_3}")
        self.stdout.write(f"- Erros: {erros}")

        if erros:
            raise CommandError(
                "O processamento terminou com erros. Consulte as mensagens acima."
            )

        self.stdout.write(
            self.style.SUCCESS("Processamento concluido.")
        )
