"""Regras de obrigação versionadas (dado, não código) + calendário de eventos esperados.

Cada regra tem fonte e vigência; o motor nunca decide de cabeça. Os modelos abaixo entram **inativos**
(sem recorrência) até o dono informar o regime (pergunta P17) e conferir a fonte.
# EVOLUIR(mcp_lei, v2): a IA propõe/atualiza regra com citação capturada (LexML/Planalto) e alerta de mudança por hash.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

from . import datas
from .db import auditar, agora

# Modelos de regra (status 'rascunho': conferir texto literal antes de marcar como 'conferida').
MODELOS = [
    {"codigo": "DAS", "titulo": "DAS (Simples/MEI) — dia 20, prorroga", "tipo": "dia_fixo",
     "parametros": {"dia": 20, "ajuste": "posterior", "tipo_dia_util": "bancario"}, "aplica_se_a": "mei|simples",
     "fonte": "Manual PGMEI (Receita Federal) / Res. CGSN 140/2018", "vigencia_inicio": "2019-01-01"},
    {"codigo": "FGTS", "titulo": "FGTS Digital — dia 20, antecipa", "tipo": "dia_fixo",
     "parametros": {"dia": 20, "ajuste": "anterior", "tipo_dia_util": "bancario"}, "aplica_se_a": "pj_com_empregados",
     "fonte": "Lei 8.036/1990, art. 15", "vigencia_inicio": "2020-01-01"},
    {"codigo": "INSS_CI", "titulo": "INSS contribuinte individual — dia 15, prorroga", "tipo": "dia_fixo",
     "parametros": {"dia": 15, "ajuste": "posterior", "tipo_dia_util": "bancario"}, "aplica_se_a": "pf",
     "fonte": "Lei 8.212/1991, art. 30 §2º", "vigencia_inicio": "1991-07-24"},
    {"codigo": "INSS_EMPRESA", "titulo": "INSS/DARF da empresa — dia 20, antecipa", "tipo": "dia_fixo",
     "parametros": {"dia": 20, "ajuste": "anterior", "tipo_dia_util": "bancario"}, "aplica_se_a": "pj_com_empregados",
     "fonte": "Lei 8.212/1991, art. 30", "vigencia_inicio": "1991-07-24"},
    {"codigo": "CARNE_LEAO", "titulo": "Carnê-leão — último dia útil do mês seguinte", "tipo": "ultimo_dia_util",
     "parametros": {"tipo_dia_util": "bancario"}, "aplica_se_a": "pf",
     "fonte": "Receita Federal (carnê-leão)", "vigencia_inicio": "2000-01-01"},
    {"codigo": "SALARIO_5DU", "titulo": "Salário — 5º dia útil (sábado conta)", "tipo": "nesimo_dia_util",
     "parametros": {"n": 5, "tipo_dia_util": "trabalhista"}, "aplica_se_a": "pf",
     "fonte": "CLT, art. 459 §1º [conferir texto literal]", "vigencia_inicio": "1943-05-01"},
]


def instalar_modelos(conn) -> int:
    n = 0
    for m in MODELOS:
        if conn.execute("SELECT 1 FROM regra WHERE codigo=? AND versao=1", (m["codigo"],)).fetchone():
            continue
        conn.execute(
            "INSERT INTO regra (codigo, versao, titulo, tipo, parametros, vigencia_inicio, aplica_se_a, fonte, status) "
            "VALUES (?,?,?,?,?,?,?,?, 'rascunho')",
            (m["codigo"], 1, m["titulo"], m["tipo"], json.dumps(m["parametros"]), m["vigencia_inicio"], m["aplica_se_a"], m["fonte"]),
        )
        n += 1
    auditar(conn, "sistema", "regras.instalar_modelos", f"novas={n}")
    conn.commit()
    return n


def regra_vigente(conn, codigo: str, em: date):
    r = conn.execute(
        "SELECT * FROM regra WHERE codigo=? AND vigencia_inicio<=? AND (vigencia_fim IS NULL OR vigencia_fim>=?) "
        "ORDER BY versao DESC LIMIT 1",
        (codigo, em.isoformat(), em.isoformat()),
    ).fetchone()
    if not r:
        raise LookupError(f"regra '{codigo}' sem versão vigente em {em}")
    return r


def calcular_data(regra, ano: int, mes: int, extras=None) -> date:
    """Data de vencimento da regra para a competência (ano, mes) = mês em que a obrigação vence."""
    p = json.loads(regra["parametros"])
    tipo_du = p.get("tipo_dia_util", "bancario")
    if regra["tipo"] == "dia_fixo":
        nominal = datas.dia_do_mes(ano, mes, p["dia"])
        return datas.ajustar(nominal, p.get("ajuste", "posterior"), tipo_du, extras)
    if regra["tipo"] == "nesimo_dia_util":
        return datas.nesimo_dia_util(ano, mes, p["n"], tipo_du, extras)
    if regra["tipo"] == "ultimo_dia_util":
        return datas.ultimo_dia_util(ano, mes, tipo_du, extras)
    raise ValueError(f"tipo de regra desconhecido: {regra['tipo']}")


def extras_locais(conn) -> frozenset[date]:
    return frozenset(date.fromisoformat(r["data"]) for r in conn.execute("SELECT data FROM feriado_extra"))


def gerar_eventos(conn, de: date, ate: date) -> int:
    """Materializa eventos esperados das recorrências ativas no período. Idempotente (UNIQUE recorrência+competência)."""
    extras = extras_locais(conn)
    criados = 0
    for rec in conn.execute("SELECT * FROM recorrencia WHERE ativa=1").fetchall():
        ini = max(de, date.fromisoformat(rec["inicio"]))
        fim = min(ate, date.fromisoformat(rec["fim"])) if rec["fim"] else ate
        ano, mes = ini.year, ini.month
        # percorre meses de interesse com folga de 1 mês (ajuste pode mover a data para o mês vizinho)
        a, m = datas.somar_meses(ano, mes, -1)
        while (a, m) <= (fim.year, fim.month):
            try:
                regra = regra_vigente(conn, rec["regra_codigo"], date(a, m, 1))
            except LookupError:
                a, m = datas.somar_meses(a, m, 1)
                continue
            d = calcular_data(regra, a, m, extras)
            if ini <= d <= fim:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, valor, status, incerteza, "
                    "recorrencia_id, competencia, regra_codigo, regra_versao, origem, fonte) VALUES (?,?,?,?,?,'prevista',?,?,?,?,?,'sistema',?)",
                    (rec["entidade_id"], rec["titulo"], rec["direcao"], d.isoformat(), rec["valor"], rec["incerteza"],
                     rec["id"], f"{a:04d}-{m:02d}", regra["codigo"], regra["versao"], regra["fonte"]),
                )
                criados += cur.rowcount
            a, m = datas.somar_meses(a, m, 1)
    auditar(conn, "sistema", "calendario.gerar_eventos", f"criados={criados}")
    conn.commit()
    return criados


def listar_eventos(conn, de: date, ate: date, entidade_id: int | None = None):
    sql = "SELECT * FROM evento_esperado WHERE data_prevista BETWEEN ? AND ? AND status != 'pulada'"
    args: list = [de.isoformat(), ate.isoformat()]
    if entidade_id:
        sql += " AND entidade_id=?"
        args.append(entidade_id)
    return conn.execute(sql + " ORDER BY data_prevista, id", args).fetchall()


def conciliar(conn, tolerancia_dias: int = 2, tolerancia_pct: float = 7.5) -> int:
    """Casa eventos esperados com transações do extrato (±dias, ±% do valor) e marca como baixados.

    # EVOLUIR(carga, v2): casar também por beneficiário/descrição e por valor aproximado (faixa).
    """
    baixados = 0
    evs = conn.execute("SELECT * FROM evento_esperado WHERE status='prevista' AND valor IS NOT NULL AND transacao_id IS NULL").fetchall()
    for e in evs:
        alvo = -abs(e["valor"]) if e["direcao"] == "pagar" else abs(e["valor"])
        d = date.fromisoformat(e["data_prevista"])
        tol = int(abs(alvo) * tolerancia_pct / 100)
        cand = conn.execute(
            "SELECT t.* FROM transacao t JOIN conta c ON c.id=t.conta_id WHERE c.entidade_id=? AND t.data BETWEEN ? AND ? "
            "AND t.valor BETWEEN ? AND ? AND t.id NOT IN (SELECT transacao_id FROM evento_esperado WHERE transacao_id IS NOT NULL) "
            "ORDER BY ABS(t.valor - ?) LIMIT 1",
            (e["entidade_id"], (d - timedelta(days=tolerancia_dias)).isoformat(), (d + timedelta(days=tolerancia_dias)).isoformat(),
             min(alvo - tol, alvo + tol), max(alvo - tol, alvo + tol), alvo),
        ).fetchone()
        if cand:
            conn.execute("UPDATE evento_esperado SET status='baixada', transacao_id=? WHERE id=?", (cand["id"], e["id"]))
            baixados += 1
    auditar(conn, "sistema", "calendario.conciliar", f"baixados={baixados}")
    conn.commit()
    return baixados
