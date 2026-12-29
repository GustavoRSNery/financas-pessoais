"""Rotina diária (fase 5): regras de negócio autônomas, sem pedir nada à IA.

Ordem: gerar eventos → eventos de cartão → pasta monitorada → Open Finance (se configurado) → categorizar por regras → conciliar → alertas/e-mail → backup semanal.
Cada passo é isolado: falha de um não derruba os outros, e o resultado fica no relatório (e na auditoria, sem valores).
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from . import backup, cartao, categorizacao, db, importacao, mcp_lei, notificacao, parametros, regras
from .db import auditar, cfg_get, cfg_set


def rotina_diaria(conn, hoje: date, pasta_entrada: Path | None = None, cliente_of=None, smtp_factory=None) -> dict:
    rel: dict = {}

    def passo(nome, fn):
        try:
            rel[nome] = fn()
        except Exception as e:  # noqa: BLE001 — isolamento intencional
            rel[nome] = {"erro": type(e).__name__}
            auditar(conn, "sistema", "rotina.falha", f"passo={nome} erro={type(e).__name__}")
            conn.commit()

    passo("eventos", lambda: regras.gerar_eventos(conn, hoje, hoje + timedelta(days=180)))
    passo("cartao", lambda: cartao.gerar_eventos_fatura(conn, hoje))
    if pasta_entrada:
        passo("pasta", lambda: [{k: v for k, v in r.items() if k in ("arquivo", "situacao", "confere")} for r in importacao.processar_pasta(conn, pasta_entrada)])
    if cliente_of is not None:
        from . import openfinance
        passo("openfinance", lambda: openfinance.sincronizar(conn, cliente_of, hoje))
    passo("categorizacao", lambda: categorizacao.aplicar_regras(conn))
    passo("conciliacao", lambda: regras.conciliar(conn))
    alertas = []

    def _alertas():
        a = notificacao.alertas_do_dia(conn, hoje)
        a += [{"chave": f"param:{c}", "nivel": "baixo", "texto": f"Parâmetro fiscal sem valor: {c}"} for c in parametros.pendentes(conn, hoje)] if hoje.year >= 2027 else []
        a += [{"chave": f"lei:{x['codigo']}", "nivel": "alto", "texto": f"Texto da lei mudou desde a conferência da regra {x['codigo']}"} for x in mcp_lei.regras_com_fonte_alterada(conn)]
        alertas.extend(a)
        return len(a)
    passo("alertas", _alertas)
    if smtp_factory is not None:
        passo("email", lambda: notificacao.enviar_pendentes(conn, hoje, smtp_factory))
    else:
        passo("email", lambda: notificacao.enviar_pendentes(conn, hoje))

    def _bk():
        ult = cfg_get(conn, "ultimo_backup")
        if ult and (hoje - date.fromisoformat(ult)).days < 7:
            return "recente"
        backup.fazer_backup(conn, db.pasta_dados() / "backups")
        cfg_set(conn, "ultimo_backup", hoje.isoformat())
        conn.commit()
        return "criado"
    passo("backup", _bk)
    rel["alertas_lista"] = alertas
    return rel
