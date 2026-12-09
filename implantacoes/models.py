
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from clientes.models import Cliente

from contratos.models import Contrato
from licencas.models import Licenca


def caminho_arquivo_implantacao(instance, filename):
    codigo = (
        instance.implantacao.codigo
        or f"implantacao-{instance.implantacao.pk}"
    )

    if instance.reinstalacao_id:
        return (
            f"implantacoes/{codigo}/reinstalacoes/"
            f"{instance.reinstalacao.pk}/{filename}"
        )

    return f"implantacoes/{codigo}/documentos/{filename}"


class Implantacao(models.Model):

    class Etapa(models.TextChoices):
        AGUARDANDO_INFORMACOES = (
            "AGUARDANDO_INFORMACOES",
            "Aguardando informações da clínica",
        )
        EM_PREPARACAO = "EM_PREPARACAO", "Em preparação"
        IDENTIDADE_VISUAL = "IDENTIDADE_VISUAL", "Identidade visual"
        CONFIGURACAO = "CONFIGURACAO", "Configuração do sistema"
        INSTALACAO_ATIVACAO = (
            "INSTALACAO_ATIVACAO",
            "Instalação e ativação",
        )
        TREINAMENTO = "TREINAMENTO", "Treinamento"
        CONCLUIDA = "CONCLUIDA", "Concluída"
        SUSPENSA = "SUSPENSA", "Suspensa"

    class StatusIdentidadeVisual(models.TextChoices):
        NAO_SOLICITADA = "NAO_SOLICITADA", "Não solicitada"
        SOLICITADA = "SOLICITADA", "Solicitada"
        RECEBIDA = "RECEBIDA", "Recebida"
        EM_CRIACAO = "EM_CRIACAO", "Em criação"
        AGUARDANDO_APROVACAO = (
            "AGUARDANDO_APROVACAO",
            "Aguardando aprovação",
        )
        APROVADA = "APROVADA", "Aprovada"

    codigo = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        blank=True,
        null=True,
    )

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="implantacoes",
        verbose_name="Cliente",
    )

    contrato = models.OneToOneField(
        Contrato,
        on_delete=models.PROTECT,
        related_name="implantacao",
        blank=True,
        null=True,
    )

    licenca = models.ForeignKey(
        Licenca,
        on_delete=models.PROTECT,
        related_name="implantacoes",
        blank=True,
        null=True,
    )

    etapa = models.CharField(
        max_length=30,
        choices=Etapa.choices,
        default=Etapa.AGUARDANDO_INFORMACOES,
    )

    administrador_nome = models.CharField(
        max_length=150,
        blank=True,
    )

    administrador_email = models.EmailField(
        blank=True,
    )

    administrador_telefone = models.CharField(
        max_length=30,
        blank=True,
    )

    identidade_visual = models.CharField(
        max_length=25,
        choices=StatusIdentidadeVisual.choices,
        default=StatusIdentidadeVisual.NAO_SOLICITADA,
    )

    observacoes = models.TextField(
        blank=True,
    )

    data_inicio = models.DateField(
        blank=True,
        null=True,
    )

    data_conclusao = models.DateField(
        blank=True,
        null=True,
    )

    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="implantacoes_criadas",
    )

    atualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="implantacoes_atualizadas",
    )

    responsavel_implantacao = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="implantacoes_responsavel",
        verbose_name="Responsável pela implantação",
    )

    criado_em = models.DateTimeField(
        auto_now_add=True,
    )

    atualizado_em = models.DateTimeField(
        auto_now=True,
    )

    def clean(self):
        super().clean()

        if not self.cliente_id:
            return

        if self.contrato_id:
            if self.contrato.cliente_id != self.cliente_id:
                raise ValidationError({
                    "contrato": (
                        "O contrato selecionado não pertence "
                        "ao cliente informado."
                    )
                })

            if self.contrato.status != Contrato.Status.ATIVO:
                raise ValidationError({
                    "contrato": (
                        "A implantação exige um contrato ativo."
                    )
                })

        if self.licenca_id:
            if self.licenca.cliente_id != self.cliente_id:
                raise ValidationError({
                    "licenca": (
                        "A licença selecionada não pertence "
                        "ao cliente informado."
                    )
                })

            if self.licenca.tipo != Licenca.Tipo.COMERCIAL:
                raise ValidationError({
                    "licenca": (
                        "Somente uma licença comercial poderá "
                        "ser associada à implantação."
                    )
                })

            if (
                self.contrato_id
                and self.licenca.contrato_id != self.contrato_id
            ):
                raise ValidationError({
                    "licenca": (
                        "A licença selecionada não pertence "
                        "ao contrato informado."
                    )
                })

    def save(self, *args, **kwargs):
        novo = self.pk is None

        super().save(*args, **kwargs)

        if novo and not self.codigo:
            self.codigo = f"IMP-{self.pk:06d}"
            super().save(update_fields=["codigo"])

    def __str__(self):
        return f"{self.codigo} - {self.cliente.nome_razao_social}"

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Implantação"
        verbose_name_plural = "Implantações"


