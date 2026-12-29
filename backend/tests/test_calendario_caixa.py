import json
from datetime import date

import pytest

from financas import caixa, propostas, regras, simulador


def _recorrencia(conn, ent, titulo, direcao, valor, codigo, inicio="2027-01-01"):
    conn.execute("INSERT INTO recorrencia (entidade_id, titulo, direcao, valor, regra_codigo, inicio) VALUES (?,?,?,?,?,?)",
                 (ent, titulo, direcao, valor, codigo, inicio))
    conn.commit()


def test_modelos_de_regra_instalam_como_rascunho(conn):
    assert regras.instalar_modelos(conn) == 6
    assert regras.instalar_modelos(conn) == 0  # idempotente
    st = {r["status"] for r in conn.execute("SELECT status FROM regra")}
    assert st == {"rascunho"}  # nenhuma regra nasce "conferida"


def test_regras_calculam_as_datas_ancora_2027(conn, base):
    regras.instalar_modelos(conn)
    r = lambda c, a, m: regras.calcular_data(regras.regra_vigente(conn, c, date(a, m, 1)), a, m)
    assert r("FGTS", 2027, 2) == date(2027, 2, 19)
    assert r("DAS", 2027, 2) == date(2027, 2, 22)
    assert r("INSS_CI", 2027, 5) == date(2027, 5, 17)
    assert r("SALARIO_5DU", 2027, 1) == date(2027, 1, 7)
    assert r("CARNE_LEAO", 2027, 10) == date(2027, 10, 29)


def test_gerar_eventos_idempotente(conn, base):
    regras.instalar_modelos(conn)
    _recorrencia(conn, base["pj"], "DAS", "pagar", 8715, "DAS")
    n1 = regras.gerar_eventos(conn, date(2027, 1, 1), date(2027, 4, 30))
    n2 = regras.gerar_eventos(conn, date(2027, 1, 1), date(2027, 4, 30))
    assert n1 == 4 and n2 == 0
    datas_ = [e["data_prevista"] for e in regras.listar_eventos(conn, date(2027, 1, 1), date(2027, 4, 30))]
    assert datas_ == ["2027-01-20", "2027-02-22", "2027-03-22", "2027-04-20"]


def test_vigencia_escolhe_a_versao_certa(conn):
    regras.instalar_modelos(conn)
    conn.execute("UPDATE regra SET vigencia_fim='2027-12-31' WHERE codigo='DAS' AND versao=1")
    conn.execute("INSERT INTO regra (codigo, versao, titulo, tipo, parametros, vigencia_inicio) VALUES ('DAS',2,'DAS v2','dia_fixo',?, '2028-01-01')",
                 (json.dumps({"dia": 25, "ajuste": "posterior", "tipo_dia_util": "bancario"}),))
    assert regras.regra_vigente(conn, "DAS", date(2027, 6, 1))["versao"] == 1
    assert regras.regra_vigente(conn, "DAS", date(2028, 6, 1))["versao"] == 2
    with pytest.raises(LookupError):
        regras.regra_vigente(conn, "INEXISTENTE", date(2027, 1, 1))


def test_feriado_local_muda_o_vencimento(conn, base):
    regras.instalar_modelos(conn)
    conn.execute("INSERT INTO feriado_extra (data, nome) VALUES ('2027-01-20','Feriado municipal fictício')")
    _recorrencia(conn, base["pj"], "DAS", "pagar", 8715, "DAS")
    regras.gerar_eventos(conn, date(2027, 1, 1), date(2027, 1, 31))
    assert regras.listar_eventos(conn, date(2027, 1, 1), date(2027, 1, 31))[0]["data_prevista"] == "2027-01-21"


def _evento(conn, ent, titulo, direcao, d, valor, incerteza="prevista_por_norma"):
    conn.execute("INSERT INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, valor, incerteza) VALUES (?,?,?,?,?,?)",
                 (ent, titulo, direcao, d, valor, incerteza))
    conn.commit()


def test_projecao_e_dias_criticos(conn, base):
    # saldo inicial R$ 1.000; fatura de R$ 1.500 no dia 5 antes do salário do dia 7
    _evento(conn, base["pf"], "Fatura", "pagar", "2027-01-05", 150000)
    _evento(conn, base["pf"], "Salário", "receber", "2027-01-07", 850000)
    conn.execute("INSERT INTO config (chave, valor) VALUES (?,?)", (f"gasto_variavel_diario_{base['pf']}", "0"))
    serie = caixa.projetar(conn, base["pf"], date(2027, 1, 3), 7)
    saldos = {p["data"].day: p["saldo"] for p in serie}
    assert saldos[4] == 100000 and saldos[5] == -50000 and saldos[7] == 800000
    crit = caixa.dias_criticos(serie)
    assert len(crit) == 1 and crit[0]["inicio"] == date(2027, 1, 5) and crit[0]["fim"] == date(2027, 1, 6)
    assert crit[0]["pior"] == -50000 and crit[0]["volta_em"] == date(2027, 1, 7)


def test_livre_hoje_zera_quando_fatura_antes_do_salario(conn, base):
    _evento(conn, base["pf"], "Fatura", "pagar", "2027-01-05", 150000)
    _evento(conn, base["pf"], "Salário", "receber", "2027-01-07", 850000)
    conn.execute("INSERT INTO config (chave, valor) VALUES (?,?)", (f"gasto_variavel_diario_{base['pf']}", "0"))
    r = caixa.livre_hoje(conn, base["pf"], date(2027, 1, 3))
    assert r["livre"] == 0 and r["bloqueado"] is True and r["ate"] == date(2027, 1, 6)


