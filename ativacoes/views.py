import hashlib
import logging
import secrets
import uuid

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from licencas.models import Licenca
from avaliacoes.models import Avaliacao, HistoricoAvaliacao

from .forms import AtivacaoForm
from .models import Ativacao, CodigoAtivacaoInicial
from django.core.exceptions import ValidationError

logger = logging.getLogger(__name__)


@login_required
def listar_ativacoes(request):
    busca = request.GET.get("busca", "").strip()
    status = request.GET.get("status", "").strip()

    ativacoes = Ativacao.objects.select_related(
        "licenca",
        "licenca__cliente",
        "licenca__plano",
    )

    if busca:
        ativacoes = ativacoes.filter(
            Q(codigo_ativacao__icontains=busca)
            | Q(nome_computador__icontains=busca)
            | Q(sistema_operacional__icontains=busca)
            | Q(installation_id__icontains=busca)
            | Q(licenca__codigo__icontains=busca)
            | Q(
                licenca__cliente__nome_razao_social__icontains=busca
            )
        )

    if status in dict(Ativacao.Status.choices):
        ativacoes = ativacoes.filter(status=status)

    contexto = {
        "ativacoes": ativacoes,
        "busca": busca,
        "status_selecionado": status,
        "total_ativacoes": Ativacao.objects.count(),
        "total_ativas": Ativacao.objects.filter(
            status=Ativacao.Status.ATIVA
        ).count(),
        "total_desativadas": Ativacao.objects.filter(
            status=Ativacao.Status.DESATIVADA
        ).count(),
    }

    return render(request, "ativacoes/ativacoes.html", contexto)


@login_required
def nova_ativacao(request):
    if request.method == "POST":
        form = AtivacaoForm(request.POST)

        if form.is_valid():
            ativacao = form.save()

            if ativacao.status == Ativacao.Status.DESATIVADA:
                ativacao.data_desativacao = timezone.now()
                ativacao.save(update_fields=["data_desativacao"])

            messages.success(
                request,
                f"Ativação {ativacao.codigo_ativacao} cadastrada com sucesso.",
            )
            return redirect("ativacoes")

    else:
        form = AtivacaoForm()

    return render(
        request,
        "ativacoes/ativacao_form.html",
        {
            "form": form,
            "titulo": "Nova Ativação",
            "subtitulo": "Cadastre uma nova instalação autorizada.",
            "acao": "Cadastrar ativação",
        },
    )

@login_required
def buscar_ativacoes_licenca(request):
    """
    Retorna os computadores já registrados para uma licença.
    Não cria nem modifica registros de ativação.
    """

    if request.method != "GET":
        return JsonResponse(
            {"erro": "Método não permitido."},
            status=405,
        )

    licenca_id = request.GET.get("licenca_id", "").strip()

    if not licenca_id.isdigit():
        return JsonResponse(
            {"erro": "Selecione uma licença válida."},
            status=400,
        )

    if not Licenca.objects.filter(pk=licenca_id).exists():
        return JsonResponse(
            {"erro": "Licença não encontrada."},
            status=404,
        )

    ativacoes = Ativacao.objects.filter(
        licenca_id=licenca_id
    ).order_by("-criado_em")

    computadores = [
        {
            "id": ativacao.id,
            "nome_computador": ativacao.nome_computador,
            "sistema_operacional": ativacao.sistema_operacional,
            "installation_id": str(ativacao.installation_id),
            "status": ativacao.status,
        }
        for ativacao in ativacoes
    ]

    return JsonResponse({"computadores": computadores})


@login_required
def visualizar_ativacao(request, id):
    ativacao = get_object_or_404(
        Ativacao.objects.select_related(
            "licenca",
            "licenca__cliente",
            "licenca__plano",
        ),
        id=id,
    )

    return render(
        request,
        "ativacoes/ativacao_detalhes.html",
        {"ativacao": ativacao},
    )


