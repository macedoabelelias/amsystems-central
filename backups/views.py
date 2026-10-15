
import json
import logging
import tempfile
import zipfile
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from backups.services.backup_service import executar_backup


logger = logging.getLogger(__name__)

DESTINOS_BACKUP = (
    Path(r"C:\Backup-AMSystems"),
    Path(r"E:\Backup-AMSystems"),
)


def _ler_historico_backups():
    registros = []
    identificadores = set()

    for destino in DESTINOS_BACKUP:
        caminho = destino / "historico_backups.jsonl"

        if not caminho.is_file():
            continue

        try:
            with caminho.open("r", encoding="utf-8") as arquivo:
                for numero_linha, linha in enumerate(arquivo, start=1):
                    if not linha.strip():
                        continue

                    try:
                        registro = json.loads(linha)

                        if not isinstance(registro, dict):
                            continue

                        arquivos = registro.get("arquivos", [])

                        if not isinstance(arquivos, list):
                            arquivos = []

                        chave = (
                            registro.get("data_inicio"),
                            registro.get("tipo"),
                            registro.get("destino"),
                            tuple(
                                item.get("nome", "")
                                for item in arquivos
                                if isinstance(item, dict)
                            ),
                        )

                        if chave in identificadores:
                            continue

                        identificadores.add(chave)
                        registros.append(registro)

                    except (json.JSONDecodeError, TypeError):
                        logger.warning(
                            "Registro inválido no histórico %s, linha %s.",
                            caminho,
                            numero_linha,
                        )

        except OSError:
            logger.exception(
                "Não foi possível ler o histórico em %s.",
                caminho,
            )

    registros.sort(
        key=lambda item: item.get("data_inicio", ""),
        reverse=True,
    )

    return registros



@login_required
def pagina_backups(request):
    historico = _ler_historico_backups()
    backups_disponiveis = listar_backups_disponiveis()

    return render(
        request,
        "backups/index.html",
        {
            "historico": historico,
            "backups_disponiveis": backups_disponiveis,
        },
    )


@login_required
@require_POST
def executar_backup_manual(request):
    try:
        resultado = executar_backup(tipo="manual")

        if resultado.get("status") == "sucesso":
            messages.success(
                request,
                "Backup manual concluído com sucesso.",
            )
        else:
            messages.error(
                request,
                "O backup não foi concluído. Verifique os registros.",
            )

    except Exception:
        logger.exception(
            "Falha ao executar backup manual."
        )

        messages.error(
            request,
            "Não foi possível concluir o backup. "
            "Verifique os registros para identificar a causa.",
        )

    return redirect("backups")


def listar_backups_disponiveis():
    """Lista backups existentes, sem repetir cópias espelhadas."""
    backups = {}
    extensoes_validas = {".zip", ".sqlite3", ".db"}

    for destino in DESTINOS_BACKUP:
        if not destino.is_dir():
            continue

        try:
            for arquivo in destino.iterdir():
                if not arquivo.is_file():
                    continue

                if arquivo.suffix.lower() not in extensoes_validas:
                    continue

                # O nome identifica cópias espelhadas do mesmo backup.
                chave = arquivo.name.lower()

                if chave not in backups:
                    backups[chave] = {
                        "nome": arquivo.name,
                        "caminho": str(arquivo),
                        "data": arquivo.stat().st_mtime,
                        "tamanho": arquivo.stat().st_size,
                        "tipo": (
                            "Sistema completo"
                            if arquivo.suffix.lower() == ".zip"
                            else "Somente banco de dados"
                        ),
                    }

        except OSError:
            logger.exception(
                "Não foi possível listar backups em %s.",
                destino,
            )

    return sorted(
        backups.values(),
        key=lambda item: item["data"],
        reverse=True,
    )



@login_required
@require_POST
def restaurar_backup(request):
    """Valida o backup selecionado sem alterar os dados atuais."""
    import sqlite3
    import zipfile

    if not request.user.is_superuser:
        messages.error(
            request,
            "Somente um superusuário pode solicitar a restauração."
        )
        return redirect("backups")

    nome = request.POST.get("backup", "").strip()

    if not nome or Path(nome).name != nome:
        messages.error(request, "Selecione um backup válido.")
        return redirect("backups")

    candidatos = []

    for destino in DESTINOS_BACKUP:
        arquivo_candidato = destino / nome

        if (
            arquivo_candidato.is_file()
            and arquivo_candidato.suffix.lower() in {".zip", ".sqlite3", ".db"}
        ):
            candidatos.append(arquivo_candidato)

    if not candidatos:
        messages.error(
            request,
            "O arquivo selecionado não foi encontrado nos destinos de backup."
        )
        return redirect("backups")

    arquivo = max(candidatos, key=lambda item: item.stat().st_mtime)

    try:
        if arquivo.suffix.lower() == ".zip":
            with zipfile.ZipFile(arquivo, "r") as pacote:
                danificado = pacote.testzip()

                if danificado:
                    raise ValueError(
                        f"O arquivo ZIP contém dados danificados: {danificado}"
                    )

                banco_interno = "backup_dados/banco.sqlite3"

                if banco_interno not in pacote.namelist():
                    raise ValueError(
                        "O ZIP não contém o banco de dados esperado."
                    )

                with tempfile.TemporaryDirectory() as pasta_temporaria:
                    caminho_temporario = (
                        Path(pasta_temporaria) / "banco.sqlite3"
                    )

                    with pacote.open(banco_interno) as conteudo:
                        caminho_temporario.write_bytes(conteudo.read())

                    conexao = sqlite3.connect(
                        str(caminho_temporario),
                        timeout=30,
                    )

                    try:
                        resultado = conexao.execute(
                            "PRAGMA integrity_check"
                        ).fetchone()[0]
                    finally:
                        conexao.close()

                    if resultado != "ok":
                        raise ValueError(
                            "O banco de dados dentro do ZIP é inválido."
                        )

        else:
            conexao = sqlite3.connect(str(arquivo), timeout=30)

            try:
                resultado = conexao.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0]
            finally:
                conexao.close()

            if resultado != "ok":
                raise ValueError("O banco de dados é inválido.")

        messages.success(
            request,
            f"Backup validado com sucesso: {arquivo.name}. "
            "Nenhum dado foi alterado. A restauração efetiva ainda "
            "precisa ser preparada com o sistema parado."
        )

    except (OSError, ValueError, sqlite3.Error, zipfile.BadZipFile) as erro:
        logger.exception("Falha ao validar o backup selecionado.")
        messages.error(
            request,
            f"Não foi possível validar o backup: {erro}"
        )

    return redirect("backups")
