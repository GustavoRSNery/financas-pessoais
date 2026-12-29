"""Contexto de planejamento para a IA, no nível de detalhe escolhido pelo dono (pergunta P23; padrão N1).

- N0: totais por categoria e mês (nenhum estabelecimento);
- N1: N0 + estabelecimentos AGRUPADOS e com apelido estável (hash local com sal), sem o nome real;
- N2: linhas completas — só se o dono configurar ``nivel_ia = N2`` explicitamente.

Tudo que sai daqui vai para o provedor da IA (nuvem). Por isso valores são arredondados a reais e nada de conta/CPF sai.
# EVOLUIR(mcp, v2): mascaramento configurável por categoria e lista de estabelecimentos que nunca saem.
"""
from __future__ import annotations

import hashlib
import secrets
from collections import defaultdict
from datetime import date, timedelta

from . import caixa
from .db import cfg_get, cfg_set

NIVEIS = ("N0", "N1", "N2")


def nivel(conn) -> str:
    n = (cfg_get(conn, "nivel_ia", "N1") or "N1").upper()
    return n if n in NIVEIS else "N1"


def _sal(conn) -> str:
    s = cfg_get(conn, "sal_apelidos")
    if not s:
        s = secrets.token_hex(8)
        try:
            cfg_set(conn, "sal_apelidos", s)
            conn.commit()
        except Exception:  # conexão somente-leitura: usa um sal efêmero (apelidos mudam entre sessões)
            pass
    return s


def chave_estabelecimento(desc_norm: str) -> str:
    tokens = [t for t in desc_norm.split() if not any(ch.isdigit() for ch in t)]
    return " ".join(tokens[:2]) or desc_norm[:12]


def apelido(conn, desc_norm: str) -> str:
    h = hashlib.sha256((_sal(conn) + chave_estabelecimento(desc_norm)).encode()).hexdigest()[:6]
    return f"E-{h}"


def _reais(c: int) -> int:
    return int(round(c / 100))


def planejamento_contexto(conn, entidade_id: int, hoje: date, meses: int = 6) -> dict:
    nv = nivel(conn)
    ini = (hoje.replace(day=1) - timedelta(days=30 * (meses - 1))).replace(day=1)
    rows = conn.execute(
        "SELECT t.data, t.valor, t.descricao, t.descricao_norm, COALESCE(c.nome,'SEM CATEGORIA') cat "
        "FROM transacao t JOIN conta k ON k.id=t.conta_id LEFT JOIN categoria c ON c.id=t.categoria_id "
        "WHERE k.entidade_id=? AND t.data>=? AND t.data<=? AND t.transferencia_propria=0", (entidade_id, ini.isoformat(), hoje.isoformat())).fetchall()
    por_cat_mes: dict = defaultdict(lambda: defaultdict(int))
    estab: dict = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    receita = 0
    for r in rows:
        mes = r["data"][:7]
        if r["valor"] > 0:
            receita += r["valor"]
            continue
        por_cat_mes[r["cat"]][mes] += -r["valor"]
        if nv != "N0":
            e = estab[r["cat"]][apelido(conn, r["descricao_norm"]) if nv == "N1" else r["descricao"]]
            e[0] += -r["valor"]
            e[1] += 1
    n_meses = max(len({r["data"][:7] for r in rows}), 1)
    despesa_total = sum(sum(m.values()) for m in por_cat_mes.values())
    ctx = {
        "nivel_detalhe": nv,
        "aviso": "Estimativas a partir do histórico importado; valores em reais, arredondados. Não é aconselhamento financeiro.",
        "periodo": [ini.isoformat(), hoje.isoformat()],
        "meses_com_dados": n_meses,
        "receita_media_mensal": _reais(receita // n_meses),
        "despesa_media_mensal": _reais(despesa_total // n_meses),
        "folga_media_mensal": _reais((receita - despesa_total) // n_meses),
        "gasto_variavel_diario": _reais(caixa.gasto_variavel_diario(conn, entidade_id, hoje)),
        "por_categoria": [
            {"categoria": cat, "media_mensal": _reais(sum(m.values()) // n_meses), "por_mes": {k: _reais(v) for k, v in sorted(m.items())}}
            for cat, m in sorted(por_cat_mes.items(), key=lambda kv: -sum(kv[1].values()))
        ],
        "proximos_60_dias": [
            {"data": e["data_prevista"], "titulo": e["titulo"], "direcao": e["direcao"], "valor": None if e["valor"] is None else _reais(e["valor"]),
             "incerteza": e["incerteza"]}
            for e in conn.execute("SELECT * FROM evento_esperado WHERE entidade_id=? AND status IN ('prevista','confirmada') AND data_prevista BETWEEN ? AND ? ORDER BY data_prevista",
                                  (entidade_id, hoje.isoformat(), (hoje + timedelta(days=60)).isoformat()))
        ],
        "saldo_minimo_configurado": _reais(int(cfg_get(conn, f"saldo_minimo_{entidade_id}", cfg_get(conn, "saldo_minimo", "0")))),
    }
    if nv != "N0":
        ctx["estabelecimentos"] = [
            {"categoria": cat, "estabelecimento": nome, "total": _reais(v[0]), "ocorrencias": v[1]}
            for cat, d in estab.items() for nome, v in sorted(d.items(), key=lambda kv: -kv[1][0])[:8]
        ]
    return ctx