class Reinstalacao(models.Model):

    class Status(models.TextChoices):
        ABERTA = "ABERTA", "Aberta"
        EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
        CONCLUIDA = "CONCLUIDA", "Concluída"
        CANCELADA = "CANCELADA", "Cancelada"

    implantacao = models.ForeignKey(
        Implantacao,
        on_delete=models.PROTECT,
        related_name="reinstalacoes",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ABERTA,
    )

    motivo = models.CharField(
        max_length=200,
    )

    descricao_problema = models.TextField()

    providencias_adotadas = models.TextField(
        blank=True,
    )

    data_solicitacao = models.DateTimeField(
        auto_now_add=True,
    )

    data_conclusao = models.DateTimeField(
        blank=True,
        null=True,
    )

    responsavel = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="reinstalacoes_responsavel",
    )

    criado_em = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Reinstalação"
        verbose_name_plural = "Reinstalações"

    def __str__(self):
        return f"Reinstalação #{self.pk} - {self.implantacao.codigo}"


class ContatoImplantacao(models.Model):

    class Canal(models.TextChoices):
        WHATSAPP = "WHATSAPP", "WhatsApp"
        EMAIL = "EMAIL", "E-mail"
        TELEFONE = "TELEFONE", "Telefone"
        REUNIAO = "REUNIAO", "Reunião"
        OUTRO = "OUTRO", "Outro"

    implantacao = models.ForeignKey(
        Implantacao,
        on_delete=models.PROTECT,
        related_name="contatos",
    )

    canal = models.CharField(
        max_length=15,
        choices=Canal.choices,
    )

    assunto = models.CharField(
        max_length=200,
    )

    descricao = models.TextField()

    realizado_em = models.DateTimeField()

    proximo_retorno = models.DateTimeField(
        blank=True,
        null=True,
    )

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="contatos_implantacoes",
    )

    criado_em = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-realizado_em"]
        verbose_name = "Contato da implantação"
        verbose_name_plural = "Contatos da implantação"


class ArquivoImplantacao(models.Model):

    class Categoria(models.TextChoices):
        LOGOTIPO = "LOGOTIPO", "Logotipo"
        FOTO_CLINICA = "FOTO_CLINICA", "Foto da clínica"
        DOCUMENTO = "DOCUMENTO", "Documento"
        COMPROVANTE = "COMPROVANTE", "Comprovante"
        OUTRO = "OUTRO", "Outro"

    implantacao = models.ForeignKey(
        Implantacao,
        on_delete=models.PROTECT,
        related_name="arquivos",
    )

    reinstalacao = models.ForeignKey(
        Reinstalacao,
        on_delete=models.PROTECT,
        blank=True,
        null=True,
        related_name="arquivos",
    )

    categoria = models.CharField(
        max_length=20,
        choices=Categoria.choices,
        default=Categoria.DOCUMENTO,
    )

    arquivo = models.FileField(
        upload_to=caminho_arquivo_implantacao,
    )

    descricao = models.CharField(
        max_length=250,
        blank=True,
    )

    enviado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="arquivos_implantacoes",
    )

    enviado_em = models.DateTimeField(
        auto_now_add=True,
    )

    def clean(self):
        super().clean()

        if (
            self.reinstalacao_id
            and self.reinstalacao.implantacao_id != self.implantacao_id
        ):
            raise ValidationError({
                "reinstalacao": (
                    "A reinstalação deve pertencer à mesma implantação."
                )
            })

    class Meta:
        ordering = ["-enviado_em"]
        verbose_name = "Arquivo da implantação"
        verbose_name_plural = "Arquivos da implantação"


