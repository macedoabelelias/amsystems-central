
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models.deletion import ProtectedError


from .forms import ContratoForm
from .models import Contrato


@login_required
def listar_contratos(request):

    contratos = Contrato.objects.select_related(
        "cliente",
        "plano",
    ).all()

    busca = request.GET.get("busca", "").strip()
    status = request.GET.get("status", "").strip()

    if busca:
        contratos = contratos.filter(
            numero__icontains=busca
        ) | contratos.filter(
            cliente__nome_razao_social__icontains=busca
        ) | contratos.filter(
            plano__nome__icontains=busca
        )

    if status:
        contratos = contratos.filter(
            status=status
        )

    contratos = contratos.order_by(
        "-criado_em"
    )

    return render(
        request,
        "contratos.html",
        {
            "contratos": contratos,
            "busca": busca,
            "status": status,
            "status_choices": Contrato.Status.choices,
        },
    )


@login_required
def novo_contrato(request):

    if request.method == "POST":

        form = ContratoForm(
            request.POST
        )

        if form.is_valid():

            form.save()

            return redirect(
                "contratos"
            )

    else:

        form = ContratoForm()

    return render(
        request,
        "contrato_form.html",
        {
            "form": form,
            "titulo": "Novo Contrato",
        },
    )


@login_required
def visualizar_contrato(request, id):

    contrato = get_object_or_404(
        Contrato.objects.select_related(
            "cliente",
            "plano",
        ),
        id=id,
    )

    return render(
        request,
        "contrato_detalhes.html",
        {
            "contrato": contrato,
        },
    )


@login_required
def editar_contrato(request, id):

    contrato = get_object_or_404(
        Contrato,
        id=id,
    )

    if request.method == "POST":

        form = ContratoForm(
            request.POST,
            instance=contrato,
        )

        if form.is_valid():

            form.save()

            return redirect(
                "contratos"
            )

    else:

        form = ContratoForm(
            instance=contrato
        )

    return render(
        request,
        "contrato_form.html",
        {
            "form": form,
            "titulo": "Editar Contrato",
            "contrato": contrato,
        },
    )



@login_required
def excluir_contrato(request, id):

    contrato = get_object_or_404(
        Contrato,
        id=id,
    )

    if request.method == "POST":

        numero = contrato.numero

        try:
            contrato.delete()

        except ProtectedError:
            messages.error(
                request,
                (
                    f"O contrato {numero} não pode ser excluído "
                    "porque existem registros vinculados, como "
                    "licenças ou informações financeiras. "
                    "O histórico foi preservado."
                ),
            )

            return redirect("contratos")

        messages.success(
            request,
            f"Contrato {numero} excluído com sucesso.",
        )

        return redirect("contratos")

    return render(
        request,
        "contrato_confirmar_exclusao.html",
        {
            "contrato": contrato,
        },
    )


@login_required
def encerrar_contrato(request, id):
    if request.method != "POST":
        messages.error(
            request,
            "O encerramento precisa ser confirmado pelo formulário."
        )
        return redirect("contratos")

    contrato = get_object_or_404(Contrato, id=id)

    if contrato.status == Contrato.Status.ENCERRADO:
        messages.info(
            request,
            f"O contrato {contrato.numero} já está encerrado."
        )
        return redirect("contratos")

    contrato.status = Contrato.Status.ENCERRADO
    contrato.save(update_fields=["status"])

    messages.success(
        request,
        f"Contrato {contrato.numero} encerrado. "
        "A licença e os registros financeiros foram preservados."
    )

    return redirect("contratos")
