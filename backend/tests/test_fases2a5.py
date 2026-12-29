import json
import random
from datetime import date

import pytest

from financas import (analise, automacao, categorizacao, direitos, mcp_lei, openfinance, parametros, previsao, propostas, regras, caixa)


def _tx(conn, conta, d, valor, desc, h, cat=None):
    conn.execute("INSERT INTO transacao (conta_id, data, valor, descricao, descricao_norm, hash, categoria_id) VALUES (?,?,?,?,?,?,?)", (conta, d, valor, desc, desc.upper(), h, cat))


@pytest.fixture
def cats(conn):
    conn.execute("INSERT INTO categoria (nome, tipo) VALUES ('Mercado','variavel'), ('Assinaturas','fixa'), ('Salário','receita')")
    conn.commit()
    return {r["nome"]: r["id"] for r in conn.execute("SELECT id, nome FROM categoria")}


# ----------------------------------------------------------------------------- fase 2
def test_regra_declarativa_categoriza_e_respeita_prioridade_e_sinal(conn, base, cats):
    _tx(conn, base["conta_pf"], "2027-01-02", -5000, "MERCADO BOM PRECO", "a")
    _tx(conn, base["conta_pf"], "2027-01-03", 5000, "ESTORNO MERCADO BOM PRECO", "b")
    categorizacao.criar_regra(conn, "MERCADO", cats["Mercado"], sinal="saida")
    assert categorizacao.aplicar_regras(conn) == 1
    assert conn.execute("SELECT categoria_id FROM transacao WHERE hash='b'").fetchone()["categoria_id"] is None


def test_regex_invalida_falha_cedo(conn, cats):
    with pytest.raises(Exception):
        categorizacao.criar_regra(conn, "([", cats["Mercado"], modo="regex")


def test_regra_nao_sobrescreve_categoria_do_dono(conn, base, cats):
    _tx(conn, base["conta_pf"], "2027-01-02", -5000, "MERCADO X", "a", cats["Assinaturas"])
    categorizacao.criar_regra(conn, "MERCADO", cats["Mercado"])
    assert categorizacao.aplicar_regras(conn) == 0


def test_sugestao_por_historico_exige_maioria(conn, base, cats):
    for i in range(3):
        _tx(conn, base["conta_pf"], f"2027-01-0{i+1}", -1000, "PADARIA CENTRAL", f"k{i}", cats["Mercado"])
    _tx(conn, base["conta_pf"], "2027-01-09", -1200, "PADARIA CENTRAL", "novo")
    s = categorizacao.sugerir_por_historico(conn)
    assert len(s) == 1 and s[0]["categoria_id"] == cats["Mercado"]
    assert categorizacao.aplicar_sugestoes(conn, s) == 1


def test_recorrencia_detectada_e_variavel_nao(conn, base):
    for i, d in enumerate(["2027-01-05", "2027-02-04", "2027-03-06", "2027-04-05"]):
        _tx(conn, base["conta_pf"], d, -4990, "STREAMING XYZ", f"r{i}")
    for i, (d, v) in enumerate([("2027-01-03", -1000), ("2027-01-20", -9000), ("2027-02-11", -2000)]):
        _tx(conn, base["conta_pf"], d, v, "LANCHONETE", f"v{i}")
    r = categorizacao.detectar_recorrencias(conn, base["pf"])
    assert [x["estabelecimento"] for x in r] == ["STREAMING XYZ"] and r[0]["valor_medio"] == 4990


def test_anomalia_so_sinaliza_o_outlier(conn, base):
    for i in range(8):
        _tx(conn, base["conta_pf"], f"2027-01-{i+1:02d}", -5000, "POSTO ALFA", f"p{i}")
    _tx(conn, base["conta_pf"], "2027-01-20", -90000, "POSTO ALFA", "grande")
    a = categorizacao.detectar_anomalias(conn, base["pf"])
    assert len(a) == 1 and a[0]["valor"] == 90000


