"""Cartão de crédito e compras parceladas: faturas futuras viram eventos no calendário e entram no caixa.

Regras: compra feita até o dia de fechamento (inclusive) entra na fatura que fecha neste mês; depois, na seguinte.
O vencimento cai no mês do fechamento se dia_vencimento > dia_fechamento, senão no mês seguinte, ajustado para o próximo dia útil bancário.
# EVOLUIR(cartao, v2): juros do rotativo e do parcelamento da fatura | gatilho: fatura não paga integral | aceite: tabela de juros versionada com fonte
# EVOLUIR(cartao, v3): limite disponível projetado e alerta de estouro | gatilho: limite cadastrado | aceite: teste com compra acima do limite
"""
from __future__ import annotations

from datetime import date, timedelta

from . import datas, valores
from .db import agora


def _mes_mais(ano: int, mes: int, n: int) -> tuple[int, int]:
    t = ano * 12 + (mes - 1) + n
    return t // 12, t % 12 + 1


def fatura_da_compra(cartao, d: date) -> tuple[int, int]:
    """(ano, mês) do vencimento da fatura em que a compra de ``d`` cai."""
    ano, mes = d.year, d.month
    if d.day > cartao["dia_fechamento"]:
        ano, mes = _mes_mais(ano, mes, 1)
    if cartao["dia_vencimento"] <= cartao["dia_fechamento"]:
        ano, mes = _mes_mais(ano, mes, 1)
    return ano, mes


def vencimento(cartao, ano: int, mes: int, extras=frozenset()) -> date:
    return datas.ajustar(date(ano, mes, cartao["dia_vencimento"]), "posterior", "bancario", extras)


def cadastrar_compra(conn, cartao_id: int, descricao: str, data_compra: date, valor_total: int, parcelas: int) -> int:
    cur = conn.execute("INSERT INTO compra_parcelada (cartao_id, descricao, data_compra, valor_total, parcelas, criado_em) VALUES (?,?,?,?,?,?)",
                       (cartao_id, descricao, data_compra.isoformat(), valor_total, parcelas, agora()))
    conn.commit()
    return cur.lastrowid


def valores_parcelas(total: int, n: int) -> list[int]:
    """Divide em centavos sem perder nem criar nenhum: a diferença vai para a primeira parcela."""
    base = total // n
    p = [base] * n
    p[0] += total - base * n
    return p


def faturas_futuras(conn, cartao_id: int, a_partir: date, meses: int = 12) -> dict[tuple[int, int], int]:
    """Soma das parcelas por fatura (ano, mês do vencimento), só as que vencem de ``a_partir`` em diante."""
    c = conn.execute("SELECT * FROM cartao WHERE id=?", (cartao_id,)).fetchone()
    out: dict[tuple[int, int], int] = {}
    for cp in conn.execute("SELECT * FROM compra_parcelada WHERE cartao_id=?", (cartao_id,)):
        a0, m0 = fatura_da_compra(c, date.fromisoformat(cp["data_compra"]))
        for i, v in enumerate(valores_parcelas(cp["valor_total"], cp["parcelas"])):
            ano, mes = _mes_mais(a0, m0, i)
            if (ano, mes) >= (a_partir.year, a_partir.month):
                out[(ano, mes)] = out.get((ano, mes), 0) + v
    return {k: v for k, v in sorted(out.items())[:meses]}


def gerar_eventos_fatura(conn, hoje: date, meses: int = 12) -> int:
    """Recria os eventos de fatura ainda 'prevista' (origem 'cartao') a partir das parcelas. Idempotente."""
    from .regras import extras_locais
    extras = extras_locais(conn)
    conn.execute("DELETE FROM evento_esperado WHERE origem='cartao' AND status='prevista'")
    n = 0
    for c in conn.execute("SELECT * FROM cartao WHERE ativo=1"):
        for (ano, mes), v in faturas_futuras(conn, c["id"], hoje, meses).items():
            conn.execute(
                "INSERT INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, valor, incerteza, origem, competencia) VALUES (?,?,?,?,?, 'estimada','cartao',?)",
                (c["entidade_id"], f"Fatura {c['nome']} (parcelas)", "pagar", vencimento(c, ano, mes, extras).isoformat(), v, f"{ano:04d}-{mes:02d}"))
            n += 1
    conn.commit()
    return n


def resumo_parcelas(conn, entidade_id: int, hoje: date) -> dict:
    """Quanto das parcelas já comprometeu os próximos meses (e até quando)."""
    total, ate, por_mes = 0, None, {}
    for c in conn.execute("SELECT id FROM cartao WHERE entidade_id=? AND ativo=1", (entidade_id,)):
        for (ano, mes), v in faturas_futuras(conn, c["id"], hoje, 60).items():
            k = f"{ano:04d}-{mes:02d}"
            por_mes[k] = por_mes.get(k, 0) + v
            total += v
            ate = max(ate or k, k)
    return {"total_comprometido": total, "ultimo_mes": ate, "por_mes": por_mes}


def simular_compra(conn, cartao_id: int, data_compra: date, valor_total: int, parcelas: int) -> list[dict]:
    """Como uma compra nova pesaria nas próximas faturas (sem gravar nada)."""
    c = conn.execute("SELECT * FROM cartao WHERE id=?", (cartao_id,)).fetchone()
    a0, m0 = fatura_da_compra(c, data_compra)
    return [{"fatura": "%04d-%02d" % _mes_mais(a0, m0, i), "vencimento": vencimento(c, *_mes_mais(a0, m0, i)).isoformat(), "valor": v}
            for i, v in enumerate(valores_parcelas(valor_total, parcelas))]


def parcelamento_com_juros(valor_a_vista: int, parcelas: int, taxa_mensal: str) -> dict:
    """Custo de parcelar com juros (tabela Price): ajuda a comparar com pagar à vista."""
    p = valores.price_parcela(valor_a_vista, valores.dec(taxa_mensal), parcelas)
    return {"parcela": p, "total": p * parcelas, "juros_totais": p * parcelas - valor_a_vista}