@login_required
def editar_ativacao(request, id):
    ativacao = get_object_or_404(Ativacao, id=id)
    status_anterior = ativacao.status

    if request.method == "POST":
        form = AtivacaoForm(request.POST, instance=ativacao)

        if form.is_valid():
            ativacao = form.save()

            if (
                ativacao.status == Ativacao.Status.DESATIVADA
                and not ativacao.data_desativacao
            ):
                ativacao.data_desativacao = timezone.now()
                ativacao.save(update_fields=["data_desativacao"])

            elif (
                ativacao.status == Ativacao.Status.ATIVA
                and status_anterior == Ativacao.Status.DESATIVADA
            ):
                ativacao.data_desativacao = None
                ativacao.save(update_fields=["data_desativacao"])

            messages.success(
                request,
                f"Ativação {ativacao.codigo_ativacao} atualizada com sucesso.",
            )
            return redirect("ativacoes")

    else:
        form = AtivacaoForm(instance=ativacao)

    return render(
        request,
        "ativacoes/ativacao_form.html",
        {
            "form": form,
            "ativacao": ativacao,
            "titulo": "Editar Ativação",
            "subtitulo": "Atualize os dados da instalação.",
            "acao": "Salvar alterações",
        },
    )


@login_required
def excluir_ativacao(request, id):
    ativacao = get_object_or_404(
        Ativacao.objects.select_related("licenca", "licenca__cliente"),
        id=id,
    )

    if request.method == "POST":
        codigo = ativacao.codigo_ativacao
        ativacao.delete()

        messages.success(
            request,
            f"Ativação {codigo} excluída com sucesso.",
        )
        return redirect("ativacoes")

    return render(
        request,
        "ativacoes/ativacao_confirmar_exclusao.html",
        {"ativacao": ativacao},
    )


@login_required
@permission_required("ativacoes.gerar_codigo_inicial", raise_exception=True)
def gerar_codigo_inicial(request):
    agora = timezone.now()
    hoje = timezone.localdate()
    codigo_exibicao = None

    licencas = Licenca.objects.select_related(
        "cliente",
        "plano",
    ).order_by("-criado_em")

    codigos = CodigoAtivacaoInicial.objects.select_related(
        "licenca",
        "licenca__cliente",
    ).order_by("-criado_em")

    if request.method == "POST":
        licenca_id = request.POST.get("licenca_id", "").strip()

        try:
            licenca = licencas.get(pk=licenca_id)
        except (Licenca.DoesNotExist, ValueError, TypeError):
            messages.error(request, "Selecione uma licença válida.")
        else:
            if licenca.status not in (
                Licenca.Status.ATIVA,
                Licenca.Status.EM_TESTE,
            ):
                messages.error(
                    request,
                    "Não é possível gerar código para uma licença "
                    "suspensa, expirada, cancelada ou bloqueada.",
                )

            elif licenca.data_fim and licenca.data_fim < hoje:
                messages.error(
                    request,
                    "Esta licença está vencida. Regularize a validade "
                    "antes de gerar um código.",
                )

            else:
                codigo_pendente = CodigoAtivacaoInicial.objects.filter(
                    licenca=licenca,
                    utilizado_em__isnull=True,
                    revogado_em__isnull=True,
                    expira_em__gt=agora,
                ).exists()

                if codigo_pendente:
                    messages.error(
                        request,
                        "Esta licença já possui um código inicial "
                        "pendente. Aguarde a expiração ou revogue-o "
                        "antes de gerar outro.",
                    )
                else:
                    codigo_obj = CodigoAtivacaoInicial(
                        licenca=licenca,
                        expira_em=agora + timedelta(hours=24),
                    )

                    codigo_exibicao = codigo_obj.definir_codigo()
                    codigo_obj.save()

                    messages.success(
                        request,
                        "Código gerado. Copie e guarde-o agora; "
                        "o código original não poderá ser recuperado.",
                    )

                    codigos = CodigoAtivacaoInicial.objects.select_related(
                        "licenca",
                        "licenca__cliente",
                    ).order_by("-criado_em")

    return render(
        request,
        "ativacoes/codigos_iniciais.html",
        {
            "licencas": licencas,
            "codigos": codigos,
            "codigo_exibicao": codigo_exibicao,
            "agora": timezone.now(),
        },
    )

