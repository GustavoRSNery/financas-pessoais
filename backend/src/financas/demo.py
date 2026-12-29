"""Dados SINTÉTICOS para demonstrar e testar. Nada aqui é dado real de ninguém.

Gravados em banco separado (``dados/demo.db``) para nunca se misturar com o banco real.
"""
from __future__ import annotations

from datetime import date, timedelta

from . import regras
from .db import auditar, cfg_set

CATEGORIAS = [("Salário", "receita"), ("Mercado", "variavel"), ("Delivery", "variavel"), ("Transporte", "variavel"),
              ("Lazer", "variavel"), ("Assinaturas", "fixa"), ("Moradia", "fixa"), ("Impostos", "imposto"), ("Transferência própria", "transferencia")]


def instalar_categorias(conn) -> None:
    for nome, tipo in CATEGORIAS:
        conn.execute("INSERT OR IGNORE INTO categoria (nome, tipo) VALUES (?,?)", (nome, tipo))
    conn.commit()


def semear(conn, hoje: date | None = None) -> dict:
    hoje = hoje or date(2027, 1, 3)
    instalar_categorias(conn)
    regras.instalar_modelos(conn)
    cat = {r["nome"]: r["id"] for r in conn.execute("SELECT id, nome FROM categoria")}
    pf = conn.execute("INSERT INTO entidade (tipo, nome) VALUES ('pf','PF (demonstração)')").lastrowid
    pj = conn.execute("INSERT INTO entidade (tipo, nome, regime) VALUES ('pj','CNPJ (demonstração)','simples')").lastrowid
    c_pf = conn.execute("INSERT INTO conta (entidade_id, nome, ident_externa, saldo_inicial, saldo_inicial_data) VALUES (?,?,?,?,?)",
                        (pf, "Conta corrente PF", "9999|1111", 320000, (hoje - timedelta(days=440)).isoformat())).lastrowid
    c_pj = conn.execute("INSERT INTO conta (entidade_id, nome, ident_externa, saldo_inicial) VALUES (?,?,?,?)", (pj, "Conta PJ", "9999|2222", 40000)).lastrowid
    # seis meses de histórico fictício
    n = 0
    d = hoje - timedelta(days=420)
    while d < hoje:
        def tx(conta, valor, desc, cat_nome):
            nonlocal n
            n += 1
            conn.execute("INSERT INTO transacao (conta_id, data, valor, descricao, descricao_norm, hash, categoria_id) VALUES (?,?,?,?,?,?,?)",
                         (conta, d.isoformat(), valor, desc, desc.upper(), f"demo-{n}", cat.get(cat_nome)))
        if d.day == 5:
            tx(c_pf, 850000, "SALARIO EMPRESA DEMO", "Salário")
        if d.weekday() in (2, 5):
            tx(c_pf, -15000 - (d.day * 37) % 9000, "MERCADO DEMO", "Mercado")
        if d.weekday() == 4:
            tx(c_pf, -6500 - (d.day * 53) % 4000, "RESTAURANTE DELIVERY DEMO", "Delivery")
        if d.weekday() == 1:
            tx(c_pf, -3000, "TRANSPORTE APP DEMO", "Transporte")
        if d.day == 10:
            tx(c_pf, -189000, "PARCELA FINANCIAMENTO DEMO", "Moradia")
        if d.day == 18:
            tx(c_pj, 620000, "CLIENTE DEMO A", "Salário")
        d += timedelta(days=1)
    cfg_set(conn, "nivel_ia", "N1")
    cfg_set(conn, "saldo_minimo", "50000")
    # recorrências (modelos de regra em rascunho; valores fictícios)
    ini = (hoje - timedelta(days=30)).isoformat()
    for ent, titulo, dirc, valor, regra in [
        (pf, "Salário", "receber", 850000, "SALARIO_5DU"), (pf, "INSS contribuinte individual", "pagar", 16698, "INSS_CI"),
        (pf, "Carnê-leão", "pagar", 41230, "CARNE_LEAO"), (pj, "DAS", "pagar", 8715, "DAS"), (pj, "FGTS", "pagar", 21240, "FGTS")]:
        conn.execute("INSERT INTO recorrencia (entidade_id, titulo, direcao, valor, regra_codigo, inicio) VALUES (?,?,?,?,?,?)", (ent, titulo, dirc, valor, regra, ini))
    k = conn.execute("INSERT INTO cartao (entidade_id, nome, dia_fechamento, dia_vencimento, limite) VALUES (?,?,?,?,?)", (pf, "Cartão demo", 25, 5, 800000)).lastrowid
    from . import cartao as _cartao
    _cartao.cadastrar_compra(conn, k, "Notebook (demo)", hoje - timedelta(days=20), 360000, 6)
    conn.commit()
    criados = regras.gerar_eventos(conn, hoje, hoje + timedelta(days=120))
    criados += _cartao.gerar_eventos_fatura(conn, hoje)
    auditar(conn, "sistema", "demo.semear", f"transacoes={n} eventos={criados}")
    conn.commit()
    return {"pf": pf, "pj": pj, "conta_pf": c_pf, "conta_pj": c_pj, "transacoes": n, "eventos": criados, "hoje": hoje.isoformat()}
