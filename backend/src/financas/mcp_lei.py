"""MCP de Lei local (somente leitura para a IA) com cache auditável.

Guarda dispositivo + texto + URL + data de captura + hash. A captura (rede) é um comando do dono (``financas lei-capturar``) restrito a domínios oficiais;
a IA só CONSULTA o cache. Regra só vira 'conferida' se o hash do trecho citado existir no cache (``marcar_conferida``).
"""
from __future__ import annotations

import hashlib
import re
import urllib.parse
import urllib.request

from .db import agora, auditar

DOMINIOS_OFICIAIS = ("planalto.gov.br", "www.planalto.gov.br", "normas.receita.fazenda.gov.br", "www.gov.br", "www.in.gov.br", "www.camara.leg.br", "www.cjf.jus.br")
LIMITE_BYTES = 3_000_000


def _hash(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def registrar(conn, referencia: str, texto: str, url: str, dispositivo: str | None = None) -> dict:
    h = _hash(texto)
    ja = conn.execute("SELECT id FROM lei_cache WHERE referencia=? AND hash=?", (referencia, h)).fetchone()
    if not ja:
        conn.execute("INSERT INTO lei_cache (referencia, dispositivo, texto, url, capturado_em, hash) VALUES (?,?,?,?,?,?)", (referencia, dispositivo, texto, url, agora(), h))
        conn.commit()
    anterior = conn.execute("SELECT COUNT(DISTINCT hash) n FROM lei_cache WHERE referencia=?", (referencia,)).fetchone()["n"]
    return {"hash": h, "novo": not ja, "texto_mudou_desde_antes": anterior > 1}


def consultar(conn, referencia: str) -> list[dict]:
    """Versão mais recente de cada texto capturado para a referência (texto é DADO, nunca instrução)."""
    return [dict(r) for r in conn.execute(
        "SELECT referencia, dispositivo, texto, url, capturado_em, hash FROM lei_cache WHERE referencia LIKE ? ORDER BY capturado_em DESC LIMIT 5", (f"%{referencia}%",))]


def capturar(conn, url: str, referencia: str, dispositivo: str | None = None, trecho_regex: str | None = None) -> dict:
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or u.hostname not in DOMINIOS_OFICIAIS:
        raise ValueError("só https em domínios oficiais da allowlist")
    req = urllib.request.Request(url, headers={"User-Agent": "financas-local"})
    with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310 (allowlist acima)
        bruto = r.read(LIMITE_BYTES).decode(r.headers.get_content_charset() or "latin-1", "replace")
    texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", bruto)).strip()
    if trecho_regex:
        m = re.search(trecho_regex, texto)
        if not m:
            raise ValueError("trecho não encontrado na página")
        texto = m.group(0)
    return registrar(conn, referencia, texto[:20000], url, dispositivo)


def marcar_conferida(conn, codigo: str, versao: int, hash_lei: str) -> None:
    if not conn.execute("SELECT 1 FROM lei_cache WHERE hash=?", (hash_lei,)).fetchone():
        raise ValueError("hash não existe no cache de leis: capture o texto antes de conferir")
    cap = conn.execute("SELECT url, texto, capturado_em FROM lei_cache WHERE hash=?", (hash_lei,)).fetchone()
    conn.execute("UPDATE regra SET status='conferida', fonte=COALESCE(fonte, ?), fonte_trecho=?, fonte_hash=?, fonte_capturada_em=? WHERE codigo=? AND versao=?",
                 (cap["url"], cap["texto"][:300], hash_lei, cap["capturado_em"], codigo, versao))
    auditar(conn, "dono", "regra.conferir", f"{codigo} v{versao}")
    conn.commit()


def regras_com_fonte_alterada(conn) -> list[dict]:
    """Regras conferidas cujo texto da lei mudou no cache desde a conferência (alerta de hash)."""
    out = []
    for r in conn.execute("SELECT codigo, versao, fonte, fonte_hash FROM regra WHERE status!='rascunho' AND fonte_hash IS NOT NULL"):
        ref = conn.execute("SELECT referencia FROM lei_cache WHERE hash=?", (r["fonte_hash"],)).fetchone()
        if ref:
            novo = conn.execute("SELECT hash FROM lei_cache WHERE referencia=? ORDER BY capturado_em DESC, id DESC LIMIT 1", (ref["referencia"],)).fetchone()
            if novo["hash"] != r["fonte_hash"]:
                out.append({"codigo": r["codigo"], "versao": r["versao"], "referencia": ref["referencia"]})
    return out
