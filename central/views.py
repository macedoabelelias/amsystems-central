from datetime import timedelta


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import get_user_model

from django.utils import timezone
from django.utils.dateparse import parse_date

from clientes.models import Cliente
from planos.models import Plano
from contratos.models import Contrato
from licencas.models import Licenca
from ativacoes.models import Ativacao

from planos.forms import PlanoForm

from implantacoes.models import Implantacao
from implantacoes.models import PerfilFuncionario

def queryset_implantacoes_usuario(request):
    queryset = Implantacao.objects.all()

    if not request.user.is_superuser:
        queryset = queryset.filter(
            responsavel_implantacao=request.user
        )

    return queryset


def get_implantacao_permitida(request, pk):
    return get_object_or_404(
        queryset_implantacoes_usuario(request),
        pk=pk,
    )



@login_required
def dashboard(request):

    if not request.user.is_superuser:
        implantacoes = (
            queryset_implantacoes_usuario(request)
            .select_related("cliente")
            .order_by("-criado_em")
        )

        return render(
            request,
            "dashboard_operacional.html",
            {
                "implantacoes": implantacoes,
                "total_implantacoes": implantacoes.count(),
            },
        )

    hoje = timezone.localdate()
    limite_vencimento = hoje + timedelta(days=30)

    # ============================================================
    # ÚLTIMOS CONTRATOS
    # ============================================================

    ultimos_contratos = (
        Contrato.objects
        .select_related("cliente", "plano")
        .order_by("-criado_em")[:5]
    )

    # ============================================================
    # ÚLTIMAS ATIVAÇÕES
    # ============================================================

    ultimas_ativacoes = (
        Ativacao.objects
        .select_related("licenca", "licenca__cliente")
        .order_by("-data_ativacao")[:5]
    )

    # ============================================================
    # LICENÇAS PRÓXIMAS DO VENCIMENTO
    # ============================================================

    licencas_proximas_vencimento = (
        Licenca.objects
        .select_related("cliente", "plano")
        .filter(
            status=Licenca.Status.ATIVA,
            data_fim__gte=hoje,
            data_fim__lte=limite_vencimento,
        )
        .order_by("data_fim")[:5]
    )

    # ============================================================
    # CALCULAR DIAS RESTANTES PARA O VENCIMENTO
    # ============================================================

    for licenca in licencas_proximas_vencimento:
        if licenca.data_fim:
            licenca.dias_para_vencer = (
                licenca.data_fim - hoje
            ).days
        else:
            licenca.dias_para_vencer = None

    # ============================================================
    # INDICADORES DO DASHBOARD
    # ============================================================

    contexto = {
        "hoje": hoje,

        "ultimos_contratos": ultimos_contratos,
        "ultimas_ativacoes": ultimas_ativacoes,
        "licencas_proximas_vencimento": licencas_proximas_vencimento,

        "total_clientes": Cliente.objects.filter(
            ativo=True
        ).count(),

        "total_planos": Plano.objects.filter(
            ativo=True
        ).count(),

        "contratos_ativos": Contrato.objects.filter(
            status=Contrato.Status.ATIVO
        ).count(),

        "licencas_ativas": Licenca.objects.filter(
            status=Licenca.Status.ATIVA
        ).count(),

        "licencas_em_teste": Licenca.objects.filter(
            status=Licenca.Status.EM_TESTE
        ).count(),

        "ativacoes_ativas": Ativacao.objects.filter(
            status=Ativacao.Status.ATIVA
        ).count(),

        "licencas_expirando": Licenca.objects.filter(
            status=Licenca.Status.ATIVA,
            data_fim__gte=hoje,
            data_fim__lte=limite_vencimento,
        ).count(),

        "licencas_suspensas_bloqueadas": Licenca.objects.filter(
            status__in=[
                Licenca.Status.SUSPENSA,
                Licenca.Status.BLOQUEADA,
            ]
        ).count(),
    }

    return render(
        request,
        "dashboard.html",
        contexto
    )

@login_required
def clientes(request):

    clientes = Cliente.objects.all()

    busca = request.GET.get("busca", "").strip()
    status = request.GET.get("status", "").strip()

    if busca:
        from django.db.models import Q

        clientes = clientes.filter(
            Q(codigo_cliente__icontains=busca)
            | Q(nome_razao_social__icontains=busca)
            | Q(cpf_cnpj__icontains=busca)
            | Q(email__icontains=busca)
        )

    if status == "ativos":
        clientes = clientes.filter(ativo=True)

    elif status == "inativos":
        clientes = clientes.filter(ativo=False)

    clientes = clientes.order_by("nome_razao_social")

    contexto = {
        "clientes": clientes,
        "busca": busca,
        "status": status,
    }

    return render(
        request,
        "clientes.html",
        contexto
    )

