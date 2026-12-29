"""Direitos e recebíveis futuros com INCERTEZA (precatório/RPV, restituição, ação judicial): sempre faixa e cenários, nunca valor único.

Cada direito vira um evento 'receber' com faixa de data e de valor; o caixa projeta nos cenários otimista / provável / pessimista.
# EVOLUIR(precatorio, v2): cronograma CJF por tribunal e atualização monetária (IPCA-E/SELIC) | gatilho: cronograma oficial publicado | aceite: caso oficial no teste e selo de estimativa
"""
from __future__ import annotations

from datetime import date


def ano_pagamento_precatorio(apresentacao: date) -> int:
    """Corte de 1º/fev (EC 136/2025): requisitório apresentado até 1º/fev de N entra no orçamento de N+1 e deve ser pago até 31/12 de N+1; depois, N+2."""
    return apresentacao.year + 1 if (apresentacao.month, apresentacao.day) <= (2, 1) else apresentacao.year + 2


def cadastrar(conn, entidade_id: int, titulo: str, data_provavel: date, data_min: date, data_max: date,
              valor_provavel: int, valor_min: int, valor_max: int, fonte: str | None = None) -> int:
    if not (data_min <= data_provavel <= data_max):
        raise ValueError("data provável fora da faixa")
    if not (valor_min <= valor_provavel <= valor_max):
        raise ValueError("valor provável fora da faixa")
    cur = conn.execute(
        "INSERT INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, data_min, data_max, valor, valor_min, valor_max, incerteza, origem, fonte) "
        "VALUES (?,?,'receber',?,?,?,?,?,?, 'estimada_faixa','manual',?)",
        (entidade_id, titulo, data_provavel.isoformat(), data_min.isoformat(), data_max.isoformat(), valor_provavel, valor_min, valor_max, fonte))
    conn.commit()
    return cur.lastrowid


def cenarios(evento) -> dict:
    """Data e valor por cenário: pessimista = mais tarde e menor; otimista = mais cedo e maior."""
    f = lambda a, b: evento[a] if evento[a] is not None else evento[b]
    return {
        "provavel": (evento["data_prevista"], evento["valor"]),
        "otimista": (f("data_min", "data_prevista"), f("valor_max", "valor")),
        "pessimista": (f("data_max", "data_prevista"), f("valor_min", "valor")),
    }
