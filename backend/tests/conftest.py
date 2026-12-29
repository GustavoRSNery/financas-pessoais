import pytest

from financas import db


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setenv("FINANCAS_DADOS", str(tmp_path))
    c = db.conectar(tmp_path / "t.db")
    db.migrar(c)
    yield c
    c.close()


@pytest.fixture
def base(conn):
    """Uma PF e uma PJ, cada uma com uma conta corrente (dados sintéticos)."""
    pf = conn.execute("INSERT INTO entidade (tipo, nome) VALUES ('pf','PF teste')").lastrowid
    pj = conn.execute("INSERT INTO entidade (tipo, nome, regime) VALUES ('pj','PJ teste','simples')").lastrowid
    cpf = conn.execute("INSERT INTO conta (entidade_id, nome, ident_externa, saldo_inicial) VALUES (?, 'Conta PF', '0001|12345', 100000)", (pf,)).lastrowid
    cpj = conn.execute("INSERT INTO conta (entidade_id, nome, ident_externa, saldo_inicial) VALUES (?, 'Conta PJ', '0002|99999', 0)", (pj,)).lastrowid
    conn.commit()
    return {"pf": pf, "pj": pj, "conta_pf": cpf, "conta_pj": cpj}


OFX = """OFXHEADER:100
DATA:OFXSGML
VERSION:102

<OFX>
<BANKMSGSRSV1><STMTTRNRS><STMTRS>
<BANKACCTFROM><BANKID>0001<ACCTID>12345</BANKACCTFROM>
<BANKTRANLIST>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20270105120000<TRNAMT>8500.00<FITID>A1<MEMO>SALARIO EMPRESA X</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20270106120000<TRNAMT>-250.90<FITID>A2<MEMO>Posto Café São João</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20270107120000<TRNAMT>-49.10<FITID>A3<MEMO>MERCADO</STMTTRN>
</BANKTRANLIST>
<LEDGERBAL><BALAMT>108200.00<DTASOF>20270107</LEDGERBAL>
</STMTRS></STMTTRNRS></BANKMSGSRSV1>
</OFX>
"""

# saldo_inicial 1.000,00 + 8.500,00 - 250,90 - 49,10 = 9.200,00 -> o OFX acima traz um saldo propositalmente errado (108200).
OFX_CONFERE = OFX.replace("108200.00", "9200.00")