def test_livre_hoje_positivo(conn, base):
    _evento(conn, base["pf"], "Salário", "receber", "2027-01-07", 850000)
    conn.execute("INSERT INTO config (chave, valor) VALUES (?,?)", (f"gasto_variavel_diario_{base['pf']}", "5000"))
    r = caixa.livre_hoje(conn, base["pf"], date(2027, 1, 3))
    assert r["livre"] == 100000 - 4 * 5000  # 1.000 menos 4 dias de gasto habitual (3,4,5,6)


def test_simulador_guardar_piora_e_guardiao_reprova(conn, base):
    _evento(conn, base["pf"], "Salário", "receber", "2027-01-07", 850000)
    conn.execute("INSERT INTO config (chave, valor) VALUES (?,?)", (f"gasto_variavel_diario_{base['pf']}", "0"))
    plano_ok = [{"tipo": "guardar", "data": "2027-01-08", "valor": 50000}]
    plano_mau = [{"tipo": "guardar", "data": "2027-01-04", "valor": 500000}]  # antes do salário: estoura o caixa
    assert simulador.validar_plano(conn, base["pf"], plano_ok, date(2027, 1, 3), 30)["ok"] is True
    v = simulador.validar_plano(conn, base["pf"], plano_mau, date(2027, 1, 3), 30)
    assert v["ok"] is False and v["motivo_reprovacao"] and v["violacoes"]


def test_economia_espalha_na_janela_sem_perder_centavos(conn, base):
    aj = simulador.acoes_para_ajustes([{"tipo": "gastar", "data": "2027-01-01", "data_fim": "2027-01-31", "economia": 33000}])
    assert len(aj) == 31 and sum(a["valor"] for a in aj) == 33000


def test_saldo_minimo_configurado_e_respeitado(conn, base):
    _evento(conn, base["pf"], "Salário", "receber", "2027-01-07", 850000)
    conn.execute("INSERT INTO config (chave, valor) VALUES (?,?)", (f"gasto_variavel_diario_{base['pf']}", "0"))
    conn.execute("INSERT INTO config (chave, valor) VALUES ('saldo_minimo','90000')")
    v = simulador.validar_plano(conn, base["pf"], [{"tipo": "pagar", "data": "2027-01-04", "valor": 20000}], date(2027, 1, 3), 10)
    assert v["ok"] is False  # saldo cai para R$ 800 < mínimo de R$ 900


def test_proposta_de_plano_reprovada_nao_aprova_sem_forcar(conn, base):
    conn.execute("INSERT INTO config (chave, valor) VALUES (?,?)", (f"gasto_variavel_diario_{base['pf']}", "0"))
    pl = {"entidade_id": base["pf"], "nome": "Teste", "objetivo": "x", "acoes": [{"tipo": "guardar", "data": "2027-01-04", "descricao": "Guardar", "valor": 900000}]}
    r = propostas.criar(conn, "plano", pl, "plano de teste", hoje=date(2027, 1, 3))
    assert r["guardiao_ok"] is False
    with pytest.raises(propostas.ErroProposta, match="guardião reprovou"):
        propostas.aprovar(conn, r["id"])


def test_aprovar_plano_vira_eventos_no_calendario(conn, base):
    conn.execute("INSERT INTO config (chave, valor) VALUES (?,?)", (f"gasto_variavel_diario_{base['pf']}", "0"))
    pl = {"entidade_id": base["pf"], "nome": "Reserva", "objetivo": "juntar", "acoes": [
        {"tipo": "guardar", "data": "2027-01-04", "descricao": "Guardar R$ 100", "valor": 10000},
        {"tipo": "revisar", "data": "2027-01-28", "descricao": "Revisar"}]}
    r = propostas.criar(conn, "plano", pl, "reserva", hoje=date(2027, 1, 3))
    assert r["guardiao_ok"] is True
    out = propostas.aprovar(conn, r["id"])
    evs = regras.listar_eventos(conn, date(2027, 1, 1), date(2027, 1, 31))
    assert len(evs) == 1 and evs[0]["origem"] == "plano" and evs[0]["plano_id"] == out["plano_id"]  # 'revisar' não vira evento financeiro


def test_conciliacao_baixa_evento_pelo_extrato(conn, base):
    _evento(conn, base["pf"], "Parcela", "pagar", "2027-01-11", 189000)
    conn.execute("INSERT INTO transacao (conta_id, data, valor, descricao, descricao_norm, hash) VALUES (?, '2027-01-12', -189000, 'PARCELA', 'PARCELA', 'h1')", (base["conta_pf"],))
    assert regras.conciliar(conn) == 1
    e = conn.execute("SELECT status, transacao_id FROM evento_esperado").fetchone()
    assert e["status"] == "baixada" and e["transacao_id"]


def test_gasto_variavel_ignora_evento_e_transferencia(conn, base):
    conn.execute("INSERT INTO transacao (conta_id, data, valor, descricao, descricao_norm, hash) VALUES (?, '2027-01-02', -9000, 'MERCADO', 'MERCADO', 'a')", (base["conta_pf"],))
    conn.execute("INSERT INTO transacao (conta_id, data, valor, descricao, descricao_norm, hash, transferencia_propria) VALUES (?, '2027-01-02', -50000, 'TED', 'TED', 'b', 1)", (base["conta_pf"],))
    assert caixa.gasto_variavel_diario(conn, base["pf"], date(2027, 1, 10), 90) == 9000 // 90
