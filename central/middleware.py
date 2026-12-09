from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.http import HttpResponseForbidden

from implantacoes.models import AcessoImplantacao


class ProtecaoAdministrativaMiddleware:
    """
    Restringe a Central ao superusuário.
    Funcionários autorizados podem acessar exclusivamente Implantações.
    As APIs possuem autenticação própria.
    """

    ROTAS_PUBLICAS = (
        "/accounts/login/",
         "/accounts/logout/",
        "/accounts/password-reset/",
        "/accounts/password-reset/done/",
        "/accounts/reset/",
    )

    ROTAS_API = (
        "/api/ativacoes/ativar/",
        "/api/licencas/consultar/",
    )

    ROTA_IMPLANTACOES = "/implantacoes/"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        caminho = request.path

        if caminho.startswith(("/static/", "/media/")):
            return self.get_response(request)

        if caminho in self.ROTAS_API:
            return self.get_response(request)

        if any(
            caminho == rota or caminho.startswith(rota)
            for rota in self.ROTAS_PUBLICAS
        ):
            return self.get_response(request)

        if not request.user.is_authenticated:
            return redirect_to_login(
                request.get_full_path(),
                settings.LOGIN_URL,
            )

        if request.user.is_superuser:
            return self.get_response(request)

        if caminho == "/meu-perfil/":
            return self.get_response(request)

        # Dashboard dos funcionários autorizados
        if caminho == "/":
            autorizado = AcessoImplantacao.objects.filter(
                usuario=request.user,
                ativo=True,
            ).exists()

            if autorizado:
                return self.get_response(request)

            return HttpResponseForbidden(
                "Você não possui autorização para acessar o Dashboard Operacional."
            )

        if caminho.startswith(self.ROTA_IMPLANTACOES):
            autorizado = AcessoImplantacao.objects.filter(
                usuario=request.user,
                ativo=True,
            ).exists()

            if autorizado:
                return self.get_response(request)

            return HttpResponseForbidden(
                "Você não possui autorização para acessar a Gestão de Implantações."
            )

        return HttpResponseForbidden(
            "Acesso restrito ao administrador principal."
        )
