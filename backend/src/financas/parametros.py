"""Parâmetros fiscais versionados e editáveis, sempre com fonte, vigência e selo de estimativa.

Valor que ainda não é norma (CBS 2027, teto do INSS 2027, IRPF 2027...) entra com ``estimativa=1`` e a UI/relatórios mostram o selo.
Nada aqui inventa número: o dono (ou a IA via proposta aprovada) informa e cita a fonte.
# EVOLUIR(valores, v2): tabela IRPF anual 2027 | gatilho: norma publicada | aceite: caso oficial no teste e selo de estimativa removido
"""
from __future__ import annotations

from datetime import date

from .db import agora


def definir(conn, chave: str, valor: str, vigencia_inicio: date, fonte: str | None = None, estimativa: bool = True, vigencia_fim: date | None = None) -> None:
    if not fonte and not estimativa:
        raise ValueError("parâmetro confirmado exige fonte")
    conn.execute(
        "INSERT INTO parametro_fiscal (chave, valor, vigencia_inicio, vigencia_fim, fonte, estimativa, atualizado_em) VALUES (?,?,?,?,?,?,?) "
        "ON CONFLICT(chave, vigencia_inicio) DO UPDATE SET valor=excluded.valor, vigencia_fim=excluded.vigencia_fim, fonte=excluded.fonte, estimativa=excluded.estimativa, atualizado_em=excluded.atualizado_em",
        (chave, valor, vigencia_inicio.isoformat(), vigencia_fim.isoformat() if vigencia_fim else None, fonte, int(estimativa), agora()))
    conn.commit()


def obter(conn, chave: str, em: date) -> dict | None:
    r = conn.execute("SELECT * FROM parametro_fiscal WHERE chave=? AND vigencia_inicio<=? AND (vigencia_fim IS NULL OR vigencia_fim>=?) ORDER BY vigencia_inicio DESC LIMIT 1",
                     (chave, em.isoformat(), em.isoformat())).fetchone()
    return dict(r) if r else None


def listar(conn) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM parametro_fiscal ORDER BY chave, vigencia_inicio")]


# Parâmetros de 2027 que a pesquisa marcou como NÃO confirmados: nascem vazios (sem número inventado) para o dono preencher com a fonte.
PENDENTES_2027 = ["cbs_aliquota_referencia", "teto_inss", "irpf_tabela_anual", "cronograma_cjf", "pontos_facultativos", "calendario_febraban"]


def pendentes(conn, em: date) -> list[str]:
    return [c for c in PENDENTES_2027 if obter(conn, c, em) is None]