@login_required
def novo_cliente(request):

    from clientes.forms import ClienteForm
    from django.contrib import messages
    from django.shortcuts import redirect

    if request.method == "POST":

        form = ClienteForm(request.POST)

        if form.is_valid():

            cliente = form.save()

            messages.success(
                request,
                f"Cliente {cliente.nome_razao_social} "
                f"cadastrado com sucesso! Código: {cliente.codigo_cliente}."
            )

            return redirect("clientes")

    else:

        form = ClienteForm()

    contexto = {
        "form": form,
    }

    return render(
        request,
        "cliente_form.html",
        contexto
    )



@login_required
def editar_cliente(request, id):

    from clientes.forms import ClienteForm
    from clientes.models import Cliente
    from django.contrib import messages
    from django.shortcuts import get_object_or_404, redirect

    cliente = get_object_or_404(
        Cliente,
        pk=id
    )

    if request.method == "POST":

        form = ClienteForm(
            request.POST,
            instance=cliente
        )

        if form.is_valid():

            cliente = form.save()

            messages.success(
                request,
                f"Cliente {cliente.nome_razao_social} "
                f"atualizado com sucesso!"
            )

            return redirect("clientes")

    else:

        form = ClienteForm(
            instance=cliente
        )

    contexto = {
        "form": form,
        "cliente": cliente,
        "edicao": True,
    }

    return render(
        request,
        "cliente_form.html",
        contexto
    )


@login_required
def alterar_status_cliente(request, id):
    if request.method != "POST":
        messages.error(
            request,
            "Esta ação precisa ser confirmada pelo formulário."
        )
        return redirect("clientes")

    cliente = get_object_or_404(Cliente, pk=id)

    acao = request.POST.get("acao", "").strip()

    if acao == "encerrar":
        if not cliente.ativo:
            messages.info(
                request,
                "Este cliente já está inativo."
            )
        else:
            cliente.ativo = False
            cliente.save(update_fields=["ativo", "atualizado_em"])
            messages.success(
                request,
                f"Cadastro de {cliente.nome_razao_social} encerrado. "
                "O histórico foi preservado."
            )

    elif acao == "reativar":
        if cliente.ativo:
            messages.info(
                request,
                "Este cliente já está ativo."
            )
        else:
            cliente.ativo = True
            cliente.save(update_fields=["ativo", "atualizado_em"])
            messages.success(
                request,
                f"Cadastro de {cliente.nome_razao_social} reativado."
            )

    else:
        messages.error(request, "Ação inválida. Nenhuma alteração realizada.")

    return redirect("clientes")


@login_required
def planos(request):

    planos = Plano.objects.all()

    busca = request.GET.get("busca", "").strip()
    status = request.GET.get("status", "").strip()

    if busca:
        from django.db.models import Q

        planos = planos.filter(
            Q(codigo__icontains=busca)
            | Q(nome__icontains=busca)
            | Q(descricao__icontains=busca)
        )

    if status == "ativos":
        planos = planos.filter(ativo=True)

    elif status == "inativos":
        planos = planos.filter(ativo=False)

    planos = planos.order_by("nome")

    contexto = {
        "planos": planos,
        "busca": busca,
        "status": status,
    }

    return render(
        request,
        "planos.html",
        contexto
    )

# ============================================================
# NOVO PLANO
# ============================================================

@login_required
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
        }
    )

# ============================================================
# ADMINISTRAÇÃO DA CENTRAL DE LICENÇA
# ============================================================

@login_required
def administracao(request):

    contexto = {
        "total_clientes": Cliente.objects.count(),
        "total_planos": Plano.objects.count(),
        "total_contratos": Contrato.objects.count(),
        "total_licencas": Licenca.objects.count(),
        "total_ativacoes": Ativacao.objects.count(),
    }

    return render(
        request,
        "administracao.html",
        contexto,
    )


from django.core.exceptions import ValidationError
from django.core.validators import validate_email


