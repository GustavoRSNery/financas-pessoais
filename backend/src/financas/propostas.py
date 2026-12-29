"""Propostas: tudo que a IA (ou o sistema) sugere entra aqui e só vale depois da aprovação do dono.

Tipos: ``plano`` (com conferência do guardião), ``evento``, ``recorrencia``, ``categoria``.
"""
from __future__ import annotations

import json
from datetime import date

from . import simulador
from .db import agora, auditar


class ErroProposta(ValueError):
    pass


def criar(conn, tipo: str, payload: dict, resumo: str, criado_por: str = "ia", hoje: date | None = None) -> dict:
    if tipo not in ("plano", "evento", "recorrencia", "categoria", "regra_categoria", "direito"):
        raise ErroProposta(f"tipo de proposta desconhecido: {tipo}")
    if tipo == "plano":
        ent = payload["entidade_id"]
        payload = dict(payload)
        payload["guardiao"] = simulador.validar_plano(conn, ent, payload["acoes"], hoje or date.today())
        payload["guardiao"] = json.loads(json.dumps(payload["guardiao"], default=str))
    cur = conn.execute("INSERT INTO proposta (tipo, payload, resumo, criado_por, criado_em) VALUES (?,?,?,?,?)",
                       (tipo, json.dumps(payload, default=str), resumo, criado_por, agora()))
    auditar(conn, criado_por, "proposta.criar", f"id={cur.lastrowid} tipo={tipo}")  # sem valores nem descrições
    conn.commit()
    return {"id": cur.lastrowid, "guardiao_ok": payload.get("guardiao", {}).get("ok")}


def aprovar(conn, proposta_id: int, forcar: bool = False) -> dict:
    p = conn.execute("SELECT * FROM proposta WHERE id=?", (proposta_id,)).fetchone()
    if not p or p["status"] != "pendente":
        raise ErroProposta("proposta inexistente ou já decidida")
    pl = json.loads(p["payload"])
    if p["tipo"] == "plano":
        if not pl["guardiao"]["ok"] and not forcar:
            raise ErroProposta(f"o guardião reprovou o plano: {pl['guardiao']['motivo_reprovacao']}")
        r = _aplicar_plano(conn, pl)
    elif p["tipo"] == "evento":
        cur = conn.execute(
            "INSERT INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, data_min, data_max, valor, incerteza, origem, fonte) "
            "VALUES (?,?,?,?,?,?,?,?, 'ia', ?)",
            (pl["entidade_id"], pl["titulo"], pl["direcao"], pl["data_prevista"], pl.get("data_min"), pl.get("data_max"), pl.get("valor"),
             pl.get("incerteza", "estimada"), pl.get("fonte")))
        r = {"evento_id": cur.lastrowid}
    elif p["tipo"] == "regra_categoria":
        from . import categorizacao
        cat = conn.execute("SELECT id FROM categoria WHERE nome=?", (pl["categoria"],)).fetchone()
        cat_id = cat["id"] if cat else conn.execute("INSERT INTO categoria (nome, tipo) VALUES (?,?)", (pl["categoria"], pl.get("tipo", "variavel"))).lastrowid
        r = {"regra_id": categorizacao.criar_regra(conn, pl["padrao"], cat_id, pl.get("modo", "contem"), pl.get("entidade_id"), pl.get("sinal"), origem="ia"),
             "aplicadas": categorizacao.aplicar_regras(conn)}
    elif p["tipo"] == "direito":
        from . import direitos
        d = date.fromisoformat
        r = {"evento_id": direitos.cadastrar(conn, pl["entidade_id"], pl["titulo"], d(pl["data_provavel"]), d(pl["data_min"]), d(pl["data_max"]),
                                             pl["valor_provavel"], pl["valor_min"], pl["valor_max"], pl.get("fonte"))}
    elif p["tipo"] == "categoria":
        cat = conn.execute("SELECT id FROM categoria WHERE nome=?", (pl["categoria"],)).fetchone()
        if not cat:
            cat_id = conn.execute("INSERT INTO categoria (nome, tipo) VALUES (?,?)", (pl["categoria"], pl.get("tipo", "variavel"))).lastrowid
        else:
            cat_id = cat["id"]
        cur = conn.execute("UPDATE transacao SET categoria_id=? WHERE descricao_norm LIKE ? AND categoria_id IS NULL", (cat_id, f"%{pl['descricao_contem'].upper()}%"))
        r = {"transacoes_categorizadas": cur.rowcount}
    else:
        cur = conn.execute(
            "INSERT INTO recorrencia (entidade_id, titulo, direcao, valor, regra_codigo, inicio, fim, incerteza) VALUES (?,?,?,?,?,?,?,?)",
            (pl["entidade_id"], pl["titulo"], pl["direcao"], pl.get("valor"), pl["regra_codigo"], pl["inicio"], pl.get("fim"), pl.get("incerteza", "prevista_por_norma")))
        r = {"recorrencia_id": cur.lastrowid}
    conn.execute("UPDATE proposta SET status='aprovada', decidido_em=? WHERE id=?", (agora(), proposta_id))
    auditar(conn, "dono", "proposta.aprovar", f"id={proposta_id} tipo={p['tipo']}")
    conn.commit()
    return r


def rejeitar(conn, proposta_id: int) -> None:
    n = conn.execute("UPDATE proposta SET status='rejeitada', decidido_em=? WHERE id=? AND status='pendente'", (agora(), proposta_id)).rowcount
    if not n:
        raise ErroProposta("proposta inexistente ou já decidida")
    auditar(conn, "dono", "proposta.rejeitar", f"id={proposta_id}")
    conn.commit()


def _aplicar_plano(conn, pl: dict) -> dict:
    pid = conn.execute("INSERT INTO plano (entidade_id, nome, objetivo, status, premissas, criado_em) VALUES (?,?,?,'aprovado',?,?)",
                       (pl["entidade_id"], pl["nome"], pl["objetivo"], json.dumps(pl.get("premissas", []), ensure_ascii=False), agora())).lastrowid
    for a in pl["acoes"]:
        aid = conn.execute(
            "INSERT INTO acao_planejada (plano_id, tipo, descricao, data, data_fim, valor, economia_esperada, motivo) VALUES (?,?,?,?,?,?,?,?)",
            (pid, a["tipo"], a["descricao"], str(a["data"]), a.get("data_fim"), a.get("valor"), a.get("economia"), a.get("motivo"))).lastrowid
        if a["tipo"] in ("guardar", "comprar", "pagar", "receber") and a.get("valor"):
            conn.execute(
                "INSERT INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, valor, origem, plano_id, acao_id, incerteza) VALUES (?,?,?,?,?, 'plano', ?,?, 'estimada')",
                (pl["entidade_id"], a["descricao"], "receber" if a["tipo"] == "receber" else "pagar", str(a["data"]), a["valor"], pid, aid))
    return {"plano_id": pid}