def test_relatorio_fecha_com_o_extrato(conn, base, cats):
    _tx(conn, base["conta_pf"], "2027-01-02", -5000, "MERCADO", "a", cats["Mercado"])
    _tx(conn, base["conta_pf"], "2027-01-03", -3000, "SEM CAT", "b")
    _tx(conn, base["conta_pf"], "2027-01-05", 100000, "SALARIO", "c", cats["Salário"])
    _tx(conn, base["conta_pf"], "2027-01-06", -7000, "TED PROPRIA", "d")
    conn.execute("UPDATE transacao SET transferencia_propria=1 WHERE hash='d'")
    g = analise.gastos_por_categoria(conn, base["pf"], date(2027, 1, 1), date(2027, 1, 31))
    assert g["total"] == 8000 == sum(c["total"] for c in g["categorias"])
    assert analise.recebimentos(conn, base["pf"], date(2027, 1, 1), date(2027, 1, 31))["total"] == 100000
    m = analise.serie_mensal(conn, base["pf"], date(2027, 1, 1), date(2027, 1, 31))[0]
    assert m["saldo"] == 92000
    comp = analise.comparar_meses(conn, base["pf"], "2026-12", "2027-01")
    assert comp[0]["variacao"] in (5000, 3000)


# ----------------------------------------------------------------------------- fase 3
def serie_sazonal(n=36, seed=1):
    r = random.Random(seed)
    return [int(100000 + 15000 * ((i % 12) in (10, 11)) + r.gauss(0, 2000)) for i in range(n)]


def test_modelos_proprios_sao_avaliados_e_marcados(  ):
    r = previsao.avaliar_modelos(serie_sazonal())
    nomes = {x["modelo"] for x in r}
    assert {"ets_ses", "theta", "combinacao_l2", "ingenuo"} <= nomes
    for x in r:
        assert 0 <= x["cobertura"] <= 1
        if x["tipo"] == "baseline":
            assert x["ativavel"] is False


def test_ets_prever_forma_e_faixa_ordenada():
    p = previsao.ETS().prever(serie_sazonal(), 3)
    assert len(p) == 3 and all(x["min"] <= x["valor"] <= x["max"] for x in p)


def test_theta_acompanha_tendencia():
    cres = [100000 + 1000 * i for i in range(24)]
    assert previsao.Theta().prever(cres, 1)[0]["valor"] > previsao.Ingenuo().prever(cres, 1)[0]["valor"] - 2000
    assert previsao.Theta().prever(cres, 3)[2]["valor"] > previsao.Theta().prever(cres, 3)[0]["valor"]


def test_monte_carlo_deterministico_e_ordenado():
    fl = [50000, -20000, 30000, -80000, 10000, 20000, -10000, 40000]
    a = previsao.monte_carlo_saldo(100000, fl, 6, n=500)
    assert a == previsao.monte_carlo_saldo(100000, fl, 6, n=500)
    assert all(m["p10"] <= m["p50"] <= m["p90"] and 0 <= m["prob_negativo"] <= 1 for m in a["meses"])
    with pytest.raises(ValueError):
        previsao.monte_carlo_saldo(0, [1, 2, 3], 3)


def test_monte_carlo_prob_negativo_alta_quando_so_ha_perdas():
    r = previsao.monte_carlo_saldo(10000, [-5000] * 8, 4, n=200)
    assert r["meses"][-1]["prob_negativo"] == 1.0


# ----------------------------------------------------------------------------- fase 4
class FakeOF:
    def __init__(self, txs): self.txs = txs
    def contas(self, item): return []
    def transacoes(self, conta_externa, de, ate): return self.txs


def test_openfinance_sincroniza_idempotente(conn, base, tmp_path):
    openfinance.mapear_conta(conn, "item1", "acc1", base["conta_pf"])
    cl = FakeOF([{"id": "t1", "data": "2027-01-02", "valor": -12.34, "descricao": "CAFE"}, {"id": "t2", "data": "2027-01-03", "valor": 100.1, "descricao": "PIX"}])
    r = openfinance.sincronizar(conn, cl, date(2027, 1, 5), dir_backup=tmp_path / "bk")
    assert r[0]["situacao"] == "aprovado" and r[0]["novas"] == 2
    assert conn.execute("SELECT SUM(valor) s FROM transacao").fetchone()["s"] == -1234 + 10010
    assert openfinance.sincronizar(conn, cl, date(2027, 1, 6), dir_backup=tmp_path / "bk")[0]["situacao"] == "sem_novidades"
    assert conn.execute("SELECT COUNT(*) n FROM transacao").fetchone()["n"] == 2


