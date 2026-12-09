from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .acesso_forms import FuncionarioImplantacaoForm
from .models import AcessoImplantacao, HistoricoAcessoImplantacao


def administrador_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login
            return redirect_to_login(request.get_full_path())

        if not request.user.is_superuser:
            return HttpResponseForbidden(
                "Acesso exclusivo ao Administrador."
            )

        return view_func(request, *args, **kwargs)

    return wrapper


@login_required
@administrador_required
def gerenciar_funcionarios_implantacao(request):
    User = get_user_model()

    if request.method == "POST":
        form = FuncionarioImplantacaoForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    usuario = User.objects.create_user(
                        username=form.cleaned_data["username"],
                        email=form.cleaned_data["email"],
                        password=form.cleaned_data["password"],
                        first_name=form.cleaned_data["first_name"],
                        last_name=form.cleaned_data["last_name"],
                        is_staff=False,
                        is_superuser=False,
                        is_active=True,
                    )

                    AcessoImplantacao.objects.create(
                        usuario=usuario,
                        ativo=True,
                        concedido_por=request.user,
                    )

                    HistoricoAcessoImplantacao.objects.create(
                        usuario=usuario,
                        acao=HistoricoAcessoImplantacao.CONCEDIDO,
                        realizado_por=request.user,
                        observacao="Cadastro inicial e autorização de acesso.",
                    )

                messages.success(
                    request,
                    "Funcionário cadastrado e autorizado com sucesso.",
                )
                return redirect("gerenciar_funcionarios_implantacao")

            except Exception:
                messages.error(
                    request,
                    "Não foi possível concluir o cadastro. Nenhuma alteração parcial foi mantida.",
                )
    else:
        form = FuncionarioImplantacaoForm()

    funcionarios = (
        AcessoImplantacao.objects
        .select_related("usuario", "concedido_por")
        .order_by("usuario__first_name", "usuario__username")
    )

    historico = (
        HistoricoAcessoImplantacao.objects
        .select_related("usuario", "realizado_por")
        .order_by("-realizado_em")[:50]
    )

    return render(
        request,
        "funcionarios_implantacao.html",
        {
            "form": form,
            "funcionarios": funcionarios,
            "historico": historico,
        },
    )


@login_required
@administrador_required
@require_POST
def alterar_acesso_funcionario_implantacao(request, pk):
    acesso = AcessoImplantacao.objects.select_related("usuario").filter(
        pk=pk
    ).first()

    if acesso is None:
        messages.error(request, "Autorização não encontrada.")
        return redirect("gerenciar_funcionarios_implantacao")

    with transaction.atomic():
        acesso.ativo = not acesso.ativo
        acesso.save(update_fields=["ativo", "atualizado_em"])

        HistoricoAcessoImplantacao.objects.create(
            usuario=acesso.usuario,
            acao=(
                HistoricoAcessoImplantacao.CONCEDIDO
                if acesso.ativo
                else HistoricoAcessoImplantacao.REVOGADO
            ),
            realizado_por=request.user,
        )

    messages.success(
        request,
        "Autorização atualizada com sucesso."
        if acesso.ativo
        else "Acesso do funcionário revogado com sucesso.",
    )

    return redirect("gerenciar_funcionarios_implantacao")
