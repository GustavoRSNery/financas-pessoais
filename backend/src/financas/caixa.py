"""Projeção de caixa dia a dia, dias críticos e "quanto posso gastar hoje".

Modelo v1 (simples e auditável): saldo atual das contas correntes + eventos esperados (com valor) + gasto variável diário habitual.
Tudo em centavos. O resultado é SEMPRE estimativa: eventos de data/valor incerto entram como estão cadastrados.
# EVOLUIR(caixa, v2): gasto variável por dia da semana/mês (sazonalidade) e faixa de incerteza (otimista/pessimista).
# EVOLUIR(caixa, v3): sugestões automáticas de ajuste (mover vencimento, adiar reserva) validadas pelo simulador.
"""
from __future__ import annotations

from datetime import date, timedelta

from .db import cfg_get
from .importacao import saldo_da_conta

LIMIAR_APERTADO_PADRAO = 30000  # R$ 300,00


def contas_correntes(conn, entidade_id: int):
    return conn.execute("SELECT id FROM conta WHERE entidade_id=? AND tipo='corrente' AND ativa=1", (entidade_id,)).fetchall()


def saldo_atual(conn, entidade_id: int, ate: date) -> int:
    return sum(saldo_da_conta(conn, c["id"], ate.isoformat()) for c in contas_correntes(conn, entidade_id))


def gasto_variavel_diario(conn, entidade_id: int, hoje: date, janela_dias: int = 90) -> int:
    """Média diária das saídas que NÃO são evento esperado nem transferência própria nos últimos ``janela_dias``.

    Pode ser sobrescrita por config ``gasto_variavel_diario_<entidade_id>`` (centavos/dia).
    """
    manual = cfg_get(conn, f"gasto_variavel_diario_{entidade_id}")
    if manual is not None:
        return int(manual)
    ini = (hoje - timedelta(days=janela_dias)).isoformat()
    r = conn.execute(
        "SELECT COALESCE(SUM(-t.valor),0) s FROM transacao t JOIN conta c ON c.id=t.conta_id "
        "WHERE c.entidade_id=? AND c.tipo='corrente' AND t.valor<0 AND t.data>=? AND t.data<=? AND t.transferencia_propria=0 "
        "AND t.id NOT IN (SELECT transacao_id FROM evento_esperado WHERE transacao_id IS NOT NULL)",
        (entidade_id, ini, hoje.isoformat()),
    ).fetchone()
    return int(r["s"] // janela_dias)


def projetar(conn, entidade_id: int, inicio: date, dias: int, ajustes: list[dict] | None = None, variavel_diario: int | None = None, cenario: str = "provavel") -> list[dict]:
    """Saldo previsto no FIM de cada dia de ``inicio`` até ``inicio+dias-1``.

    ``ajustes``: [{'data': date, 'valor': int(centavos, +entrada/−saída)}] aplicados por cima (usado pelo simulador).
    """
    saldo = saldo_atual(conn, entidade_id, inicio - timedelta(days=1))
    var = gasto_variavel_diario(conn, entidade_id, inicio) if variavel_diario is None else variavel_diario
    fim = inicio + timedelta(days=dias - 1)
    mov: dict[date, int] = {}
    from .direitos import cenarios
    for e in conn.execute(
        "SELECT * FROM evento_esperado WHERE entidade_id=? AND status IN ('prevista','confirmada') "
        "AND valor IS NOT NULL AND data_prevista <= ? AND COALESCE(data_max, data_prevista) >= ?", (entidade_id, fim.isoformat(), inicio.isoformat())
    ):
        if e["direcao"] == "receber" and e["incerteza"] == "estimada_faixa":
            dt_s, val = cenarios(e)[cenario]
        else:
            dt_s, val = e["data_prevista"], e["valor"]
        d = date.fromisoformat(dt_s)
        if not (inicio <= d <= fim):
            continue
        mov[d] = mov.get(d, 0) + (val if e["direcao"] == "receber" else -abs(val))
    for a in ajustes or []:
        mov[a["data"]] = mov.get(a["data"], 0) + a["valor"]
    limiar = int(cfg_get(conn, "limiar_caixa_apertado", str(LIMIAR_APERTADO_PADRAO)))
    serie = []
    for i in range(dias):
        d = inicio + timedelta(days=i)
        saldo += mov.get(d, 0) - var
        serie.append({"data": d, "saldo": saldo, "critico": saldo < 0, "apertado": 0 <= saldo < limiar})
    return serie


def dias_criticos(serie: list[dict]) -> list[dict]:
    """Trechos consecutivos com saldo < 0, com o pior saldo e a data em que volta ao positivo."""
    out, cur = [], None
    for p in serie:
        if p["critico"]:
            if cur is None:
                cur = {"inicio": p["data"], "fim": p["data"], "pior": p["saldo"], "volta_em": None}
            cur["fim"] = p["data"]
            cur["pior"] = min(cur["pior"], p["saldo"])
        elif cur is not None:
            cur["volta_em"] = p["data"]
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def livre_hoje(conn, entidade_id: int, hoje: date, horizonte: int = 35) -> dict:
    """Menor saldo previsto entre hoje e a véspera da próxima entrada de dinheiro (limitado a 0).

    Quanto dá para gastar hoje sem deixar o caixa negativo antes de entrar mais dinheiro.
    """
    serie = projetar(conn, entidade_id, hoje, horizonte)
    prox = conn.execute(
        "SELECT MIN(data_prevista) d FROM evento_esperado WHERE entidade_id=? AND direcao='receber' AND valor IS NOT NULL "
        "AND status IN ('prevista','confirmada') AND data_prevista>?", (entidade_id, hoje.isoformat())
    ).fetchone()["d"]
    ate = date.fromisoformat(prox) - timedelta(days=1) if prox else hoje + timedelta(days=horizonte - 1)
    janela = [p["saldo"] for p in serie if p["data"] <= max(ate, hoje)]
    pior = min(janela)
    return {"livre": max(pior, 0), "ate": ate, "proxima_entrada": prox, "bloqueado": pior <= 0}
