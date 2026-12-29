"""Alertas: sempre no painel; por e-mail só se o dono ativar. O e-mail nasce DESLIGADO.

A senha do e-mail (senha de app do Gmail) fica no cofre do SO via ``keyring`` (serviço 'financas-local'); nunca em arquivo, banco ou chat.
Para guardar: python -c "import keyring; keyring.set_password('financas-local', 'smtp', '<senha de app>')"
# EVOLUIR(mcp, v3): alerta por outros canais (notificação do SO) | gatilho: dono pedir | aceite: teste com canal desligado por padrão
"""
from __future__ import annotations

import smtplib
from datetime import date, timedelta
from email.message import EmailMessage

from . import caixa
from .db import agora, cfg_get


def alertas_do_dia(conn, hoje: date, antecedencia_dias: int = 3) -> list[dict]:
    """Alertas calculados (sem valores sensíveis fora do necessário): dias no vermelho nos próximos 14 dias e vencimentos próximos."""
    out = []
    for e in conn.execute("SELECT id, tipo FROM entidade"):
        serie = caixa.projetar(conn, e["id"], hoje, 14)
        for d in caixa.dias_criticos(serie):
            out.append({"chave": f"vermelho:{e['id']}:{d['inicio']}", "nivel": "alto", "entidade": e["tipo"],
                        "texto": f"Caixa {e['tipo'].upper()} previsto no vermelho a partir de {d['inicio']:%d/%m} (pior saldo {d['pior']/100:.2f})."})
    for v in conn.execute(
        "SELECT ev.id, ev.titulo, ev.data_prevista, ev.valor, e.tipo FROM evento_esperado ev JOIN entidade e ON e.id=ev.entidade_id "
        "WHERE ev.direcao='pagar' AND ev.status IN ('prevista','confirmada') AND ev.data_prevista BETWEEN ? AND ?",
        (hoje.isoformat(), (hoje + timedelta(days=antecedencia_dias)).isoformat())):
        out.append({"chave": f"venc:{v['id']}", "nivel": "medio", "entidade": v["tipo"],
                    "texto": f"Vence {date.fromisoformat(v['data_prevista']):%d/%m}: {v['titulo']}" + (f" ({v['valor']/100:.2f})" if v["valor"] is not None else "")})
    return out


def email_ativo(conn) -> bool:
    return cfg_get(conn, "email_ativo", "0") == "1" and bool(cfg_get(conn, "email_destino"))


def enviar_pendentes(conn, hoje: date, smtp_factory=smtplib.SMTP_SSL) -> dict:
    """Envia por e-mail os alertas ainda não enviados. Sem efeito nenhum se o canal estiver desligado."""
    if not email_ativo(conn):
        return {"enviados": 0, "motivo": "canal de e-mail desligado"}
    novos = [a for a in alertas_do_dia(conn, hoje)
             if not conn.execute("SELECT 1 FROM alerta_emitido WHERE chave=? AND canal='email'", (a["chave"],)).fetchone()]
    if not novos:
        return {"enviados": 0, "motivo": "nada novo"}
    try:
        import keyring
        senha = keyring.get_password("financas-local", "smtp")
    except Exception:
        senha = None
    if not senha:
        return {"enviados": 0, "motivo": "senha do e-mail não está no cofre do SO"}
    remetente = cfg_get(conn, "email_remetente") or cfg_get(conn, "email_destino")
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = "Finanças.local: alertas", remetente, cfg_get(conn, "email_destino")
    msg.set_content("\n".join(f"- {a['texto']}" for a in novos))
    with smtp_factory(cfg_get(conn, "email_smtp", "smtp.gmail.com"), int(cfg_get(conn, "email_porta", "465"))) as s:
        s.login(remetente, senha)
        s.send_message(msg)
    for a in novos:
        conn.execute("INSERT OR IGNORE INTO alerta_emitido (chave, canal, criado_em) VALUES (?, 'email', ?)", (a["chave"], agora()))
    conn.commit()
    return {"enviados": len(novos)}
