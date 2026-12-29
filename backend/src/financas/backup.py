"""Backup local com rodízio e verificação; restauração segura.

O backup 3-2-1 completo usa restic (cifrado) sobre a pasta ``backups/``: ver ``comando_restic``. A senha do repositório NUNCA fica em arquivo
do projeto: vem da variável de ambiente RESTIC_PASSWORD_COMMAND/RESTIC_PASSWORD definida pelo sistema, ou do cofre do SO.
"""
from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from . import db


def fazer_backup(conn, pasta: Path, manter: int = 14) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"financas-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
    db.backup(conn, destino)
    verificar(destino)
    antigos = sorted(pasta.glob("financas-*.db"))
    for velho in antigos[:-manter]:
        velho.unlink()
    db.auditar(conn, "sistema", "backup.criar", f"arquivo={destino.name}")
    conn.commit()
    return destino


def verificar(arquivo: Path) -> None:
    c = sqlite3.connect(f"file:{arquivo.as_posix()}?mode=ro", uri=True)
    try:
        r = c.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        c.close()
    if r != "ok":
        raise RuntimeError(f"backup corrompido: {r}")


def restaurar(arquivo: Path, destino: Path) -> Path:
    """Restaura para ``destino``. Antes, guarda o banco atual ao lado (``.antes-restauracao``); nunca sobrescreve sem guardar."""
    verificar(arquivo)
    if destino.exists():
        shutil.copy2(destino, destino.with_suffix(destino.suffix + ".antes-restauracao"))
    for ext in ("-wal", "-shm"):
        p = Path(str(destino) + ext)
        if p.exists():
            p.unlink()
    shutil.copy2(arquivo, destino)
    return destino


def comando_restic(pasta_backups: Path, repositorio: Path) -> list[str]:
    """Comando a ser agendado (Agendador de Tarefas) para o 2º/3º destino. Não executa nada aqui."""
    return ["restic", "-r", str(repositorio), "backup", str(pasta_backups), "--tag", "financas"]
