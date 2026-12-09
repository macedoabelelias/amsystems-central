
"""
Django settings for central project.

ConfiguraÃ§Ã£o preparada para desenvolvimento e futura produÃ§Ã£o
com domÃ­nio central.amsystems.com.br e Cloudflare Tunnel.
"""

from pathlib import Path
import os


# ============================================================
# DIRETÃ“RIO DO PROJETO
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ============================================================
# CARREGAMENTO DO ARQUIVO .env
# ============================================================

arquivo_env = BASE_DIR / ".env"

if arquivo_env.is_file():
    for linha in arquivo_env.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()

        if linha and not linha.startswith("#") and "=" in linha:
            nome, valor = linha.split("=", 1)
            nome = nome.strip()
            valor = valor.strip()

            if nome and nome not in os.environ:
                os.environ[nome] = valor


# ============================================================
# FUNÃ‡Ã•ES AUXILIARES DE CONFIGURAÃ‡ÃƒO
# ============================================================

def env_bool(nome, padrao=False):
    """LÃª uma variÃ¡vel booleana do ambiente."""
    valor = os.environ.get(nome)

    if valor is None:
        return padrao

    return valor.strip().lower() in ("1", "true", "yes", "sim", "on")


def env_list(nome, padrao=None):
    """LÃª uma lista separada por vÃ­rgulas."""
    valor = os.environ.get(nome, "")

    if not valor.strip():
        return list(padrao or [])

    return [
        item.strip()
        for item in valor.split(",")
        if item.strip()
    ]


# ============================================================
# CHAVE SECRETA DO DJANGO
# ============================================================

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")

if not SECRET_KEY:
    raise RuntimeError(
        "DJANGO_SECRET_KEY nÃ£o foi configurada. "
        "Verifique o arquivo .env."
    )


# ============================================================
# CONFIGURAÃ‡Ã•ES GERAIS
# ============================================================

# PadrÃ£o preservado para nÃ£o interromper o desenvolvimento atual.
# Na produÃ§Ã£o, configurar DJANGO_DEBUG=False no arquivo .env.

DEBUG = env_bool("DJANGO_DEBUG", True)


# ============================================================
# HOSTS AUTORIZADOS
# ============================================================

ALLOWED_HOSTS = [
    "127.0.0.1",
    "localhost",
    "192.168.0.2",
    "192.168.0.8",
    "192.168.0.10",
    "central.amsystems.com.br",
]

ALLOWED_HOSTS += env_list("DJANGO_ALLOWED_HOSTS")

# Remove duplicados preservando a ordem.
ALLOWED_HOSTS = list(dict.fromkeys(ALLOWED_HOSTS))


# ============================================================
# ORIGENS CONFIÃVEIS PARA CSRF
# ============================================================

CSRF_TRUSTED_ORIGINS = [
    "https://central.amsystems.com.br",
    "https://192.168.0.10",
]

CSRF_TRUSTED_ORIGINS += env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(CSRF_TRUSTED_ORIGINS))


# ============================================================
# PROXY REVERSO / CLOUDFLARE TUNNEL
# ============================================================

# O servidor de aplicaÃ§Ã£o deverÃ¡ aceitar conexÃµes somente do
# prÃ³prio computador, com o cloudflared atuando como intermediÃ¡rio.

SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)


# ============================================================
# SEGURANÃ‡A HTTPS
# ============================================================
SECURE_SSL_REDIRECT = False

SESSION_COOKIE_SECURE = not DEBUG

CSRF_COOKIE_SECURE = not DEBUG

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_REFERRER_POLICY = "same-origin"

X_FRAME_OPTIONS = "DENY"

# HSTS permanece desativado inicialmente.
# SÃ³ deverÃ¡ ser ativado apÃ³s validar integralmente o HTTPS.

SECURE_HSTS_SECONDS = 0

SECURE_HSTS_INCLUDE_SUBDOMAINS = False

SECURE_HSTS_PRELOAD = False


# ============================================================
# APLICAÃ‡Ã•ES
# ============================================================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "clientes",
    "planos",
    "contratos",
    "licencas",
    "ativacoes",
    "financeiro",
    "backups.apps.BackupsConfig",
    "avaliacoes.apps.AvaliacoesConfig",
    "implantacoes",
]


# ============================================================
# MIDDLEWARE
# ============================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "central.middleware.ProtecaoAdministrativaMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# ============================================================
# CONFIGURAÃ‡Ã•ES PRINCIPAIS
# ============================================================

ROOT_URLCONF = "central.urls"

WSGI_APPLICATION = "central.wsgi.application"


# ============================================================
# TEMPLATES
# ============================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# ============================================================
# BANCO DE DADOS
# ============================================================

# Preservado exatamente como na configuraÃ§Ã£o original.

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}


# ============================================================
# VALIDAÃ‡ÃƒO DE SENHAS
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# ============================================================
# INTERNACIONALIZAÃ‡ÃƒO
# ============================================================

LANGUAGE_CODE = "en-us"

TIME_ZONE = "America/Sao_Paulo"

USE_I18N = True

USE_TZ = True


# ============================================================
# ARQUIVOS ESTÃTICOS
# ============================================================

STATIC_URL = "/static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

# DiretÃ³rio de destino para collectstatic em produÃ§Ã£o.
# NÃ£o executar collectstatic durante esta etapa de inspeÃ§Ã£o.

STATIC_ROOT = BASE_DIR / "staticfiles"


# ============================================================
# ARMAZENAMENTO PRIVADO DE DOCUMENTOS
# ============================================================

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
        "OPTIONS": {
            "location": BASE_DIR / "arquivos_privados",
        },
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}


# ============================================================
# CONFIGURAÃ‡ÃƒO DE E-MAIL
# ============================================================

EMAIL_HOST_USER = os.environ.get("AM_EMAIL_HOST_USER", "")

EMAIL_HOST_PASSWORD = os.environ.get("AM_EMAIL_HOST_PASSWORD", "")

if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

    EMAIL_HOST = "smtp.gmail.com"

    EMAIL_PORT = 587

    EMAIL_USE_TLS = True

    EMAIL_USE_SSL = False

    EMAIL_TIMEOUT = 20

    DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

    DEFAULT_FROM_EMAIL = "webmaster@localhost"


# ============================================================
# AUTENTICAÃ‡ÃƒO
# ============================================================

LOGIN_URL = "/accounts/login/"

LOGIN_REDIRECT_URL = "/"

LOGOUT_REDIRECT_URL = "/accounts/login/"


# Encerrar a sessÃ£o quando o navegador for fechado.

SESSION_EXPIRE_AT_BROWSER_CLOSE = True


# ============================================================
# IDENTIFICADOR PADRÃƒO DOS MODELOS
# ============================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

