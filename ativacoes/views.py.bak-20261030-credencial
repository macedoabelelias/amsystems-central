import uuid

from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from licencas.models import Licenca

from .forms import AtivacaoForm
from .models import Ativacao, CodigoAtivacaoInicial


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
@user_passes_test(lambda user: user.is_staff)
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
            # Somente licenças ativas ou em teste podem receber códigos.
            if licenca.status not in (
                Licenca.Status.ATIVA,
                Licenca.Status.EM_TESTE,
            ):
                messages.error(
                    request,
                    "Não é possível gerar código para uma licença "
                    "suspensa, expirada, cancelada ou bloqueada.",
                )

            # Uma licença com data final não pode estar vencida.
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
    Ativa uma instalação usando um código inicial de uso único.
    Recebe JSON com codigo, installation_id, nome_computador
    e sistema_operacional.
    """
    import json

    try:
        dados = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"sucesso": False, "erro": "JSON inválido."},
            status=400,
        )

    codigo = dados.get("codigo", "")
    nome_computador = dados.get("nome_computador", "")
    sistema_operacional = dados.get("sistema_operacional", "")
    installation_id = dados.get("installation_id", "")

    if not all(
        isinstance(valor, str)
        for valor in (
            codigo,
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
    nome_computador = nome_computador.strip()
    sistema_operacional = sistema_operacional.strip()

    if not codigo or not nome_computador or not installation_id:
        return JsonResponse(
            {
                "sucesso": False,
                "erro": "Informe o código, o identificador da instalação "
                        "e o nome do computador.",
            },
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

            codigo_obj = CodigoAtivacaoInicial.objects.select_for_update().get(
                pk=codigo_obj.pk
            )
            licenca = Licenca.objects.select_for_update().get(
                pk=codigo_obj.licenca_id
            )

            # Repetir a mesma solicitação não cria uma segunda instalação.
            existente = Ativacao.objects.filter(
                installation_id=installation_uuid,
                licenca=licenca,
            ).first()

            if existente:
                return JsonResponse({
                    "sucesso": True,
                    "mensagem": "Esta instalação já está registrada.",
                    "codigo_ativacao": existente.codigo_ativacao,
                    "installation_id": str(existente.installation_id),
                    "status": existente.status,
                })

            if not codigo_obj.esta_disponivel:
                return JsonResponse(
                    {
                        "sucesso": False,
                        "erro": "Código inválido, expirado, revogado ou já utilizado.",
                    },
                    status=400,
                )

            if licenca.status not in (
                Licenca.Status.ATIVA,
                Licenca.Status.EM_TESTE,
            ):
                return JsonResponse(
                    {"sucesso": False, "erro": "A licença não está autorizada."},
                    status=403,
                )

            if licenca.data_inicio > hoje:
                return JsonResponse(
                    {"sucesso": False, "erro": "A validade da licença ainda não começou."},
                    status=403,
                )

            if licenca.data_fim and licenca.data_fim < hoje:
                return JsonResponse(
                    {"sucesso": False, "erro": "A licença está vencida."},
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
                        "erro": "A licença atingiu o limite de computadores autorizados.",
                    },
                    status=409,
                )

            ativacao = Ativacao(
                licenca=licenca,
                installation_id=installation_uuid,
                nome_computador=nome_computador,
                sistema_operacional=sistema_operacional,
                status=Ativacao.Status.ATIVA,
                ultimo_contato=agora,
            )
            ativacao.save()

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
    except Exception:
        # O detalhe técnico não deve ser exposto ao cliente da API.
        return JsonResponse(
            {"sucesso": False, "erro": "Não foi possível concluir a ativação."},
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
            "data_fim": licenca.data_fim.isoformat() if licenca.data_fim else None,
        },
        status=201,
    )


@login_required
@user_passes_test(lambda user: user.is_staff)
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
        dados = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"sucesso": False, "erro": "JSON inválido."},
            status=400,
        )

    installation_id = dados.get("installation_id", "")

    if not isinstance(installation_id, str):
        return JsonResponse(
            {"sucesso": False, "erro": "Identificador inválido."},
            status=400,
        )

    try:
        installation_uuid = uuid.UUID(installation_id.strip())
    except (ValueError, TypeError, AttributeError):
        return JsonResponse(
            {"sucesso": False, "erro": "UUID inválido."},
            status=400,
        )

    ativacao = (
        Ativacao.objects
        .select_related("licenca")
        .filter(installation_id=installation_uuid)
        .first()
    )

    if not ativacao:
        return JsonResponse(
            {"sucesso": False, "erro": "Instalação não encontrada."},
            status=404,
        )

    licenca = ativacao.licenca
    hoje = timezone.localdate()

    licenca_valida = (
        licenca.status in (
            Licenca.Status.ATIVA,
            Licenca.Status.EM_TESTE,
        )
        and licenca.data_inicio <= hoje
        and (licenca.data_fim is None or licenca.data_fim >= hoje)
    )

    return JsonResponse({
        "sucesso": True,
        "installation_id": str(ativacao.installation_id),
        "codigo_ativacao": ativacao.codigo_ativacao,
        "status_ativacao": ativacao.status,
        "status_licenca": licenca.status,
        "licenca": licenca.codigo,
        "data_inicio": (
            licenca.data_inicio.isoformat()
            if licenca.data_inicio else None
        ),
        "data_fim": (
            licenca.data_fim.isoformat()
            if licenca.data_fim else None
        ),
        "licenca_valida": licenca_valida,
    })


