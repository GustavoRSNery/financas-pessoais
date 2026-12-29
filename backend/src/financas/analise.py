"""Análise de gastos e recebimentos (fase 2). Relatórios que SEMPRE fecham com o extrato: total do relatório = soma dos lançamentos."""
from __future__ import annotations

from collections import defaultdict
from datetime import date


def _base(conn, entidade_id, de, ate):
    return conn.execute(
        "SELECT t.data, t.valor, t.descricao_norm, COALESCE(c.nome,'SEM CATEGORIA') cat, COALESCE(c.tipo,'indefinida') tipo "
        "FROM transacao t JOIN conta k ON k.id=t.conta_id LEFT JOIN categoria c ON c.id=t.categoria_id "
        "WHERE k.entidade_id=? AND t.data BETWEEN ? AND ? AND t.transferencia_propria=0", (entidade_id, de.isoformat(), ate.isoformat())).fetchall()


def gastos_por_categoria(conn, entidade_id: int, de: date, ate: date) -> dict:
    por: dict[str, int] = defaultdict(int)
    total = 0
    for t in _base(conn, entidade_id, de, ate):
        if t["valor"] < 0:
            por[t["cat"]] += -t["valor"]
            total += -t["valor"]
    return {"total": total, "categorias": [{"categoria": k, "total": v, "pct": round(100 * v / total, 1) if total else 0} for k, v in sorted(por.items(), key=lambda kv: -kv[1])]}


def recebimentos(conn, entidade_id: int, de: date, ate: date) -> dict:
    por: dict[str, int] = defaultdict(int)
    total = 0
    for t in _base(conn, entidade_id, de, ate):
        if t["valor"] > 0:
            por[t["cat"]] += t["valor"]
            total += t["valor"]
    return {"total": total, "fontes": [{"fonte": k, "total": v} for k, v in sorted(por.items(), key=lambda kv: -kv[1])]}


def serie_mensal(conn, entidade_id: int, de: date, ate: date) -> list[dict]:
    m: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for t in _base(conn, entidade_id, de, ate):
        m[t["data"][:7]][0 if t["valor"] > 0 else 1] += abs(t["valor"])
    return [{"mes": k, "entradas": v[0], "saidas": v[1], "saldo": v[0] - v[1], "poupanca_pct": round(100 * (v[0] - v[1]) / v[0], 1) if v[0] else None} for k, v in sorted(m.items())]


def top_estabelecimentos(conn, entidade_id: int, de: date, ate: date, n: int = 10) -> list[dict]:
    from .contexto import chave_estabelecimento
    por: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for t in _base(conn, entidade_id, de, ate):
        if t["valor"] < 0:
            e = por[chave_estabelecimento(t["descricao_norm"])]
            e[0] += -t["valor"]
            e[1] += 1
    return [{"estabelecimento": k, "total": v[0], "ocorrencias": v[1]} for k, v in sorted(por.items(), key=lambda kv: -kv[1][0])[:n]]


def comparar_meses(conn, entidade_id: int, mes_a: str, mes_b: str) -> list[dict]:
    """Variação de gasto por categoria entre dois meses (AAAA-MM)."""
    def mes(m):
        ano, mm = map(int, m.split("-"))
        fim = date(ano + (mm == 12), mm % 12 + 1, 1)
        return gastos_por_categoria(conn, entidade_id, date(ano, mm, 1), date.fromordinal(fim.toordinal() - 1))
    a, b = mes(mes_a), mes(mes_b)
    da, db_ = {c["categoria"]: c["total"] for c in a["categorias"]}, {c["categoria"]: c["total"] for c in b["categorias"]}
    return sorted(({"categoria": k, mes_a: da.get(k, 0), mes_b: db_.get(k, 0), "variacao": db_.get(k, 0) - da.get(k, 0)} for k in set(da) | set(db_)), key=lambda x: -abs(x["variacao"]))