@csrf_exempt
@require_POST
def api_ativar_instalacao(request):
    """
    Ativa uma instalação usando um código inicial de uso único
    e uma credencial individual da instalação.
    """
    import json

    try:
        dados = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"sucesso": False, "erro": "JSON inválido."},
            status=400,
        )

    if not isinstance(dados, dict):
        return JsonResponse(
            {"sucesso": False, "erro": "Formato de dados inválido."},
            status=400,
        )

    codigo = dados.get("codigo", "")
    credencial = dados.get("credencial", "")
    nome_computador = dados.get("nome_computador", "")
    sistema_operacional = dados.get("sistema_operacional", "")
    installation_id = dados.get("installation_id", "")

    if not all(
        isinstance(valor, str)
        for valor in (
            codigo,
            credencial,
            nome_computador,
            sistema_operacional,
            installation_id,
        )
    ):
        return JsonResponse(
            {"sucesso": False, "erro": "Dados inválidos."},
            status=400,
        )

    codigo = codigo.strip()
    credencial = credencial.strip()
    nome_computador = nome_computador.strip()
    sistema_operacional = sistema_operacional.strip()
    installation_id = installation_id.strip()

    if not codigo or not credencial or not nome_computador or not installation_id:
        return JsonResponse(
            {
                "sucesso": False,
                "erro": (
                    "Informe o código, a credencial, o identificador "
                    "da instalação e o nome do computador."
                ),
            },
            status=400,
        )

    if len(credencial) < 32 or len(credencial) > 256:
        return JsonResponse(
            {"sucesso": False, "erro": "Credencial inválida."},
            status=400,
        )

    if len(nome_computador) > 150 or len(sistema_operacional) > 100:
        return JsonResponse(
            {"sucesso": False, "erro": "Dados do computador muito longos."},
            status=400,
        )

    try:
        installation_uuid = uuid.UUID(installation_id)
    except (ValueError, TypeError, AttributeError):
        return JsonResponse(
            {
                "sucesso": False,
                "erro": "O identificador da instalação deve ser um UUID válido.",
            },
            status=400,
        )

    credencial_hash = hashlib.sha256(
        credencial.encode("utf-8")
    ).hexdigest()

    agora = timezone.now()
    hoje = timezone.localdate()

    try:
        with transaction.atomic():
            codigo_obj = (
                CodigoAtivacaoInicial.objects
                .select_for_update()
                .select_related("licenca")
                .get(
                    codigo_hash=CodigoAtivacaoInicial.calcular_hash(codigo)
                )
            )

            licenca = Licenca.objects.select_for_update().get(
                pk=codigo_obj.licenca_id
            )

            avaliacao = (
                Avaliacao.objects
                .select_for_update()
                .filter(licenca=licenca)
                .first()
            )

            # O identificador deve pertencer a uma única licença.
            existente = (
                Ativacao.objects
                .select_for_update()
                .filter(installation_id=installation_uuid)
                .first()
            )

            if existente:
                if existente.licenca_id != licenca.pk:
                    return JsonResponse(
                        {
                            "sucesso": False,
                            "erro": (
                                "Este identificador já está associado "
                                "a outra licença."
                            ),
                        },
                        status=409,
                    )

                if (
                    not existente.credencial_hash
                    or not secrets.compare_digest(
                        existente.credencial_hash,
                        credencial_hash,
                    )
                ):
                    return JsonResponse(
                        {
                            "sucesso": False,
                            "erro": (
                                "Credencial não autorizada para "
                                "esta instalação."
                            ),
                        },
                        status=409,
                    )

                if existente.status != Ativacao.Status.ATIVA:
                    return JsonResponse(
                        {
                            "sucesso": False,
                            "erro": "Esta instalação está desativada.",
                        },
                        status=403,
                    )

                if licenca.status not in (
                    Licenca.Status.ATIVA,
                    Licenca.Status.EM_TESTE,
                ):
                    return JsonResponse(
                        {
                            "sucesso": False,
                            "erro": "A licença não está autorizada.",
                        },
                        status=403,
                    )

                if avaliacao:
                    if (
                        avaliacao.status != Avaliacao.Status.EM_ANDAMENTO
                        or avaliacao.installation_id != installation_uuid
                        or not avaliacao.data_expiracao
                        or agora >= avaliacao.data_expiracao
                    ):
                        return JsonResponse(
                            {
                                "sucesso": False,
                                "erro": (
                                    "O período de avaliação terminou "
                                    "ou esta instalação não está autorizada."
                                ),
                            },
                            status=403,
                        )
                else:
                    if licenca.data_inicio > hoje:
                        return JsonResponse(
                            {
                                "sucesso": False,
                                "erro": (
                                    "A validade da licença ainda não começou."
                                ),
                            },
                            status=403,
                        )

                    if licenca.data_fim and licenca.data_fim < hoje:
                        return JsonResponse(
                            {
                                "sucesso": False,
                                "erro": "A licença está vencida.",
                            },
                            status=403,
                        )

                return JsonResponse(
                    {
                        "sucesso": True,
                        "mensagem": "Esta instalação já está registrada.",
                        "codigo_ativacao": existente.codigo_ativacao,
                        "installation_id": str(existente.installation_id),
                        "status": existente.status,
                        "data_fim": (
                            avaliacao.data_expiracao.date().isoformat()
                            if avaliacao and avaliacao.data_expiracao
                            else (
                                licenca.data_fim.isoformat()
                                if licenca.data_fim
                                else None
                            )
                        ),
                    }
                )

            # Impede que uma avaliação seja transferida para outro computador.
            if (
                avaliacao
                and avaliacao.primeira_ativacao is not None
                and avaliacao.installation_id != installation_uuid
            ):
                return JsonResponse(
                    {
                        "sucesso": False,
                        "erro": (
                            "Esta avaliação já está vinculada "
                            "a outro computador."
                        ),
                    },
                    status=409,
                )

            if not codigo_obj.esta_disponivel:
                return JsonResponse(
                    {
                        "sucesso": False,
                        "erro": (
                            "Código inválido, expirado, revogado "
                            "ou já utilizado."
                        ),
                    },
                    status=400,
                )

            if licenca.status not in (
                Licenca.Status.ATIVA,
                Licenca.Status.EM_TESTE,
            ):
                return JsonResponse(
                    {
                        "sucesso": False,
                        "erro": "A licença não está autorizada.",
                    },
                    status=403,
                )

            if not avaliacao:
                if licenca.data_inicio > hoje:
                    return JsonResponse(
                        {
                            "sucesso": False,
                            "erro": (
                                "A validade da licença ainda não começou."
                            ),
                        },
                        status=403,
                    )

                if licenca.data_fim and licenca.data_fim < hoje:
                    return JsonResponse(
                        {
                            "sucesso": False,
                            "erro": "A licença está vencida.",
                        },
                        status=403,
                    )

            else:
                if avaliacao.status not in (
                    Avaliacao.Status.AGUARDANDO,
                    Avaliacao.Status.EM_ANDAMENTO,
                ):
                    return JsonResponse(
                        {
                            "sucesso": False,
                            "erro": (
                                "Esta avaliação não está autorizada "
                                "para ativação."
                            ),
                        },
                        status=403,
                    )

                if (
                    avaliacao.data_expiracao
                    and agora >= avaliacao.data_expiracao
                ):
                    return JsonResponse(
                        {
                            "sucesso": False,
                            "erro": "O período de avaliação terminou.",
                        },
                        status=403,
                    )

            ativas = Ativacao.objects.filter(
                licenca=licenca,
                status=Ativacao.Status.ATIVA,
            ).count()

            if ativas >= licenca.limite_maquinas:
                return JsonResponse(
                    {
                        "sucesso": False,
                        "erro": (
                            "A licença atingiu o limite de "
                            "computadores autorizados."
                        ),
                    },
                    status=409,
                )

            ativacao = Ativacao(
                licenca=licenca,
                installation_id=installation_uuid,
                credencial_hash=credencial_hash,
                nome_computador=nome_computador,
                sistema_operacional=sistema_operacional,
                status=Ativacao.Status.ATIVA,
                ultimo_contato=agora,
            )
            ativacao.save()

            # Somente a primeira ativação inicia os 30 dias.
            primeira_ativacao = (
                avaliacao is not None
                and avaliacao.primeira_ativacao is None
            )

            if primeira_ativacao:
                avaliacao.primeira_ativacao = agora
                avaliacao.data_expiracao = agora + timedelta(days=30)
                avaliacao.installation_id = installation_uuid
                avaliacao.computador_autorizado = nome_computador
                avaliacao.status = Avaliacao.Status.EM_ANDAMENTO

                avaliacao.save(
                    update_fields=[
                        "primeira_ativacao",
                        "data_expiracao",
                        "installation_id",
                        "computador_autorizado",
                        "status",
                        "atualizado_em",
                    ]
                )

                HistoricoAvaliacao.objects.create(
                    avaliacao=avaliacao,
                    tipo=HistoricoAvaliacao.Tipo.ATIVACAO,
                    descricao=(
                        f"Primeira ativação realizada no computador "
                        f"{nome_computador}. Período de 30 dias iniciado."
                    ),
                )

            codigo_obj.utilizado_em = agora
            codigo_obj.save(update_fields=["utilizado_em"])

    except CodigoAtivacaoInicial.DoesNotExist:
        return JsonResponse(
            {"sucesso": False, "erro": "Código inicial inválido."},
            status=400,
        )

    except Licenca.DoesNotExist:
        return JsonResponse(
            {"sucesso": False, "erro": "Licença não encontrada."},
            status=404,
        )

    except ValidationError as erro:
        logger.warning(
            "Validação recusou a ativação da instalação %s: %s",
            installation_id,
            erro,
        )
        return JsonResponse(
            {
                "sucesso": False,
                "erro": "A ativação não atende às regras da licença.",
            },
            status=400,
        )

    except IntegrityError:
        logger.exception(
            "Conflito de integridade ao ativar instalação %s.",
            installation_id,
        )
        return JsonResponse(
            {
                "sucesso": False,
                "erro": (
                    "Não foi possível registrar a instalação. "
                    "Verifique se ela já está cadastrada."
                ),
            },
            status=409,
        )

    except Exception:
        logger.exception(
            "Erro inesperado ao ativar instalação %s.",
            installation_id,
        )
        return JsonResponse(
            {
                "sucesso": False,
                "erro": "Não foi possível concluir a ativação.",
            },
            status=500,
        )

    return JsonResponse(
        {
            "sucesso": True,
            "mensagem": "Instalação ativada com sucesso.",
            "codigo_ativacao": ativacao.codigo_ativacao,
            "installation_id": str(ativacao.installation_id),
            "licenca": licenca.codigo,
            "status": ativacao.status,
            "data_fim": (
                avaliacao.data_expiracao.date().isoformat()
                if avaliacao and avaliacao.data_expiracao
                else (
                    licenca.data_fim.isoformat()
                    if licenca.data_fim
                    else None
                )
            ),
        },
        status=201,
    )

