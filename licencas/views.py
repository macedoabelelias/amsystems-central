from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LicencaForm
from .models import Licenca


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


def visualizar_licenca(request, id):

    licenca = get_object_or_404(
        Licenca.objects.select_related(
            "cliente",
            "plano",
            "contrato",
        ),
        id=id,
    )

    return render(
        request,
        "licenca_detalhes.html",
        {
            "licenca": licenca,
        },
    )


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