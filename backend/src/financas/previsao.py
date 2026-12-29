"""Interface plugável de previsão, baselines, harness de backtest e placar da IA.

Séries são listas de inteiros (centavos por mês, mais antigo primeiro). Todo modelo implementa ``Previsor``.
Regra de entrada (ROADMAP): um modelo só ativa se superar o melhor baseline no backtest (``aceitar_modelo``).
# EVOLUIR(previsao, v2): ETS/Theta e combinação com intervalo | gatilho: >=24 meses de dados | aceite: MASE < 1 e cobertura 70-90% no backtest
# EVOLUIR(previsao, v3): Monte Carlo do saldo | gatilho: >=24 meses de dados | aceite: cobertura do intervalo 70-90% no backtest
# EVOLUIR(previsao_ia, v2): recalibração automática da IA pelo viés do placar | gatilho: >=6 meses de placar | aceite: erro cai no backtest
"""
from __future__ import annotations

from datetime import date
from statistics import mean, pstdev
from typing import Protocol

from .db import agora


class Previsor(Protocol):
    nome: str

    def prever(self, historico: list[int], horizonte: int) -> list[dict]:
        """Retorna [{'valor': int, 'min': int, 'max': int}] para cada mês à frente."""


def _faixa(valor: float, desvio: float) -> dict:
    return {"valor": round(valor), "min": round(valor - 1.28 * desvio), "max": round(valor + 1.28 * desvio)}


class Ingenuo:
    nome = "ingenuo"

    def prever(self, h, horizonte):
        d = pstdev(h[-6:]) if len(h) > 1 else 0
        return [_faixa(h[-1], d) for _ in range(horizonte)]


class MediaMovel:
    def __init__(self, janela: int = 3):
        self.janela, self.nome = janela, f"media_movel_{janela}"

    def prever(self, h, horizonte):
        j = h[-self.janela:]
        d = pstdev(h[-6:]) if len(h) > 1 else 0
        return [_faixa(mean(j), d) for _ in range(horizonte)]


class SazonalIngenuo:
    """Repete o mesmo mês do ano anterior (cai para a média móvel sem 12 meses)."""
    nome = "sazonal_ingenuo"

    def prever(self, h, horizonte):
        if len(h) < 12:
            return MediaMovel(3).prever(h, horizonte)
        d = pstdev(h[-12:])
        return [_faixa(h[len(h) - 12 + (i % 12)], d) for i in range(horizonte)]


BASELINES: list[Previsor] = [Ingenuo(), MediaMovel(3), MediaMovel(6), SazonalIngenuo()]


def backtest(modelo: Previsor, serie: list[int], inicio_min: int = 6, horizonte: int = 1) -> dict:
    """Origem rolante: prevê cada mês só com o passado. Devolve MAE, MASE (vs ingênuo) e cobertura do intervalo."""
    erros, base, dentro, n = [], [], 0, 0
    for t in range(inicio_min, len(serie) - horizonte + 1):
        p = modelo.prever(serie[:t], horizonte)[horizonte - 1]
        real = serie[t + horizonte - 1]
        erros.append(abs(p["valor"] - real))
        base.append(abs(serie[t - 1] - real))
        dentro += p["min"] <= real <= p["max"]
        n += 1
    if n == 0:
        raise ValueError("série curta demais para backtest")
    mae, mae_b = mean(erros), mean(base)
    return {"modelo": modelo.nome, "n": n, "mae": mae, "mase": (mae / mae_b) if mae_b else None, "cobertura": dentro / n}


def melhor_baseline(serie: list[int], **kw) -> dict:
    return min((backtest(b, serie, **kw) for b in BASELINES), key=lambda r: r["mae"])


def aceitar_modelo(modelo: Previsor, serie: list[int], **kw) -> dict:
    """Porta do baseline: o modelo precisa ter MAE menor que o do melhor baseline."""
    r, b = backtest(modelo, serie, **kw), melhor_baseline(serie, **kw)
    return {"aceito": r["mae"] < b["mae"], "modelo": r, "baseline": b}


# ----------------------------------------------------------------------------- placar da IA
def registrar_previsao(conn, escopo: str, mes: str, valor: int, origem: str = "ia") -> None:
    conn.execute("INSERT INTO previsao_registro (escopo, mes, valor, origem, criado_em) VALUES (?,?,?,?,?) "
                 "ON CONFLICT(escopo, mes, origem) DO UPDATE SET valor=excluded.valor, criado_em=excluded.criado_em", (escopo, mes, valor, origem, agora()))
    conn.commit()


def despesa_mensal(conn, entidade_id: int) -> dict[str, int]:
    return {r["m"]: r["v"] for r in conn.execute(
        "SELECT substr(t.data,1,7) m, SUM(-t.valor) v FROM transacao t JOIN conta c ON c.id=t.conta_id "
        "WHERE c.entidade_id=? AND t.valor<0 AND t.transferencia_propria=0 GROUP BY m ORDER BY m", (entidade_id,))}


def placar(conn, escopo: str, reais: dict[str, int]) -> dict:
    """Compara, por origem, o erro absoluto médio das previsões já realizadas. A IA precisa vencer o melhor baseline para continuar confiável."""
    por_origem: dict[str, list[int]] = {}
    for r in conn.execute("SELECT mes, valor, origem FROM previsao_registro WHERE escopo=?", (escopo,)):
        if r["mes"] in reais:
            por_origem.setdefault(r["origem"], []).append(abs(r["valor"] - reais[r["mes"]]))
    out = {o: {"n": len(e), "mae": mean(e)} for o, e in por_origem.items()}
    ia = out.get("ia")
    bases = [v["mae"] for k, v in out.items() if k != "ia"]
    out["ia_vence_baseline"] = None if not ia or not bases else ia["mae"] < min(bases)
    return out


