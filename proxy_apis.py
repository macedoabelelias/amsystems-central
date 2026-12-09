import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "central.settings")

from central.wsgi import application as django_application


ROTAS_PERMITIDAS = {
    "/api/ativacoes/ativar/",
    "/api/licencas/consultar/",
}


def application(environ, start_response):
    caminho = environ.get("PATH_INFO", "")
    metodo = environ.get("REQUEST_METHOD", "").upper()

    if caminho not in ROTAS_PERMITIDAS:
        corpo = b'{"sucesso":false,"erro":"Acesso nao permitido."}'
        start_response(
            "404 Not Found",
            [
                ("Content-Type", "application/json; charset=utf-8"),
                ("Content-Length", str(len(corpo))),
            ],
        )
        return [corpo]

    if metodo != "POST":
        corpo = b'{"sucesso":false,"erro":"Metodo nao permitido."}'
        start_response(
            "405 Method Not Allowed",
            [
                ("Content-Type", "application/json; charset=utf-8"),
                ("Allow", "POST"),
                ("Content-Length", str(len(corpo))),
            ],
        )
        return [corpo]

        # Não confiar em cabeçalhos de encaminhamento enviados pelo cliente.
    for cabecalho in (
        "HTTP_FORWARDED",
        "HTTP_X_FORWARDED_HOST",
        "HTTP_X_FORWARDED_PROTO",
        "HTTP_X_FORWARDED_FOR",
    ):
        environ.pop(cabecalho, None)

    environ["HTTP_HOST"] = "127.0.0.1:8001"

    return django_application(environ, start_response)
