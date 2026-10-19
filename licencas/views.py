
from calendar import monthrange
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import LicencaForm
from .models import HistoricoRenovacaoLicenca, Licenca



@login_required
def listar_licencas(request):

    licencas = Licenca.objects.select_related(
        "cliente",
        "plano",
        "contrato",
    ).all()

    busca = request.GET.get(
        "busca",
        ""
    ).strip()

    tipo = request.GET.get(
        "tipo",
        ""
    ).strip()

    status = request.GET.get(
        "status",
        ""
    ).strip()

    periodicidade = request.GET.get(
        "periodicidade",
        ""
    ).strip()

    if busca:

        licencas = licencas.filter(
            Q(codigo__icontains=busca)
            | Q(
                cliente__nome_razao_social__icontains=busca
            )
            | Q(
                plano__nome__icontains=busca
            )
        )

    if tipo:

        licencas = licencas.filter(
            tipo=tipo
        )

    if status:

        licencas = licencas.filter(
            status=status
        )

    if periodicidade:

        licencas = licencas.filter(
            periodicidade=periodicidade
        )

    licencas = licencas.order_by(
        "-criado_em"
    )

    return render(
        request,
        "licencas.html",
        {
            "licencas": licencas,
            "busca": busca,
            "tipo": tipo,
            "status": status,
            "periodicidade": periodicidade,
            "tipo_choices": Licenca.Tipo.choices,
            "status_choices": Licenca.Status.choices,
            "periodicidade_choices": (
                Licenca.Periodicidade.choices
            ),
        },
    )


@login_required
def nova_licenca(request):

    if request.method == "POST":

        form = LicencaForm(
            request.POST
        )

        if form.is_valid():

            form.save()

            return redirect(
                "licencas"
            )

    else:

        form = LicencaForm()

    return render(
        request,
        "licenca_form.html",
        {
            "form": form,
            "titulo": "Nova Licença",
        },
    )


@login_required
def visualizar_licenca(request, id):

    licenca = get_object_or_404(
        Licenca.objects.select_related(
            "cliente",
            "plano",
            "contrato",
        ),
        id=id,
    )

    
    historico_renovacoes = licenca.historico_renovacoes.select_related(
        "usuario"
    ).all()

    return render(
        request,
        "licenca_detalhes.html",
        {
            "licenca": licenca,
            "historico_renovacoes": historico_renovacoes,
        },
    )



@login_required
def editar_licenca(request, id):

    licenca = get_object_or_404(
        Licenca,
        id=id,
    )

    if request.method == "POST":

        form = LicencaForm(
            request.POST,
            instance=licenca,
        )

        if form.is_valid():

            form.save()

            return redirect(
                "licencas"
            )

    else:

        form = LicencaForm(
            instance=licenca
        )

    return render(
        request,
        "licenca_form.html",
        {
            "form": form,
            "titulo": "Editar Licença",
            "licenca": licenca,
        },
    )


@login_required
def excluir_licenca(request, id):

    licenca = get_object_or_404(
        Licenca,
        id=id,
    )

    if request.method == "POST":

        licenca.delete()

        return redirect(
            "licencas"
        )

    return render(
        request,
        "licenca_confirmar_exclusao.html",
        {
            "licenca": licenca,
        },
    )


