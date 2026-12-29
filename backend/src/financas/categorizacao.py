"""Categorização assistida SEM IA externa: regras declarativas + sugestão por histórico + recorrência e anomalia.

Tudo aqui só SUGERE ou aplica regras que o dono cadastrou; nada categoriza sozinho por palpite.
# EVOLUIR(categorizacao, v2): sugestão por similaridade de texto (n-gramas) | gatilho: >1000 lançamentos | aceite: precisão >=90% no conjunto rotulado
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date
from statistics import mean, pstdev

from .contexto import chave_estabelecimento


def criar_regra(conn, padrao: str, categoria_id: int, modo: str = "contem", entidade_id=None, sinal=None, prioridade=100, origem="dono") -> int:
    if modo == "regex":
        re.compile(padrao)  # falha cedo se inválida
    cur = conn.execute("INSERT INTO regra_categoria (padrao, modo, categoria_id, entidade_id, sinal, prioridade, origem) VALUES (?,?,?,?,?,?,?)",
                       (padrao.upper() if modo == "contem" else padrao, modo, categoria_id, entidade_id, sinal, prioridade, origem))
    conn.commit()
    return cur.lastrowid


def _casa(r, desc_norm: str) -> bool:
    return r["padrao"] in desc_norm if r["modo"] == "contem" else re.search(r["padrao"], desc_norm, re.I) is not None


def aplicar_regras(conn, so_sem_categoria: bool = True) -> int:
    regras = conn.execute("SELECT * FROM regra_categoria WHERE ativa=1 ORDER BY prioridade, id").fetchall()
    n = 0
    q = "SELECT t.id, t.valor, t.descricao_norm, k.entidade_id FROM transacao t JOIN conta k ON k.id=t.conta_id"
    if so_sem_categoria:
        q += " WHERE t.categoria_id IS NULL"
    for t in conn.execute(q).fetchall():
        for r in regras:
            if r["entidade_id"] not in (None, t["entidade_id"]):
                continue
            if r["sinal"] == "entrada" and t["valor"] <= 0 or r["sinal"] == "saida" and t["valor"] >= 0:
                continue
            if _casa(r, t["descricao_norm"]):
                conn.execute("UPDATE transacao SET categoria_id=? WHERE id=?", (r["categoria_id"], t["id"]))
                n += 1
                break
    conn.commit()
    return n


def sugerir_por_historico(conn, minimo: int = 2) -> list[dict]:
    """Para cada estabelecimento sem categoria cujo 'irmão' já categorizado tem categoria dominante, sugere essa categoria."""
    conhecidos: dict[str, Counter] = defaultdict(Counter)
    for t in conn.execute("SELECT descricao_norm, categoria_id FROM transacao WHERE categoria_id IS NOT NULL"):
        conhecidos[chave_estabelecimento(t["descricao_norm"])][t["categoria_id"]] += 1
    pend: dict[str, list[int]] = defaultdict(list)
    for t in conn.execute("SELECT id, descricao_norm FROM transacao WHERE categoria_id IS NULL"):
        pend[chave_estabelecimento(t["descricao_norm"])].append(t["id"])
    out = []
    for k, ids in pend.items():
        c = conhecidos.get(k)
        if not c:
            continue
        cat, n = c.most_common(1)[0]
        if n >= minimo and n / sum(c.values()) >= 0.8:
            out.append({"estabelecimento": k, "categoria_id": cat, "confianca": round(n / sum(c.values()), 2), "transacoes": ids})
    return out


def aplicar_sugestoes(conn, sugestoes: list[dict]) -> int:
    n = 0
    for s in sugestoes:
        for tid in s["transacoes"]:
            n += conn.execute("UPDATE transacao SET categoria_id=? WHERE id=? AND categoria_id IS NULL", (s["categoria_id"], tid)).rowcount
    conn.commit()
    return n


def detectar_recorrencias(conn, entidade_id: int, minimo_ocorrencias: int = 3) -> list[dict]:
    """Mesmo estabelecimento, valor parecido (±15%) e intervalo ~mensal (25–35 dias) => candidato a recorrência (sugestão)."""
    grupos: dict[str, list] = defaultdict(list)
    for t in conn.execute("SELECT t.data, t.valor, t.descricao_norm FROM transacao t JOIN conta k ON k.id=t.conta_id "
                          "WHERE k.entidade_id=? AND t.transferencia_propria=0 ORDER BY t.data", (entidade_id,)):
        grupos[(chave_estabelecimento(t["descricao_norm"]), t["valor"] > 0)].append(t)
    out = []
    for (chave, entrada), ts in grupos.items():
        if len(ts) < minimo_ocorrencias:
            continue
        valores = [abs(t["valor"]) for t in ts]
        m = mean(valores)
        if any(abs(v - m) > 0.15 * m for v in valores):
            continue
        datas = [date.fromisoformat(t["data"]) for t in ts]
        gaps = [(b - a).days for a, b in zip(datas, datas[1:])]
        if gaps and all(25 <= g <= 35 for g in gaps):
            out.append({"estabelecimento": chave, "direcao": "receber" if entrada else "pagar", "valor_medio": round(m), "ocorrencias": len(ts),
                        "ultima": datas[-1].isoformat(), "dia_tipico": round(mean(d.day for d in datas))})
    return out


def detectar_anomalias(conn, entidade_id: int, z: float = 3.0, minimo: int = 6) -> list[dict]:
    """Saída muito acima do habitual do próprio estabelecimento (média + z·desvio) — só sinaliza."""
    grupos: dict[str, list] = defaultdict(list)
    for t in conn.execute("SELECT t.id, t.data, t.valor, t.descricao_norm FROM transacao t JOIN conta k ON k.id=t.conta_id "
                          "WHERE k.entidade_id=? AND t.valor<0 AND t.transferencia_propria=0", (entidade_id,)):
        grupos[chave_estabelecimento(t["descricao_norm"])].append(t)
    out = []
    for chave, ts in grupos.items():
        if len(ts) < minimo:
            continue
        v = [-t["valor"] for t in ts]
        for i, t in enumerate(ts):
            resto = v[:i] + v[i + 1:]  # compara com o RESTO (evita que o próprio outlier infle o desvio e se esconda)
            m, d = mean(resto), max(pstdev(resto), 0.05 * mean(resto))
            if v[i] > m + z * d:
                out.append({"transacao_id": t["id"], "data": t["data"], "estabelecimento": chave, "valor": v[i], "media": round(m)})
    return out