def previsao_baseline_proximo_mes(conn, entidade_id: int, hoje: date) -> dict:
    """Baseline gratuito para o painel e para comparar com a IA (só meses fechados)."""
    s = despesa_mensal(conn, entidade_id)
    mes_atual = hoje.strftime("%Y-%m")
    h = [v for k, v in s.items() if k < mes_atual]
    if len(h) < 3:
        return {"disponivel": False, "motivo": "menos de 3 meses fechados de histórico"}
    return {"disponivel": True, "modelo": "media_movel_3", **MediaMovel(3).prever(h, 1)[0]}


# ----------------------------------------------------------------------------- L1–L3 (fase 3): modelos próprios, só ativam passando na porta do baseline
def _ses(h: list[int], alpha: float) -> tuple[float, float]:
    """Suavização exponencial simples: devolve (nível final, soma dos erros² de 1 passo)."""
    n, sse = float(h[0]), 0.0
    for y in h[1:]:
        sse += (y - n) ** 2
        n = alpha * y + (1 - alpha) * n
    return n, sse


def _melhor_alpha(h: list[int]) -> float:
    return min((a / 20 for a in range(1, 20)), key=lambda a: _ses(h, a)[1])


def _desvio_residual(h: list[int], alpha: float) -> float:
    n, res = float(h[0]), []
    for y in h[1:]:
        res.append(y - n)
        n = alpha * y + (1 - alpha) * n
    return pstdev(res) if len(res) > 1 else 0.0


class ETS:
    """L1: suavização exponencial simples com alpha escolhido por grade (sem dependências)."""
    nome = "ets_ses"

    def prever(self, h, horizonte):
        if len(h) < 3:
            return Ingenuo().prever(h, horizonte)
        a = _melhor_alpha(h)
        nivel, _ = _ses(h, a)
        d = _desvio_residual(h, a)
        return [_faixa(nivel, d * (1 + 0.15 * i)) for i in range(horizonte)]


class Theta:
    """L1: Theta simplificado = SES + metade da tendência linear (OLS)."""
    nome = "theta"

    def prever(self, h, horizonte):
        if len(h) < 4:
            return Ingenuo().prever(h, horizonte)
        n = len(h)
        xm, ym = (n - 1) / 2, mean(h)
        den = sum((i - xm) ** 2 for i in range(n)) or 1
        b = sum((i - xm) * (y - ym) for i, y in enumerate(h)) / den
        a = _melhor_alpha(h)
        nivel, _ = _ses(h, a)
        d = _desvio_residual(h, a)
        return [_faixa(nivel + 0.5 * b * (i + 1), d * (1 + 0.15 * i)) for i in range(horizonte)]


class Combinacao:
    """L2: média simples de ETS, Theta e média móvel 3; o intervalo é a união dos intervalos dos membros (conservador)."""
    nome = "combinacao_l2"

    def __init__(self, membros: list[Previsor] | None = None):
        self.membros = membros or [ETS(), Theta(), MediaMovel(3)]

    def prever(self, h, horizonte):
        ps = [m.prever(h, horizonte) for m in self.membros]
        return [{"valor": round(mean(p[i]["valor"] for p in ps)), "min": min(p[i]["min"] for p in ps), "max": max(p[i]["max"] for p in ps)} for i in range(horizonte)]


MODELOS_PROPRIOS: list[Previsor] = [ETS(), Theta(), Combinacao()]


def avaliar_modelos(serie: list[int], **kw) -> list[dict]:
    """Backtest de baselines e modelos próprios; marca quem passou na porta do baseline (erro e cobertura por modelo)."""
    b = melhor_baseline(serie, **kw)
    out = [{**backtest(m, serie, **kw), "tipo": "baseline", "ativavel": False} for m in BASELINES]
    for m in MODELOS_PROPRIOS:
        r = backtest(m, serie, **kw)
        out.append({**r, "tipo": "proprio", "ativavel": r["mae"] < b["mae"]})
    return out


def monte_carlo_saldo(saldo_inicial: int, fluxos_mensais: list[int], horizonte: int, n: int = 2000, seed: int = 42) -> dict:
    """L3: bootstrap dos fluxos líquidos mensais históricos; devolve percentis do saldo por mês e a probabilidade de ficar negativo.

    Com poucos meses o resultado é só ilustrativo; por isso exige >= 6 fluxos e é determinístico (seed) para ser testável.
    """
    import random
    if len(fluxos_mensais) < 6:
        raise ValueError("histórico curto demais para Monte Carlo (mínimo 6 meses)")
    rng = random.Random(seed)
    trilhas = []
    for _ in range(n):
        s, t = saldo_inicial, []
        for _ in range(horizonte):
            s += rng.choice(fluxos_mensais)
            t.append(s)
        trilhas.append(t)
    meses = []
    for i in range(horizonte):
        col = sorted(t[i] for t in trilhas)
        meses.append({"mes_a_frente": i + 1, "p10": col[int(0.10 * n)], "p50": col[int(0.50 * n)], "p90": col[int(0.90 * n)],
                      "prob_negativo": sum(v < 0 for v in col) / n})
    return {"meses": meses, "n": n, "aviso": "bootstrap do histórico; não considera eventos futuros conhecidos"}


def fluxo_mensal_liquido(conn, entidade_id: int) -> list[int]:
    return [r["v"] for r in conn.execute(
        "SELECT SUM(t.valor) v FROM transacao t JOIN conta c ON c.id=t.conta_id WHERE c.entidade_id=? AND t.transferencia_propria=0 GROUP BY substr(t.data,1,7) ORDER BY substr(t.data,1,7)",
        (entidade_id,))]
