import zipfile
from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import F
from clientes.models import Cliente

from contratos.models import Contrato
from licencas.models import Licenca
from .models import (
    Implantacao,
    ArquivoImplantacao,
    Reinstalacao,
)

from django.contrib.auth import get_user_model

from .models import AcessoImplantacao


def arquivo_zip_valido(arquivo, arquivos_obrigatorios):
    try:
        arquivo.seek(0)

        with zipfile.ZipFile(arquivo) as pacote:
            nomes = pacote.namelist()

            valido = all(
                nome in nomes
                for nome in arquivos_obrigatorios
            )

            return valido and pacote.testzip() is None

    except (zipfile.BadZipFile, OSError):
        return False

    finally:
        arquivo.seek(0)

def arquivo_assinatura_valida(arquivo, extensao):
    assinaturas = {
        ".pdf": lambda conteudo: conteudo.startswith(b"%PDF-"),
        ".jpg": lambda conteudo: (
            conteudo.startswith(b"\xff\xd8\xff")
        ),
        ".jpeg": lambda conteudo: (
            conteudo.startswith(b"\xff\xd8\xff")
        ),
        ".png": lambda conteudo: (
            conteudo.startswith(b"\x89PNG\r\n\x1a\n")
        ),
        ".webp": lambda conteudo: (
            conteudo.startswith(b"RIFF")
            and conteudo[8:12] == b"WEBP"
        ),
    }

    verificacao = assinaturas.get(extensao)

    if verificacao is None:
        return None

    arquivo.seek(0)
    conteudo = arquivo.read(12)
    arquivo.seek(0)

    return verificacao(conteudo)

def arquivo_office_valido(arquivo, extensao):
    assinatura_ole = bytes.fromhex(
        "D0 CF 11 E0 A1 B1 1A E1"
    )

    if extensao in {".doc", ".xls"}:
        arquivo.seek(0)
        assinatura = arquivo.read(8)
        arquivo.seek(0)

        return assinatura == assinatura_ole

    if extensao == ".docx":
        return arquivo_zip_valido(
            arquivo,
            [
                "[Content_Types].xml",
                "word/document.xml",
            ],
        )

    if extensao == ".xlsx":
        return arquivo_zip_valido(
            arquivo,
            [
                "[Content_Types].xml",
                "xl/workbook.xml",
            ],
        )

    return None




class ImplantacaoForm(forms.ModelForm):

    class Meta:
        model = Implantacao

        fields = [
            "cliente",
            "contrato",
            "licenca",
            "administrador_nome",
            "administrador_email",
            "administrador_telefone",
            "identidade_visual",
            "observacoes",
        ]

        labels = {
            "cliente": "Clínica / Cliente",
            "contrato": "Contrato (opcional)",
            "licenca": "Licença comercial (opcional)",
            "administrador_nome": "Nome do administrador",
            "administrador_email": "E-mail do administrador",
            "administrador_telefone": "Telefone do administrador",
            "identidade_visual": "Situação da identidade visual",
            "observacoes": "Observações",
        }

        widgets = {
            "cliente": forms.Select(
                attrs={"class": "form-select"}
            ),
            "contrato": forms.Select(
                attrs={"class": "form-select"}
            ),
            "licenca": forms.Select(
                attrs={"class": "form-select"}
            ),
            "administrador_nome": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "administrador_email": forms.EmailInput(
                attrs={"class": "form-control"}
            ),
            "administrador_telefone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "(16) 99999-9999",
                    "maxlength": "15",
                    "inputmode": "tel",
                    "autocomplete": "tel",
                }
            ),
            "identidade_visual": forms.Select(
                attrs={"class": "form-select"}
            ),
            "observacoes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                }
            ),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["cliente"].queryset = (
            Cliente.objects.filter(ativo=True)
            .order_by("nome_razao_social")
        )

        self.fields["cliente"].empty_label = (
            "Selecione a clínica"
        )

        self.fields["contrato"].queryset = (
            Contrato.objects.filter(
                status=Contrato.Status.ATIVO,
                implantacao__isnull=True,
            )
            .select_related("cliente", "plano")
            .order_by("-criado_em")
        )

        self.fields["contrato"].required = False
        self.fields["contrato"].empty_label = (
            "Nenhum contrato associado"
        )

        self.fields["licenca"].queryset = (
            Licenca.objects.filter(
                tipo=Licenca.Tipo.COMERCIAL,
                contrato__isnull=False,
                cliente_id=F("contrato__cliente_id"),
            )
            .select_related("cliente", "plano", "contrato")
            .order_by("-criado_em")
        )

        self.fields["licenca"].required = False
        self.fields["licenca"].empty_label = (
            "Nenhuma licença associada"
        )

        # Contrato e licença são exclusivos do Superusuário.
        # A remoção dos campos também impede que valores
        # enviados manualmente por POST sejam processados.

        if not usuario or not usuario.is_superuser:
            self.fields.pop("contrato")
            self.fields.pop("licenca")