def test_openfinance_recusa_conta_de_cnpj(conn, base):
    with pytest.raises(ValueError, match="pessoa física"):
        openfinance.mapear_conta(conn, "i", "a", base["conta_pj"])


def test_pluggy_exige_credenciais_do_cofre(monkeypatch):
    import sys, types
    monkeypatch.setitem(sys.modules, "keyring", types.SimpleNamespace(get_password=lambda *a: None))
    with pytest.raises(RuntimeError, match="cofre"):
        openfinance.ClientePluggy()


def test_pluggy_fala_a_api_com_chave_e_paginacao():
    import io
    chamadas = []

    class R:
        def __init__(s, o): s.b = json.dumps(o).encode()
        def __enter__(s): return s
        def __exit__(s, *a): return False
        def read(s): return s.b

    def abrir(req, timeout):
        chamadas.append((req.get_method(), req.full_url, req.headers.get("X-api-key")))
        if req.full_url.endswith("/auth"):
            return R({"apiKey": "k"})
        pg = 2 if "page=2" in req.full_url else 1
        return R({"results": [{"id": f"t{pg}", "date": "2027-01-0%dT00:00:00Z" % pg, "amount": -1.5, "description": "X"}], "totalPages": 2})

    c = openfinance.ClientePluggy("id", "segredo", abrir=abrir)
    t = c.transacoes("acc", date(2027, 1, 1), date(2027, 1, 31))
    assert [x["id"] for x in t] == ["t1", "t2"] and chamadas[0][1].endswith("/auth") and chamadas[1][2] == "k"


# ----------------------------------------------------------------------------- fase 5
def test_precatorio_corte_de_fevereiro():
    assert direitos.ano_pagamento_precatorio(date(2026, 2, 1)) == 2027
    assert direitos.ano_pagamento_precatorio(date(2026, 2, 2)) == 2028
    assert direitos.ano_pagamento_precatorio(date(2026, 4, 1)) == 2028  # o corte antigo (2/abr) não vale mais


def test_direito_em_faixa_e_cenarios_no_caixa(conn, base):
    conn.execute("INSERT INTO config (chave, valor) VALUES (?, '0')", (f"gasto_variavel_diario_{base['pf']}",))
    direitos.cadastrar(conn, base["pf"], "Restituição", date(2027, 3, 10), date(2027, 3, 1), date(2027, 3, 30), 500000, 300000, 700000)
    s = {k: caixa.projetar(conn, base["pf"], date(2027, 3, 1), 31, cenario=k) for k in ("otimista", "provavel", "pessimista")}
    fim = {k: v[-1]["saldo"] for k, v in s.items()}
    assert fim["otimista"] == 100000 + 700000 and fim["provavel"] == 600000 and fim["pessimista"] == 400000
    assert s["otimista"][0]["saldo"] == 800000  # chega cedo no otimista
    assert s["pessimista"][5]["saldo"] == 100000  # ainda não chegou no pessimista


def test_direito_valida_faixa(conn, base):
    with pytest.raises(ValueError):
        direitos.cadastrar(conn, base["pf"], "x", date(2027, 3, 10), date(2027, 3, 11), date(2027, 3, 30), 1, 1, 1)
    with pytest.raises(ValueError):
        direitos.cadastrar(conn, base["pf"], "x", date(2027, 3, 10), date(2027, 3, 1), date(2027, 3, 30), 5, 6, 7)


def test_parametro_fiscal_vigencia_fonte_e_pendentes(conn):
    assert set(parametros.pendentes(conn, date(2027, 1, 1))) == set(parametros.PENDENTES_2027)
    parametros.definir(conn, "teto_inss", "999999", date(2027, 1, 1), fonte=None, estimativa=True)
    assert parametros.obter(conn, "teto_inss", date(2027, 6, 1))["estimativa"] == 1
    assert "teto_inss" not in parametros.pendentes(conn, date(2027, 1, 1))
    with pytest.raises(ValueError):
        parametros.definir(conn, "cbs_aliquota_referencia", "1", date(2027, 1, 1), fonte=None, estimativa=False)
    assert parametros.obter(conn, "teto_inss", date(2026, 12, 31)) is None


