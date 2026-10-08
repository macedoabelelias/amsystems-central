from django.shortcuts import get_object_or_404, redirect, render

from .forms import PlanoForm
from .models import Plano


def listar_planos(request):
    planos = Plano.objects.all()

    return render(
        request,
        "planos.html",
        {
            "planos": planos,
        },
    )


def novo_plano(request):
    if request.method == "POST":
        form = PlanoForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("planos")

    else:
        form = PlanoForm()

    return render(
        request,
        "plano_form.html",
        {
            "form": form,
            "titulo": "Novo Plano",
        },
    )


def editar_plano(request, id):
    plano = get_object_or_404(Plano, id=id)

    if request.method == "POST":
        form = PlanoForm(request.POST, instance=plano)

        if form.is_valid():
            form.save()
            return redirect("planos")

    else:
        form = PlanoForm(instance=plano)

    return render(
        request,
        "plano_form.html",
        {
            "form": form,
            "titulo": "Editar Plano",
            "plano": plano,
        },
    )


def visualizar_plano(request, id):
    plano = get_object_or_404(Plano, id=id)

    return render(
        request,
        "plano_detalhes.html",
        {
            "plano": plano,
        },
    )


def excluir_plano(request, id):
    plano = get_object_or_404(Plano, id=id)

    if request.method == "POST":
        plano.delete()
        return redirect("planos")

    return render(
        request,
        "plano_confirmar_exclusao.html",
        {
            "plano": plano,
        },
    )