@login_required
@permission_required("ativacoes.revogar_codigo_inicial", raise_exception=True)
@require_POST
def revogar_codigo_inicial(request, id):
    codigo = get_object_or_404(
        CodigoAtivacaoInicial,
        id=id,
    )

    if codigo.utilizado_em is not None:
        messages.error(
            request,
            "Este código já foi utilizado e não pode ser revogado como pendente.",
        )

    elif codigo.revogado_em is not None:
        messages.warning(
            request,
            "Este código já foi revogado.",
        )

    else:
        codigo.revogado_em = timezone.now()
        codigo.save(update_fields=["revogado_em"])

        messages.success(
            request,
            "Código inicial revogado. O registro foi preservado no histórico.",
        )

    return redirect("gerar_codigo_inicial")


@csrf_exempt
@require_POST
def api_consultar_licenca(request):
    import json

    try:
        # -------------------------------------------------
        # 1. Ler e validar o JSON recebido
        # -------------------------------------------------
        try:
            dados = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse(
                {
                    "sucesso": False,
                    "erro": "JSON inválido.",
                },
                status=400,
            )

        if not isinstance(dados, dict):
            return JsonResponse(
                {
                    "sucesso": False,
                    "erro": "Dados inválidos.",
                },
                status=400,
            )

        # -------------------------------------------------
        # 2. Validar os dados de autenticação
        # -------------------------------------------------
        installation_id = dados.get("installation_id", "")
        credencial = dados.get("credencial", "")

        if (
            not isinstance(installation_id, str)
            or not isinstance(credencial, str)
        ):
            return JsonResponse(
                {
                    "sucesso": False,
                    "erro": "Dados de autenticação inválidos.",
                },
                status=400,
            )

        installation_id = installation_id.strip()
        credencial = credencial.strip()

        if not credencial or not 32 <= len(credencial) <= 256:
            return JsonResponse(
                {
                    "sucesso": False,
                    "erro": "Credencial inválida.",
                },
                status=401,
            )

        # -------------------------------------------------
        # 3. Validar o UUID da instalação
        # -------------------------------------------------
        try:
            installation_uuid = uuid.UUID(installation_id)
        except (ValueError, TypeError, AttributeError):
            return JsonResponse(
                {
                    "sucesso": False,
                    "erro": "UUID inválido.",
                },
                status=400,
            )

        # -------------------------------------------------
        # 4. Localizar a ativação
        # -------------------------------------------------
        ativacao = (
            Ativacao.objects
            .select_related("licenca")
            .filter(installation_id=installation_uuid)
            .first()
        )

        if not ativacao:
            return JsonResponse(
                {
                    "sucesso": False,
                    "erro": "Instalação não encontrada.",
                },
                status=404,
            )

        # -------------------------------------------------
        # 5. Conferir a credencial
        # -------------------------------------------------
        credencial_hash = hashlib.sha256(
            credencial.encode("utf-8")
        ).hexdigest()

        if (
            not ativacao.credencial_hash
            or not secrets.compare_digest(
                ativacao.credencial_hash,
                credencial_hash,
            )
        ):
            return JsonResponse(
                {
                    "sucesso": False,
                    "erro": "Credencial não autorizada.",
                },
                status=401,
            )

        # -------------------------------------------------
        # 6. Atualizar último contato
        # -------------------------------------------------
        agora = timezone.now()
        hoje = timezone.localdate()

        licenca = ativacao.licenca

        # -------------------------------------------------
        # 7. Verificar se existe avaliação vinculada
        # -------------------------------------------------
        avaliacao = (
            Avaliacao.objects
            .filter(licenca=licenca)
            .first()
        )

        if (
            avaliacao
            and avaliacao.installation_id
            != ativacao.installation_id
        ):
            return JsonResponse(
                {
                    "sucesso": False,
                    "erro": (
                        "Esta instalação não está autorizada "
                        "para esta avaliação."
                    ),
                    "licenca_valida": False,
                },
                status=403,
            )

        # -------------------------------------------------
        # 8. Verificar validade da licença
        # -------------------------------------------------
        if avaliacao:
            # Licença de avaliação
            licenca_valida = (
                ativacao.status == Ativacao.Status.ATIVA
                and licenca.status in (
                    Licenca.Status.ATIVA,
                    Licenca.Status.EM_TESTE,
                )
                and avaliacao.status
                == Avaliacao.Status.EM_ANDAMENTO
                and avaliacao.primeira_ativacao is not None
                and avaliacao.data_expiracao is not None
                and agora < avaliacao.data_expiracao
            )

        else:
            # Licença comercial
            licenca_valida = (
                ativacao.status == Ativacao.Status.ATIVA
                and licenca.status in (
                    Licenca.Status.ATIVA,
                    Licenca.Status.EM_TESTE,
                )
                and licenca.data_inicio is not None
                and licenca.data_inicio <= hoje
                and (
                    licenca.data_fim is None
                    or licenca.data_fim >= hoje
                )
            )

        # -------------------------------------------------
        # 9. Determinar a data final
        # -------------------------------------------------
        if avaliacao and avaliacao.data_expiracao:
            data_fim = avaliacao.data_expiracao.date().isoformat()

        elif licenca.data_fim:
            data_fim = licenca.data_fim.isoformat()

        else:
            data_fim = None

        # Atualiza o contato após validar a instalação
        ativacao.ultimo_contato = agora
        ativacao.save(update_fields=["ultimo_contato"])

        # -------------------------------------------------
        # 10. Retornar resultado
        # -------------------------------------------------
        return JsonResponse({
            "sucesso": True,
            "installation_id": str(ativacao.installation_id),
            "status_ativacao": ativacao.status,
            "status_licenca": licenca.status,
            "tipo_licenca": licenca.tipo,
            "licenca": licenca.codigo,
            "data_inicio": (
                licenca.data_inicio.isoformat()
                if licenca.data_inicio
                else None
            ),
            "data_fim": data_fim,
            "licenca_valida": licenca_valida,
        })

    except Exception:
        logger.exception(
            "Erro inesperado ao consultar licença."
        )

        return JsonResponse(
            {
                "sucesso": False,
                "erro": "Erro interno ao consultar licença.",
            },
            status=500,
        )