def test_lei_cache_hash_conferencia_e_mudanca(conn):
    regras.instalar_modelos(conn)
    r1 = mcp_lei.registrar(conn, "LC 123/2006 art. 18", "texto A", "https://www.planalto.gov.br/x")
    assert r1["novo"] and not r1["texto_mudou_desde_antes"]
    with pytest.raises(ValueError):
        mcp_lei.marcar_conferida(conn, "DAS", 1, "hash-inexistente")
    mcp_lei.marcar_conferida(conn, "DAS", 1, r1["hash"])
    assert conn.execute("SELECT status FROM regra WHERE codigo='DAS'").fetchone()["status"] == "conferida"
    assert mcp_lei.regras_com_fonte_alterada(conn) == []
    assert mcp_lei.registrar(conn, "LC 123/2006 art. 18", "texto B", "https://www.planalto.gov.br/x")["texto_mudou_desde_antes"]
    assert [x["codigo"] for x in mcp_lei.regras_com_fonte_alterada(conn)] == ["DAS"]


def test_captura_so_em_dominio_oficial(conn):
    for url in ("http://www.planalto.gov.br/x", "https://evil.example.com/x", "file:///etc/passwd"):
        with pytest.raises(ValueError, match="allowlist"):
            mcp_lei.capturar(conn, url, "ref")


def test_rotina_diaria_isola_falhas_e_e_idempotente(conn, base, tmp_path, monkeypatch):
    monkeypatch.setenv("FINANCAS_DADOS", str(tmp_path))
    regras.instalar_modelos(conn)
    conn.execute("INSERT INTO recorrencia (entidade_id, titulo, direcao, valor, regra_codigo, inicio) VALUES (?, 'DAS','pagar',8715,'DAS','2027-01-01')", (base["pj"],))
    r1 = automacao.rotina_diaria(conn, date(2027, 1, 3), tmp_path / "entrada")
    assert r1["eventos"] >= 1 and r1["backup"] == "criado" and r1["email"]["enviados"] == 0
    r2 = automacao.rotina_diaria(conn, date(2027, 1, 4), tmp_path / "entrada")
    assert r2["eventos"] == 0 and r2["backup"] == "recente"


def test_rotina_uma_falha_nao_derruba_as_outras(conn, base, tmp_path, monkeypatch):
    monkeypatch.setenv("FINANCAS_DADOS", str(tmp_path))
    from financas import cartao
    monkeypatch.setattr(cartao, "gerar_eventos_fatura", lambda *a, **k: 1 / 0)
    r = automacao.rotina_diaria(conn, date(2027, 1, 3))
    assert r["cartao"] == {"erro": "ZeroDivisionError"} and r["backup"] == "criado"


def test_rotina_categoriza_e_concilia_sozinha(conn, base, cats, tmp_path, monkeypatch):
    monkeypatch.setenv("FINANCAS_DADOS", str(tmp_path))
    categorizacao.criar_regra(conn, "MERCADO", cats["Mercado"])
    _tx(conn, base["conta_pf"], "2027-01-02", -5000, "MERCADO X", "a")
    conn.execute("INSERT INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, valor) VALUES (?, 'Mercado','pagar','2027-01-02',5000)", (base["pf"],))
    r = automacao.rotina_diaria(conn, date(2027, 1, 3))
    assert r["categorizacao"] == 1 and r["conciliacao"] == 1


def test_propostas_regra_categoria_e_direito(conn, base, cats):
    _tx(conn, base["conta_pf"], "2027-01-02", -5000, "FARMACIA SAUDE", "a")
    r = propostas.criar(conn, "regra_categoria", {"padrao": "FARMACIA", "categoria": "Saúde", "tipo": "variavel"}, "regra", hoje=date(2027, 1, 3))
    out = propostas.aprovar(conn, r["id"])
    assert out["aplicadas"] == 1
    assert conn.execute("SELECT origem FROM regra_categoria").fetchone()["origem"] == "ia"
    p = {"entidade_id": base["pf"], "titulo": "RPV", "data_provavel": "2027-05-10", "data_min": "2027-04-01", "data_max": "2027-08-01", "valor_provavel": 100000, "valor_min": 50000, "valor_max": 120000}
    out = propostas.aprovar(conn, propostas.criar(conn, "direito", p, "rpv", hoje=date(2027, 1, 3))["id"])
    assert out["evento_id"]