class HistoricoImplantacao(models.Model):

    implantacao = models.ForeignKey(
        Implantacao,
        on_delete=models.PROTECT,
        related_name="historico",
    )

    etapa_anterior = models.CharField(
        max_length=30,
        choices=Implantacao.Etapa.choices,
        blank=True,
    )

    etapa_nova = models.CharField(
        max_length=30,
        choices=Implantacao.Etapa.choices,
        blank=True,
    )

    descricao = models.TextField()

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="historico_implantacoes",
    )

    criado_em = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Histórico da implantação"
        verbose_name_plural = "Históricos da implantação"

# ============================================================
# CONTROLE DE ACESSO À GESTÃO DE IMPLANTAÇÕES
# ============================================================

class AcessoImplantacao(models.Model):
    usuario = models.OneToOneField(
        "auth.User",
        on_delete=models.PROTECT,
        related_name="acesso_implantacoes",
    )
    ativo = models.BooleanField(default=True)
    concedido_por = models.ForeignKey(
        "auth.User",
        on_delete=models.PROTECT,
        related_name="autorizacoes_implantacoes_concedidas",
    )
    concedido_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Acesso à Gestão de Implantações"
        verbose_name_plural = "Acessos à Gestão de Implantações"

    def __str__(self):
        situacao = "Autorizado" if self.ativo else "Revogado"
        return f"{self.usuario.username} - {situacao}"


class HistoricoAcessoImplantacao(models.Model):
    CONCEDIDO = "CONCEDIDO"
    REVOGADO = "REVOGADO"

    ACOES = [
        (CONCEDIDO, "Acesso concedido"),
        (REVOGADO, "Acesso revogado"),
    ]

    usuario = models.ForeignKey(
        "auth.User",
        on_delete=models.PROTECT,
        related_name="historico_acesso_implantacoes",
    )
    acao = models.CharField(max_length=20, choices=ACOES)
    realizado_por = models.ForeignKey(
        "auth.User",
        on_delete=models.PROTECT,
        related_name="alteracoes_acesso_implantacoes",
    )
    realizado_em = models.DateTimeField(auto_now_add=True)
    observacao = models.TextField(blank=True)

    class Meta:
        ordering = ["-realizado_em"]
        verbose_name = "Histórico de acesso à implantação"
        verbose_name_plural = "Histórico de acessos às implantações"

    def __str__(self):
        return f"{self.usuario.username} - {self.get_acao_display()}"


class PerfilFuncionario(models.Model):
    usuario = models.OneToOneField(
        "auth.User",
        on_delete=models.PROTECT,
        related_name="perfil_funcionario",
    )

    cpf = models.CharField(max_length=14, blank=True)
    
    data_nascimento = models.DateField(
    null=True,
    blank=True,
    verbose_name="Data de nascimento",
)
    cep = models.CharField(max_length=9, blank=True)
    endereco = models.CharField(max_length=200, blank=True)
    numero = models.CharField(max_length=20, blank=True)
    complemento = models.CharField(max_length=100, blank=True)
    bairro = models.CharField(max_length=100, blank=True)
    cidade = models.CharField(max_length=100, blank=True)
    estado = models.CharField(max_length=2, blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    whatsapp = models.CharField(max_length=20, blank=True)

    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Perfil do Funcionário"
        verbose_name_plural = "Perfis dos Funcionários"

    def __str__(self):
        return self.usuario.get_full_name() or self.usuario.username
