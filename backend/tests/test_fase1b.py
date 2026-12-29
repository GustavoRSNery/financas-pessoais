import sqlite3
import zipfile
from datetime import date

import pytest

from financas import backup, cartao, contador, notificacao, previsao, simulador


@pytest.fixture
def cc(conn, base):
    cid = conn.execute("INSERT INTO cartao (entidade_id, nome, dia_fechamento, dia_vencimento) VALUES (?, 'Cartão X', 25, 5)", (base["pf"],)).lastrowid
    conn.commit()
    return cid


def test_parcelas_nao_perdem_centavos():
    p = cartao.valores_parcelas(10000, 3)
    assert sum(p) == 10000 and p == [3334, 3333, 3333]


def test_fatura_da_compra_antes_e_depois_do_fechamento(conn, cc):
    c = conn.execute("SELECT * FROM cartao WHERE id=?", (cc,)).fetchone()  # fecha 25, vence 5 (mês seguinte)
    assert cartao.fatura_da_compra(c, date(2027, 1, 20)) == (2027, 2)
    assert cartao.fatura_da_compra(c, date(2027, 1, 25)) == (2027, 2)  # no dia do fechamento ainda entra
    assert cartao.fatura_da_compra(c, date(2027, 1, 26)) == (2027, 3)
    assert cartao.fatura_da_compra(c, date(2027, 12, 26)) == (2028, 2)


def test_vencimento_ajusta_para_dia_util(conn, cc):
    c = conn.execute("SELECT * FROM cartao WHERE id=?", (cc,)).fetchone()
    assert cartao.vencimento(c, 2027, 6).isoformat() == "2027-06-07"  # 05/06/2027 é sábado


def test_parcelas_viram_eventos_idempotentes(conn, base, cc):
    cartao.cadastrar_compra(conn, cc, "Notebook", date(2027, 1, 10), 300000, 3)
    assert cartao.gerar_eventos_fatura(conn, date(2027, 1, 12)) == 3
    assert cartao.gerar_eventos_fatura(conn, date(2027, 1, 12)) == 3
    ev = conn.execute("SELECT valor FROM evento_esperado WHERE origem='cartao'").fetchall()
    assert len(ev) == 3 and sum(e["valor"] for e in ev) == 300000
    r = cartao.resumo_parcelas(conn, base["pf"], date(2027, 1, 12))
    assert r["total_comprometido"] == 300000 and r["ultimo_mes"] == "2027-04"


def test_simular_compra_nao_grava(conn, cc):
    s = cartao.simular_compra(conn, cc, date(2027, 1, 10), 100000, 2)
    assert [x["fatura"] for x in s] == ["2027-02", "2027-03"]
    assert conn.execute("SELECT COUNT(*) n FROM compra_parcelada").fetchone()["n"] == 0


def test_parcelamento_com_juros_custa_mais():
    r = cartao.parcelamento_com_juros(100000, 12, "3.5")
    assert r["juros_totais"] > 0 and r["total"] == r["parcela"] * 12


def test_cenario_gastar_mais_piora_e_nao_grava(conn, base):
    conn.execute("INSERT INTO config (chave, valor) VALUES (?, '0')", (f"gasto_variavel_diario_{base['pf']}",))
    r = simulador.cenario(conn, base["pf"], date(2027, 1, 3), [{"tipo": "gasto_diario", "delta": 5000}, {"tipo": "mensal", "dia": 10, "valor": -20000, "meses": 2}], 60)
    assert r["saldo_final_depois"] < r["saldo_final_antes"]
    assert r["saldo_final_antes"] - r["saldo_final_depois"] == 5000 * 60 + 40000
    with pytest.raises(ValueError):
        simulador.cenario(conn, base["pf"], date(2027, 1, 3), [{"tipo": "xyz"}])


# ----------------------------------------------------------------------------- previsão
SERIE = [100, 102, 98, 101, 103, 99, 100, 102, 101, 100, 99, 103, 101, 100]


def test_backtest_basico():
    r = previsao.backtest(previsao.MediaMovel(3), SERIE)
    assert r["n"] == len(SERIE) - 6 and 0 <= r["cobertura"] <= 1 and r["mae"] > 0


def test_backtest_serie_curta():
    with pytest.raises(ValueError):
        previsao.backtest(previsao.Ingenuo(), [1, 2, 3])


class Ruim:
    nome = "ruim"
    def prever(self, h, horizonte):
        return [{"valor": 10**6, "min": 0, "max": 2 * 10**6}] * horizonte


class Otimo:
    nome = "otimo"
    def prever(self, h, horizonte):
        return [{"valor": 100 + (h[-1] % 3 - 1) * 0, "min": 90, "max": 110}] * horizonte