@login_required
def renovar_licenca(request, id):

    if request.method != "POST":
        return redirect("visualizar_licenca", id=id)

    with transaction.atomic():

        licenca = get_object_or_404(
            Licenca.objects.select_for_update(),
            id=id,
        )

        if licenca.status == Licenca.Status.CANCELADA:
            messages.error(
                request,
                "Licenças canceladas não podem ser renovadas.",
            )
            return redirect("visualizar_licenca", id=id)

        if licenca.status == Licenca.Status.SUSPENSA:
            messages.error(
                request,
                "Reative a licença antes de renová-la.",
            )
            return redirect("visualizar_licenca", id=id)

        if licenca.status == Licenca.Status.BLOQUEADA:
            messages.error(
                request,
                "Regularize e reative a licença antes de renová-la.",
            )
            return redirect("visualizar_licenca", id=id)

        if licenca.status not in (
            Licenca.Status.ATIVA,
            Licenca.Status.EXPIRADA,
        ):
            messages.error(
                request,
                "O status atual da licença não permite renovação.",
            )
            return redirect("visualizar_licenca", id=id)

        if licenca.periodicidade not in (
            Licenca.Periodicidade.MENSAL,
            Licenca.Periodicidade.ANUAL,
        ):
            messages.error(
                request,
                "Defina a periodicidade mensal ou anual antes de renovar.",
            )
            return redirect("visualizar_licenca", id=id)

        hoje = timezone.localdate()
        vencimento_anterior = licenca.data_fim

        if vencimento_anterior and vencimento_anterior >= hoje:
            data_base = vencimento_anterior
        else:
            data_base = hoje

        if licenca.periodicidade == Licenca.Periodicidade.MENSAL:
            ano = data_base.year + (data_base.month // 12)
            mes = (data_base.month % 12) + 1
            dia = min(
                data_base.day,
                monthrange(ano, mes)[1],
            )
            vencimento_novo = date(ano, mes, dia)
        else:
            ano = data_base.year + 1
            dia = data_base.day

            if data_base.month == 2 and data_base.day == 29:
                dia = 28

            vencimento_novo = date(
                ano,
                data_base.month,
                dia,
            )

        HistoricoRenovacaoLicenca.objects.create(
            licenca=licenca,
            vencimento_anterior=vencimento_anterior,
            vencimento_novo=vencimento_novo,
            usuario=request.user,
            observacoes="Renovação de licença.",
        )

        licenca.data_inicio = hoje
        licenca.data_fim = vencimento_novo
        licenca.status = Licenca.Status.ATIVA
        licenca.save(
            update_fields=[
                "data_inicio",
                "data_fim",
                "status",
                "atualizado_em",
            ]
        )

    messages.success(
        request,
        f"Licença {licenca.codigo} renovada até "
        f"{vencimento_novo.strftime('%d/%m/%Y')}.",
    )

    return redirect("visualizar_licenca", id=id)


@login_required
def suspender_licenca(request, id):
    if request.method != "POST":
        return redirect("visualizar_licenca", id=id)

    with transaction.atomic():
        licenca = get_object_or_404(
            Licenca.objects.select_for_update(),
            id=id,
        )

        if licenca.status != Licenca.Status.ATIVA:
            messages.error(
                request,
                "Somente licenças ativas podem ser suspensas.",
            )
            return redirect("visualizar_licenca", id=id)

        licenca.status = Licenca.Status.SUSPENSA
        licenca.save(update_fields=["status", "atualizado_em"])

    messages.success(
        request,
        f"Licença {licenca.codigo} suspensa com sucesso.",
    )
    return redirect("visualizar_licenca", id=id)


@login_required
def reativar_licenca(request, id):
    if request.method != "POST":
        return redirect("visualizar_licenca", id=id)

    with transaction.atomic():
        licenca = get_object_or_404(
            Licenca.objects.select_for_update(),
            id=id,
        )

        if licenca.status not in (
            Licenca.Status.SUSPENSA,
            Licenca.Status.BLOQUEADA,
        ):
            messages.error(
                request,
                "Somente licenças suspensas ou bloqueadas podem ser reativadas.",
            )
            return redirect("visualizar_licenca", id=id)

        licenca.status = Licenca.Status.ATIVA
        licenca.save(update_fields=["status", "atualizado_em"])

    messages.success(
        request,
        f"Licença {licenca.codigo} reativada com sucesso. "
        "O vencimento foi mantido.",
    )
    return redirect("visualizar_licenca", id=id)