@login_required
def conta_administrador(request):
    if not request.user.is_superuser:
        messages.error(
            request,
            "Somente o administrador principal pode acessar esta página."
        )
        return redirect("dashboard")

    senha_form = PasswordChangeForm(request.user)

    if request.method == "POST":
        acao = request.POST.get("acao", "")

        if acao == "email":
            novo_email = request.POST.get("email", "").strip()

            try:
                validate_email(novo_email)

                request.user.email = novo_email
                request.user.save(update_fields=["email"])

                messages.success(request, "E-mail atualizado com sucesso.")
                return redirect("conta_administrador")

            except ValidationError:
                messages.error(request, "Informe um endereço de e-mail válido.")

        elif acao == "senha":
            senha_form = PasswordChangeForm(
                request.user,
                request.POST
            )

            if senha_form.is_valid():
                usuario = senha_form.save()
                update_session_auth_hash(request, usuario)

                messages.success(request, "Senha alterada com sucesso.")
                return redirect("conta_administrador")

            messages.error(
                request,
                "Não foi possível alterar a senha. Confira os campos informados."
            )

    return render(
        request,
        "conta_administrador.html",
        {
            "senha_form": senha_form,
            "email_atual": request.user.email,
        }
    )



@login_required
def meu_perfil(request):
    usuario = request.user

    perfil, criado = PerfilFuncionario.objects.get_or_create(
        usuario=usuario
    )

    if request.method == "POST":

        # Dados do usuário
        usuario.first_name = request.POST.get(
            "first_name", ""
        ).strip()

        usuario.last_name = request.POST.get(
            "last_name", ""
        ).strip()

        usuario.email = request.POST.get(
            "email", ""
        ).strip()

        # Dados complementares
        perfil.cpf = request.POST.get(
            "cpf", ""
        ).strip()

        data_nascimento_raw = request.POST.get(
            "data_nascimento", ""
        ).strip()

        perfil.cep = request.POST.get(
            "cep", ""
        ).strip()

        perfil.endereco = request.POST.get(
            "endereco", ""
        ).strip()

        perfil.numero = request.POST.get(
            "numero", ""
        ).strip()

        perfil.complemento = request.POST.get(
            "complemento", ""
        ).strip()

        perfil.bairro = request.POST.get(
            "bairro", ""
        ).strip()

        perfil.cidade = request.POST.get(
            "cidade", ""
        ).strip()

        perfil.estado = request.POST.get(
            "estado", ""
        ).strip().upper()

        perfil.telefone = request.POST.get(
            "telefone", ""
        ).strip()

        perfil.whatsapp = request.POST.get(
            "whatsapp", ""
        ).strip()

        # Validar CPF obrigatório
        if not perfil.cpf:
            messages.error(
                request,
                "O CPF é obrigatório."
            )

            return render(
                request,
                "perfil.html",
                {
                    "usuario": usuario,
                    "perfil": perfil,
                    "cpf_invalido": True,
                }
            )

        
        def cpf_valido(cpf):
            cpf = "".join(
                filter(str.isdigit, cpf or "")
            )

            if len(cpf) != 11:
                return False

            if cpf == cpf[0] * 11:
                return False

            for tamanho in (9, 10):
                soma = sum(
                    int(cpf[i]) * (tamanho + 1 - i)
                    for i in range(tamanho)
                )

                digito = (soma * 10) % 11

                if digito == 10:
                    digito = 0

                if digito != int(cpf[tamanho]):
                    return False

            return True


        # Validar e converter data de nascimento
        if data_nascimento_raw:
            perfil.data_nascimento = parse_date(
                data_nascimento_raw
            )

            if perfil.data_nascimento is None:
                messages.error(
                    request,
                    "Data de nascimento inválida."
                )

                return render(
                    request,
                    "perfil.html",
                    {
                        "usuario": usuario,
                        "perfil": perfil,
                        "cpf_invalido": False,
                        "data_nascimento_invalida": True,
                    }
                )
        else:
            perfil.data_nascimento = None

        # Salvar somente depois das validações
        usuario.save(
            update_fields=[
                "first_name",
                "last_name",
                "email",
            ]
        )

        perfil.save()

        messages.success(
            request,
            "Seus dados foram atualizados com sucesso."
        )

        return redirect("meu_perfil")

    return render(
        request,
        "perfil.html",
        {
            "usuario": usuario,
            "perfil": perfil,
            "cpf_invalido": False,
            "data_nascimento_invalida": False,
        }
    )