def test_porta_do_baseline_barra_modelo_pior():
    assert previsao.aceitar_modelo(Ruim(), SERIE)["aceito"] is False


def test_porta_do_baseline_aceita_modelo_melhor():
    assert previsao.aceitar_modelo(Otimo(), SERIE)["aceito"] is True


def test_placar_ia_contra_baseline(conn, base):
    esc = "despesa_mensal:1"
    previsao.registrar_previsao(conn, esc, "2027-01", 1000, "ia")
    previsao.registrar_previsao(conn, esc, "2027-01", 1500, "media_movel_3")
    previsao.registrar_previsao(conn, esc, "2027-01", 1010, "ia")  # atualiza, não duplica
    p = previsao.placar(conn, esc, {"2027-01": 1020})
    assert p["ia"]["n"] == 1 and p["ia"]["mae"] == 10 and p["ia_vence_baseline"] is True


# ----------------------------------------------------------------------------- backup, e-mail, contador
def test_backup_verifica_rodizio_e_restaura(conn, base, tmp_path):
    pasta = tmp_path / "bk"
    for _ in range(4):
        backup.fazer_backup(conn, pasta, manter=2)
    arqs = sorted(pasta.glob("financas-*.db"))
    assert len(arqs) == 2
    destino = tmp_path / "restaurado.db"
    destino.write_bytes(b"lixo")
    backup.restaurar(arqs[-1], destino)
    assert (tmp_path / "restaurado.db.antes-restauracao").read_bytes() == b"lixo"
    c = sqlite3.connect(destino)
    assert c.execute("SELECT COUNT(*) FROM entidade").fetchone()[0] == 2
    c.close()


def test_backup_corrompido_e_recusado(tmp_path):
    ruim = tmp_path / "x.db"
    ruim.write_bytes(b"isto nao e sqlite" * 100)
    with pytest.raises(Exception):
        backup.restaurar(ruim, tmp_path / "d.db")


def test_email_nasce_desligado_e_nao_conecta(conn, base):
    chamado = []
    r = notificacao.enviar_pendentes(conn, date(2027, 1, 3), smtp_factory=lambda *a, **k: chamado.append(1))
    assert r["enviados"] == 0 and "desligado" in r["motivo"] and not chamado


def test_email_ligado_sem_senha_no_cofre_nao_envia(conn, base, monkeypatch):
    conn.execute("INSERT INTO config (chave, valor) VALUES ('email_ativo','1'), ('email_destino','x@exemplo.test')")
    conn.execute("INSERT INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, valor) VALUES (?, 'Conta', 'pagar', '2027-01-04', 100)", (base["pf"],))
    import sys, types
    kr = types.SimpleNamespace(get_password=lambda *a: None)
    monkeypatch.setitem(sys.modules, "keyring", kr)
    chamado = []
    r = notificacao.enviar_pendentes(conn, date(2027, 1, 3), smtp_factory=lambda *a, **k: chamado.append(1))
    assert r["enviados"] == 0 and "cofre" in r["motivo"] and not chamado


def test_email_envia_e_nao_repete(conn, base, monkeypatch):
    conn.execute("INSERT INTO config (chave, valor) VALUES ('email_ativo','1'), ('email_destino','x@exemplo.test')")
    conn.execute("INSERT INTO evento_esperado (entidade_id, titulo, direcao, data_prevista, valor) VALUES (?, 'Conta', 'pagar', '2027-01-04', 100)", (base["pf"],))
    import sys, types
    monkeypatch.setitem(sys.modules, "keyring", types.SimpleNamespace(get_password=lambda *a: "senha-de-teste"))
    enviados = []

    class FakeSMTP:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def login(self, u, p): enviados.append(("login", p))
        def send_message(self, m): enviados.append(("msg", m.get_content()))

    assert notificacao.enviar_pendentes(conn, date(2027, 1, 3), FakeSMTP)["enviados"] >= 1
    assert notificacao.enviar_pendentes(conn, date(2027, 1, 3), FakeSMTP)["enviados"] == 0


def test_pacote_contador(conn, base, tmp_path):
    conn.execute("INSERT INTO transacao (conta_id, data, valor, descricao, descricao_norm, hash) VALUES (?, '2027-01-05', -1000, 'X', 'X', 'h1')", (base["conta_pf"],))
    arq = contador.pacote_mes(conn, base["pf"], 2027, 1, tmp_path)
    with zipfile.ZipFile(arq) as z:
        nomes = set(z.namelist())
        assert {"lancamentos.csv", "pendencias_sem_categoria.csv", "LEIAME.txt"} <= nomes
        assert "10,00" in z.read("pendencias_sem_categoria.csv").decode()
