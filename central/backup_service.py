
import hashlib
import json
import logging
import os
import shutil
import sqlite3
import tempfile
import zipfile

from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings


logger = logging.getLogger(__name__)

RETENCAO_DIAS = 90
DESTINO_PRINCIPAL = Path(r"E:\Backup-AMSystems")
DESTINO_ALTERNATIVO = Path(r"C:\Backup-AMSystems")


def _sha256(caminho):
    digest = hashlib.sha256()

    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            digest.update(bloco)

    return digest.hexdigest()


def _escolher_destino():
    for destino in (DESTINO_PRINCIPAL, DESTINO_ALTERNATIVO):
        try:
            destino.mkdir(parents=True, exist_ok=True)

            with tempfile.NamedTemporaryFile(
                dir=destino,
                prefix=".teste_backup_",
                delete=True,
            ):
                pass

            return destino
        except OSError:
            logger.warning("Destino de backup indisponível: %s", destino)

    raise OSError("Nenhum destino de backup está disponível.")


def _registrar_historico(registro):
    destinos = (DESTINO_ALTERNATIVO, DESTINO_PRINCIPAL)
    linha = json.dumps(registro, ensure_ascii=False)

    for destino in destinos:
        try:
            destino.mkdir(parents=True, exist_ok=True)

            with (destino / "historico_backups.jsonl").open(
                "a", encoding="utf-8"
            ) as arquivo:
                arquivo.write(linha + "\n")

            return
        except OSError:
            logger.exception("Não foi possível registrar histórico em %s", destino)

    logger.error("Histórico não gravado: %s", linha)


def _criar_backup_banco(destino_arquivo):
    banco = Path(settings.DATABASES["default"]["NAME"])

    if not banco.is_file():
        raise FileNotFoundError(
            f"Banco SQLite não encontrado: {banco}"
        )

    origem = sqlite3.connect(str(banco), timeout=30)

    try:
        with sqlite3.connect(str(destino_arquivo), timeout=30) as copia:
            origem.backup(copia)

            verificacao = copia.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if verificacao != "ok":
                raise RuntimeError(
                    f"Falha na integridade do backup: {verificacao}"
                )
    finally:
        origem.close()


def _criar_backup_projeto(destino_zip, arquivo_banco):
    raiz = Path(settings.BASE_DIR).resolve()

    excluir_diretorios = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".pytest_cache",
    }

    excluir_arquivos = {
        "db.sqlite3",
        "historico_backups.jsonl",
    }

    with zipfile.ZipFile(
        destino_zip,
        "w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=6,
    ) as arquivo_zip:
        for atual, diretorios, arquivos in os.walk(raiz):
            diretorios[:] = [
                nome for nome in diretorios
                if nome not in excluir_diretorios
                and not nome.startswith(".pytest")
            ]

            pasta = Path(atual)

            for nome in arquivos:
                caminho = pasta / nome

                nome_lower = nome.lower()
                sufixo = caminho.suffix.lower()

                if nome in excluir_arquivos or nome_lower.startswith(".env"):
                    continue

                if sufixo in {
                    ".pyc", ".pyo", ".key", ".pem",
                    ".p12", ".pfx", ".jks", ".keystore"
                }:
                    continue

                if any(
                    termo in nome_lower
                    for termo in (
                        "credentials", "credential",
                        "secret", "service-account"
                    )
                ):
                    continue

                if nome.startswith("db_backup_"):
                    continue

                if "_backup_" in nome.lower():
                    continue

                arquivo_zip.write(
                    caminho,
                    caminho.relative_to(raiz),
                )

        # Inclui no ZIP a cópia consistente do banco SQLite.
        arquivo_zip.write(
            arquivo_banco,
            arcname="backup_dados/banco.sqlite3",
        )

    with zipfile.ZipFile(destino_zip, "r") as arquivo_zip:
        arquivo_danificado = arquivo_zip.testzip()

        if arquivo_danificado:
            raise RuntimeError(
                f"Arquivo ZIP inválido: {arquivo_danificado}"
            )


def executar_backup(tipo="manual"):
    if tipo not in {"manual", "automatico"}:
        raise ValueError("Tipo de backup inválido.")

    inicio = datetime.now().astimezone()
    identificador = inicio.strftime("%Y%m%d_%H%M%S")
    sufixo = "MANUAL" if tipo == "manual" else "AUTO"

    destino = None
    arquivos_criados = []
    registro = {
        "data_inicio": inicio.isoformat(),
        "tipo": tipo,
        "status": "falha",
        "destino": None,
        "arquivos": [],
        "erro": None,
    }

    try:
        destino = _escolher_destino()
        registro["destino"] = str(destino)

        banco = destino / (
            f"central_db_{sufixo}_{identificador}.sqlite3"
        )
        projeto = destino / (
            f"AMSystems_Central_{sufixo}_{identificador}.zip"
        )

        arquivos_criados.append(banco)
        _criar_backup_banco(banco)

        arquivos_criados.append(projeto)
        _criar_backup_projeto(projeto, banco)

        registro["arquivos"] = [
            {
                "nome": arquivo.name,
                "tamanho_bytes": arquivo.stat().st_size,
                "sha256": _sha256(arquivo),
            }
            for arquivo in arquivos_criados
        ]

        registro["status"] = "sucesso"
        registro["data_fim"] = datetime.now().astimezone().isoformat()

    except Exception as erro:
        registro["erro"] = str(erro)
        registro["data_fim"] = datetime.now().astimezone().isoformat()

        for arquivo in arquivos_criados:
            try:
                if arquivo.exists():
                    arquivo.unlink()
            except OSError:
                logger.exception(
                    "Não foi possível remover arquivo incompleto: %s",
                    arquivo,
                )

        raise

    finally:
        _registrar_historico(registro)

    if tipo == "automatico":
        aplicar_retencao()

    return registro


def aplicar_retencao():
    """Remove apenas pares de backups automáticos antigos."""
    limite = datetime.now().astimezone() - timedelta(
        days=RETENCAO_DIAS
    )

    for destino in (DESTINO_PRINCIPAL, DESTINO_ALTERNATIVO):
        if not destino.is_dir():
            continue

        for banco in destino.glob("central_db_AUTO_*.sqlite3"):
            try:
                data = datetime.strptime(
                    banco.stem.removeprefix("central_db_AUTO_"),
                    "%Y%m%d_%H%M%S",
                ).replace(tzinfo=limite.tzinfo)

                if data >= limite:
                    continue

                nome_zip = (
                    "AMSystems_Central_AUTO_"
                    + banco.stem.removeprefix("central_db_AUTO_")
                    + ".zip"
                )
                projeto = destino / nome_zip

                # Exige o par completo antes de excluir qualquer arquivo.
                if not projeto.is_file():
                    logger.warning(
                        "Backup antigo sem ZIP correspondente: %s",
                        banco,
                    )
                    continue

                banco.unlink()
                projeto.unlink()

                logger.info(
                    "Backup automático removido pela retenção: %s",
                    banco.name,
                )

            except (OSError, ValueError):
                logger.exception(
                    "Falha ao aplicar retenção em %s", banco
                )
