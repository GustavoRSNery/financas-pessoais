"""Simulador determinístico e guardião de planos.

A IA propõe; este módulo REFAZ a conta e confere restrições. Nada aqui usa IA.
Ações (dicts): tipo ∈ {guardar, comprar, pagar, receber, economizar, gastar, revisar}, data, data_fim?, valor?, economia?.
- guardar/comprar/pagar: saem do caixa (comprar pode vir da reserva: no_caixa=False)
- receber: entra no caixa
- economizar/gastar (teto): efeito = economia esperada espalhada pela janela
- revisar: sem efeito financeiro
# EVOLUIR(planejamento, v2): metas múltiplas e priorização entre objetivos; ações condicionais.
"""
from __future__ import annotations

from datetime import date, timedelta

from . import caixa
from .db import cfg_get

TIPOS = ("economizar", "guardar", "comprar", "gastar", "pagar", "receber", "revisar")


def _d(x) -> date:
    return x if isinstance(x, date) else date.fromisoformat(x)


def acoes_para_ajustes(acoes: list[dict]) -> list[dict]:
    aj: list[dict] = []
    for a in acoes:
        if a.get("ativa", True) is False:
            continue
        t = a["tipo"]
        if t not in TIPOS:
            raise ValueError(f"tipo de ação desconhecido: {t}")
        d = _d(a["data"])
        if t in ("guardar", "pagar") or (t == "comprar" and a.get("no_caixa", True)):
            aj.append({"data": d, "valor": -abs(int(a["valor"]))})
        elif t == "receber":
            aj.append({"data": d, "valor": abs(int(a["valor"]))})
        elif t in ("economizar", "gastar") and a.get("economia"):
            fim = _d(a.get("data_fim") or a["data"])
            n = (fim - d).days + 1
            base, resto = divmod(int(a["economia"]), n)
            for i in range(n):
                aj.append({"data": d + timedelta(days=i), "valor": base + (1 if i < resto else 0)})
    return aj


def simular(conn, entidade_id: int, acoes: list[dict], inicio: date, dias: int = 120) -> dict:
    atual = caixa.projetar(conn, entidade_id, inicio, dias)
    com = caixa.projetar(conn, entidade_id, inicio, dias, ajustes=acoes_para_ajustes(acoes))
    pior = min(com, key=lambda p: p["saldo"])
    pior0 = min(atual, key=lambda p: p["saldo"])
    return {
        "sem_plano": atual, "com_plano": com,
        "pior_saldo": pior["saldo"], "pior_data": pior["data"],
        "pior_saldo_antes": pior0["saldo"],
        "dias_no_vermelho": sum(p["critico"] for p in com), "dias_no_vermelho_antes": sum(p["critico"] for p in atual),
        "saldo_final": com[-1]["saldo"], "saldo_final_antes": atual[-1]["saldo"],
        "dias_criticos": caixa.dias_criticos(com),
    }


def validar_plano(conn, entidade_id: int, acoes: list[dict], inicio: date, dias: int = 120) -> dict:
    """Guardião: reprova plano que quebra o saldo mínimo; lista premissas e estimativas."""
    minimo = int(cfg_get(conn, f"saldo_minimo_{entidade_id}", cfg_get(conn, "saldo_minimo", "0")))
    sim = simular(conn, entidade_id, acoes, inicio, dias)
    violacoes = [{"data": p["data"], "saldo": p["saldo"]} for p in sim["com_plano"] if p["saldo"] < minimo]
    piorou = sim["dias_no_vermelho"] > sim["dias_no_vermelho_antes"]
    avisos = []
    if any(a["tipo"] == "comprar" and a.get("no_caixa", True) for a in acoes):
        avisos.append("Há compra paga direto do caixa; se houver reserva específica, marque no_caixa=False.")
    incertos = conn.execute(
        "SELECT COUNT(*) n FROM evento_esperado WHERE entidade_id=? AND incerteza!='prevista_por_norma' AND status='prevista' AND data_prevista BETWEEN ? AND ?",
        (entidade_id, inicio.isoformat(), (inicio + timedelta(days=dias)).isoformat())).fetchone()["n"]
    if incertos:
        avisos.append(f"{incertos} evento(s) do período têm data/valor estimado: o resultado é estimativa.")
    ok = not violacoes and not piorou
    motivo = None if ok else ("saldo abaixo do mínimo configurado" if violacoes else "o plano aumenta os dias no vermelho")
    return {"ok": ok, "motivo_reprovacao": motivo, "saldo_minimo": minimo, "violacoes": violacoes[:10], "avisos": avisos, "simulacao": {
        k: v for k, v in sim.items() if k not in ("sem_plano", "com_plano")}}


def cenario(conn, entidade_id: int, inicio: date, mudancas: list[dict], dias: int = 120) -> dict:
    """"E se?": compara o caixa atual com o caixa após mudanças hipotéticas. Nada é gravado.

    Mudanças: {'tipo':'gasto_diario','delta':int}  (centavos/dia, + gasta mais)
              {'tipo':'avulso','data':..,'valor':int}  (+ entra, − sai)
              {'tipo':'mensal','dia':int,'valor':int,'meses':int}  (+ entra, − sai; todo mês)
    """
    from .caixa import gasto_variavel_diario
    var = gasto_variavel_diario(conn, entidade_id, inicio)
    aj = []
    for m in mudancas:
        t = m["tipo"]
        if t == "gasto_diario":
            var += int(m["delta"])
        elif t == "avulso":
            aj.append({"data": _d(m["data"]), "valor": int(m["valor"])})
        elif t == "mensal":
            for i in range(int(m.get("meses", 12))):
                mes0 = inicio.year * 12 + inicio.month - 1 + i
                ano, mes = mes0 // 12, mes0 % 12 + 1
                dia = min(int(m["dia"]), 28)
                d = date(ano, mes, dia)
                if inicio <= d < inicio + timedelta(days=dias):
                    aj.append({"data": d, "valor": int(m["valor"])})
        else:
            raise ValueError(f"mudança desconhecida: {t}")
    antes = caixa.projetar(conn, entidade_id, inicio, dias)
    depois = caixa.projetar(conn, entidade_id, inicio, dias, ajustes=aj, variavel_diario=var)
    return {"antes": antes, "depois": depois, "saldo_final_antes": antes[-1]["saldo"], "saldo_final_depois": depois[-1]["saldo"],
            "dias_vermelho_antes": sum(p["critico"] for p in antes), "dias_vermelho_depois": sum(p["critico"] for p in depois),
            "dias_criticos_depois": caixa.dias_criticos(depois)}
