import pytest

from financas import importacao as imp
from tests.conftest import OFX, OFX_CONFERE


def test_parse_ofx_le_transacoes_e_saldo():
    p = imp.parse_ofx(OFX_CONFERE)
    assert len(p["transacoes"]) == 3
    assert p["ident"] == "0001|12345"
    assert p["transacoes"][1]["valor"] == -25090
    assert p["saldo_final"]["valor"] == 920000


def test_normalizar_tira_acento_e_caixa():
    assert imp.normalizar("  Posto  Café São João ") == "POSTO CAFE SAO JOAO"


def test_preview_nao_grava_transacoes(conn, base):
    prev = imp.preview(conn, base["conta_pf"], imp.parse_ofx(OFX_CONFERE))
    assert prev["novas"] == 3 and prev["confere"] is True
    assert conn.execute("SELECT COUNT(*) n FROM transacao").fetchone()["n"] == 0


def test_confirmar_grava_e_e_idempotente(conn, base, tmp_path):
    parsed = imp.parse_ofx(OFX_CONFERE)
    prev = imp.preview(conn, base["conta_pf"], parsed)
    r = imp.confirmar(conn, prev["token"], dir_backup=tmp_path / "bk")
    assert r["gravadas"] == 3
    assert imp.confirmar(conn, prev["token"], dir_backup=tmp_path / "bk")["ja_aprovado"] is True  # reconfirmar não duplica
    # reimportar o mesmo arquivo: tudo duplicado
    prev2 = imp.preview(conn, base["conta_pf"], parsed)
    assert prev2["novas"] == 0 and prev2["duplicadas"] == 3
    assert conn.execute("SELECT COUNT(*) n FROM transacao").fetchone()["n"] == 3
    assert (tmp_path / "bk").exists()


def test_divergencia_de_saldo_bloqueia(conn, base, tmp_path):
    prev = imp.preview(conn, base["conta_pf"], imp.parse_ofx(OFX))  # saldo errado de propósito
    assert prev["confere"] is False and prev["diferenca"] != 0
    with pytest.raises(imp.ErroImportacao, match="saldo não confere"):
        imp.confirmar(conn, prev["token"], dir_backup=tmp_path / "bk")
    assert conn.execute("SELECT COUNT(*) n FROM transacao").fetchone()["n"] == 0


def test_token_expirado(conn, base, tmp_path):
    prev = imp.preview(conn, base["conta_pf"], imp.parse_ofx(OFX_CONFERE))
    conn.execute("UPDATE lote_importacao SET token_expira='2000-01-01T00:00:00'")
    with pytest.raises(imp.ErroImportacao, match="expirado"):
        imp.confirmar(conn, prev["token"], dir_backup=tmp_path / "bk")


def test_estado_mudou_invalida_token(conn, base, tmp_path):
    prev = imp.preview(conn, base["conta_pf"], imp.parse_ofx(OFX_CONFERE))
    conn.execute("INSERT INTO transacao (conta_id, data, valor, descricao, descricao_norm, hash) VALUES (?, '2027-01-01', 100, 'x', 'X', 'h-outra')", (base["conta_pf"],))
    with pytest.raises(imp.ErroImportacao, match="estado da conta mudou"):
        imp.confirmar(conn, prev["token"], dir_backup=tmp_path / "bk")


def test_desfazer_lote_remove_so_o_lote(conn, base, tmp_path):
    prev = imp.preview(conn, base["conta_pf"], imp.parse_ofx(OFX_CONFERE))
    imp.confirmar(conn, prev["token"], dir_backup=tmp_path / "bk")
    r = imp.desfazer(conn, prev["lote_id"])
    assert r["removidas"] == 3
    assert conn.execute("SELECT COUNT(*) n FROM transacao").fetchone()["n"] == 0
    assert conn.execute("SELECT status FROM lote_importacao WHERE id=?", (prev["lote_id"],)).fetchone()["status"] == "desfeito"


def test_csv_com_virgula_decimal_e_ponto_e_virgula():
    csv_txt = "Data;Descrição;Valor\n05/01/2027;SALARIO;8.500,00\n06/01/2027;PADARIA;-12,50\n"
    p = imp.parse_csv(csv_txt)
    assert [t["valor"] for t in p["transacoes"]] == [850000, -1250]
    assert p["transacoes"][0]["data"].isoformat() == "2027-01-05"


def test_csv_credito_debito_separados():
    csv_txt = "Data,Histórico,Crédito,Débito\n05/01/2027,PIX RECEBIDO,100.00,\n06/01/2027,TARIFA,,9.90\n"
    p = imp.parse_csv(csv_txt)
    assert [t["valor"] for t in p["transacoes"]] == [10000, -990]


def test_duas_transacoes_identicas_no_mesmo_dia_nao_colapsam(conn, base, tmp_path):
    csv_txt = "Data;Descricao;Valor\n05/01/2027;CAFE;-10,00\n05/01/2027;CAFE;-10,00\n"
    prev = imp.preview(conn, base["conta_pf"], imp.parse_csv(csv_txt), origem="csv")
    assert prev["novas"] == 2
    imp.confirmar(conn, prev["token"], dir_backup=tmp_path / "bk")
    prev2 = imp.preview(conn, base["conta_pf"], imp.parse_csv(csv_txt), origem="csv")
    assert prev2["novas"] == 0  # reimportar não duplica nenhuma das duas


def test_pasta_aprova_sozinha_so_quando_confere(conn, base, tmp_path):
    pasta = tmp_path / "entrada"
    pasta.mkdir()
    (pasta / "ok.ofx").write_text(OFX_CONFERE, encoding="utf-8")
    r = imp.processar_pasta(conn, pasta)
    assert r[0]["situacao"] == "aprovado"
    assert (pasta / "processados" / "ok.ofx").exists()


def test_pasta_divergente_fica_pendente(conn, base, tmp_path):
    pasta = tmp_path / "entrada"
    pasta.mkdir()
    (pasta / "ruim.ofx").write_text(OFX, encoding="utf-8")
    r = imp.processar_pasta(conn, pasta)
    assert r[0]["situacao"] == "previa_pendente" and r[0]["confere"] is False
    assert conn.execute("SELECT COUNT(*) n FROM transacao").fetchone()["n"] == 0


def test_pdf_nao_e_lido_automaticamente():
    with pytest.raises(imp.ErroImportacao, match="PDF passa pela IA"):
        imp.parse_arquivo("extrato.pdf", b"%PDF-1.4")


def test_auditoria_nao_guarda_descricao(conn, base, tmp_path):
    prev = imp.preview(conn, base["conta_pf"], imp.parse_ofx(OFX_CONFERE))
    imp.confirmar(conn, prev["token"], dir_backup=tmp_path / "bk")
    texto = " ".join((r["detalhe"] or "") for r in conn.execute("SELECT detalhe FROM auditoria"))
    assert "SALARIO" not in texto.upper() and "POSTO" not in texto.upper()


def test_auditoria_e_somente_acrescenta(conn):
    from financas import db
    db.auditar(conn, "t", "x", "y")
    import sqlite3
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM auditoria")