class ContatoImplantacaoForm(forms.ModelForm):

    class Meta:
        from .models import ContatoImplantacao

        model = ContatoImplantacao

        fields = [
            "canal",
            "assunto",
            "descricao",
            "realizado_em",
            "proximo_retorno",
        ]

        labels = {
            "canal": "Canal de contato",
            "assunto": "Assunto",
            "descricao": "Descrição do contato",
            "realizado_em": "Data e hora do contato",
            "proximo_retorno": "Próximo retorno",
        }

        widgets = {
            "canal": forms.Select(
                attrs={"class": "form-select"}
            ),
            "assunto": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "descricao": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                }
            ),
            "realizado_em": forms.DateTimeInput(
                attrs={
                    "class": "form-control",
                    "type": "datetime-local",
                },
                format="%Y-%m-%dT%H:%M",
            ),
            "proximo_retorno": forms.DateTimeInput(
                attrs={
                    "class": "form-control",
                    "type": "datetime-local",
                },
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["proximo_retorno"].required = False

class ArquivoImplantacaoForm(forms.ModelForm):

    class Meta:
        model = ArquivoImplantacao

        fields = [
            "categoria",
            "arquivo",
            "descricao",
            "reinstalacao",
        ]

        labels = {
            "categoria": "Categoria do documento",
            "arquivo": "Selecionar arquivo",
            "descricao": "Descrição",
            "reinstalacao": "Vincular à reinstalação",
        }

        widgets = {
            "categoria": forms.Select(
                attrs={"class": "form-select"}
            ),
            "arquivo": forms.ClearableFileInput(
                attrs={"class": "form-control"}
            ),
            "descricao": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": 250,
                }
            ),
            "reinstalacao": forms.Select(
                attrs={"class": "form-select"}
            ),
        }

    def __init__(self, *args, implantacao=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["reinstalacao"].required = False

        self.fields["reinstalacao"].queryset = (
            Reinstalacao.objects.filter(
                implantacao=implantacao
            ).order_by("-criado_em")
            if implantacao
            else Reinstalacao.objects.none()
        )

        self.fields["reinstalacao"].empty_label = (
            "Documento da implantação inicial"
        )

        if implantacao:
            self.instance.implantacao = implantacao

    
    def clean_arquivo(self):
        arquivo = self.cleaned_data.get("arquivo")

        if not arquivo:
            return arquivo

        tamanho_maximo = 10 * 1024 * 1024

        if arquivo.size > tamanho_maximo:
            raise ValidationError(
                "O arquivo não pode ultrapassar 10 MB."
            )

        extensoes_permitidas = {
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
            ".pdf",
            ".doc",
            ".docx",
            ".xls",
            ".xlsx",
        }

        extensao = Path(arquivo.name).suffix.lower()

        if extensao not in extensoes_permitidas:
            raise ValidationError(
                "Formato não permitido. "
                "Envie JPG, PNG, WEBP, PDF, DOC, DOCX, XLS ou XLSX."
            )

        if extensao in {
            ".jpg", ".jpeg", ".png", ".webp", ".pdf"
        }:
            valido = arquivo_assinatura_valida(
                arquivo,
                extensao,
            )

        else:
            valido = arquivo_office_valido(
                arquivo,
                extensao,
            )

        if not valido:
            raise ValidationError(
                "O conteúdo do arquivo não corresponde "
                "a um formato válido para a extensão informada."
            )

        return arquivo


class ReinstalacaoForm(forms.ModelForm):

    class Meta:
        model = Reinstalacao

        fields = [
            "motivo",
            "descricao_problema",
            "responsavel",
        ]

        labels = {
            "motivo": "Motivo da reinstalação",
            "descricao_problema": "Descrição do problema",
            "responsavel": "Responsável",
        }

        widgets = {
            "motivo": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": 200,
                    "placeholder": "Informe o motivo da reinstalação",
                }
            ),
            "descricao_problema": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Descreva detalhadamente o problema",
                }
            ),
            "responsavel": forms.Select(
                attrs={"class": "form-select"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["responsavel"].required = False
        self.fields["responsavel"].empty_label = (
            "Selecione o responsável (opcional)"
        )

class AcompanhamentoReinstalacaoForm(forms.ModelForm):

    class Meta:
        model = Reinstalacao

        fields = [
            "status",
            "providencias_adotadas",
            "responsavel",
        ]

        labels = {
            "status": "Status da reinstalação",
            "providencias_adotadas": "Providências adotadas",
            "responsavel": "Responsável",
        }

        widgets = {
            "status": forms.Select(
                attrs={"class": "form-select"}
            ),
            "providencias_adotadas": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": "Descreva as providências realizadas",
                }
            ),
            "responsavel": forms.Select(
                attrs={"class": "form-select"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["responsavel"].required = False
        self.fields["responsavel"].empty_label = (
            "Selecione o responsável (opcional)"
        )


class ResponsavelImplantacaoForm(forms.ModelForm):

    class Meta:
        model = Implantacao

        fields = [
            "responsavel_implantacao",
        ]

        labels = {
            "responsavel_implantacao": "Responsável pela implantação",
        }

        widgets = {
            "responsavel_implantacao": forms.Select(
                attrs={"class": "form-select"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        Usuario = get_user_model()

        # Somente funcionários com acesso ativo podem ser atribuídos.
        usuarios_ids = list(
            AcessoImplantacao.objects.filter(
                ativo=True
            ).values_list(
                "usuario_id",
                flat=True,
            )
        )

        # Preserva o responsável atual, caso seu acesso tenha sido desativado.
        responsavel_atual = self.instance.responsavel_implantacao_id

        if responsavel_atual and responsavel_atual not in usuarios_ids:
            usuarios_ids.append(responsavel_atual)

        self.fields["responsavel_implantacao"].queryset = (
            Usuario.objects.filter(
                pk__in=usuarios_ids
            ).order_by(
                "first_name",
                "username",
            )
        )

        self.fields["responsavel_implantacao"].required = False

        self.fields["responsavel_implantacao"].empty_label = (
            "Selecione um funcionário"
        )

