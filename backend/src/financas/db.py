"""Acesso ao SQLite (WAL, chaves estrangeiras) e migrações simples por versão.

# EVOLUIR(mcp, v2): migrar para Alembic quando o esquema passar a mudar com frequência.
# EVOLUIR(carga, v2): cifra do arquivo (SQLCipher) é opcional; v1 conta com BitLocker + backup cifrado.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from importlib import resources
from pathlib import Path

MIGRACOES = {1: "schema_v1.sql", 2: "schema_v2.sql", 3: "schema_v3.sql"}


def pasta_dados() -> Path:
    p = Path(os.environ.get("FINANCAS_DADOS", Path.cwd() / "dados"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def caminho_db() -> Path:
    return Path(os.environ.get("FINANCAS_DB", pasta_dados() / "financas.db"))


def conectar(caminho: str | Path | None = None, somente_leitura: bool = False) -> sqlite3.Connection:
    caminho = str(caminho or caminho_db())
    if somente_leitura:
        conn = sqlite3.connect(f"file:{Path(caminho).as_posix()}?mode=ro", uri=True)
    else:
        conn = sqlite3.connect(caminho)
        conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def versao(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def migrar(conn: sqlite3.Connection) -> int:
    atual = versao(conn)
    for v in sorted(MIGRACOES):
        if v > atual:
            sql = resources.files("financas").joinpath(MIGRACOES[v]).read_text(encoding="utf-8")
            conn.executescript(sql)
            conn.execute(f"PRAGMA user_version={v}")
            conn.commit()
    return versao(conn)


def agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def auditar(conn: sqlite3.Connection, ator: str, acao: str, detalhe: str = "") -> None:
    """Registra ator, ação e contagens/ids. Nunca passe valores, descrições ou números de conta aqui."""
    conn.execute("INSERT INTO auditoria (ts, ator, acao, detalhe) VALUES (?,?,?,?)", (agora(), ator, acao, detalhe))


def cfg_get(conn: sqlite3.Connection, chave: str, padrao: str | None = None) -> str | None:
    r = conn.execute("SELECT valor FROM config WHERE chave=?", (chave,)).fetchone()
    return r["valor"] if r else padrao


def cfg_set(conn: sqlite3.Connection, chave: str, valor: str) -> None:
    conn.execute("INSERT INTO config (chave, valor) VALUES (?,?) ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor", (chave, valor))


def backup(conn: sqlite3.Connection, destino: Path) -> Path:
    """Cópia consistente do banco (API de backup do SQLite) antes de operações de risco."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    dst = sqlite3.connect(str(destino))
    try:
        conn.backup(dst)
    finally:
        dst.close()
    return destino
