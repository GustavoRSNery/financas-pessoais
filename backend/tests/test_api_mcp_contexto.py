import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from financas import api, contexto, demo, importacao
from tests.conftest import OFX_CONFERE


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    dbp = tmp_path / "api.db"
    monkeypatch.setenv("FINANCAS_DADOS", str(tmp_path))
    monkeypatch.setenv("FINANCAS_DB", str(dbp))
    from financas import db
    c = db.conectar(dbp)
    db.migrar(c)
    info = demo.semear(c, date(2027, 1, 3))
    c.close()
    return TestClient(api.criar_app(dbp)), info


def test_saude_e_host_invalido(cliente):
    cl, _ = cliente
    assert cl.get("/api/saude").json()["ok"] is True
    assert cl.get("/api/saude", headers={"host": "evil.example.com"}).status_code == 403


def test_origem_externa_em_post_e_bloqueada(cliente):
    cl, _ = cliente
    r = cl.post("/api/importacao/confirmar", json={"token": "x"}, headers={"origin": "https://evil.example.com"})
    assert r.status_code == 403


def test_calendario_traz_feriados_e_eventos(cliente):
    cl, info = cliente
    j = cl.get("/api/calendario", params={"de": "2027-01-01", "ate": "2027-02-28", "entidade": info["pf"]}).json()
    assert any(f["nome"].startswith("Carnaval") for f in j["feriados"])
    assert any(e["titulo"] == "Salário" for e in j["eventos"])


def test_caixa_endpoint(cliente):
    cl, info = cliente
    j = cl.get("/api/caixa", params={"entidade": info["pf"], "inicio": "2027-01-03", "dias": 30}).json()
    assert len(j["serie"]) == 30 and j["estimativa"] is True


def test_importacao_ponta_a_ponta_pela_api(cliente):
    cl, info = cliente
    from financas import db
    c = db.conectar(Path(db.caminho_db()))
    c.execute("INSERT INTO conta (entidade_id, nome, ident_externa, saldo_inicial) VALUES (?, 'Conta nova', '0001|12345', 100000)", (info["pf"],))
    cid = c.execute("SELECT MAX(id) m FROM conta").fetchone()["m"]
    c.commit(); c.close()
    r = cl.post("/api/importacao/preview", data={"conta_id": cid}, files={"arquivo": ("extrato.ofx", OFX_CONFERE.encode(), "application/octet-stream")})
    assert r.status_code == 200 and r.json()["confere"] is True
    tok = r.json()["token"]
    assert cl.post("/api/importacao/confirmar", json={"token": tok}).json()["gravadas"] == 3
    assert cl.post(f"/api/importacao/{r.json()['lote_id']}/desfazer").json()["removidas"] == 3


def test_upload_de_pdf_e_recusado(cliente):
    cl, info = cliente
    r = cl.post("/api/importacao/preview", data={"conta_id": info["conta_pf"]}, files={"arquivo": ("x.pdf", b"%PDF", "application/pdf")})
    assert r.status_code == 422


def test_simular_pela_api(cliente):
    cl, info = cliente
    r = cl.post("/api/simular", json={"entidade": info["pf"], "inicio": "2027-01-03", "dias": 60,
                                      "acoes": [{"tipo": "guardar", "data": "2027-01-08", "valor": 50000}]})
    assert r.status_code == 200 and "ok" in r.json()


def test_proposta_de_plano_e_aprovacao_pela_api(cliente):
    cl, info = cliente
    from financas import db, propostas
    c = db.conectar(Path(db.caminho_db()))
    r = propostas.criar(c, "plano", {"entidade_id": info["pf"], "nome": "N", "objetivo": "o", "acoes": [{"tipo": "guardar", "data": "2027-01-08", "descricao": "g", "valor": 10000}]}, "resumo", hoje=date(2027, 1, 3))
    c.close()
    assert cl.get("/api/propostas").json()[0]["id"] == r["id"]
    assert "plano_id" in cl.post(f"/api/propostas/{r['id']}/aprovar").json()


# ----------------------------------------------------------------------------- contexto (privacidade)
def test_contexto_n1_nao_vaza_nome_do_estabelecimento(cliente):
    from financas import db
    cl, info = cliente
    c = db.conectar(Path(db.caminho_db()))
    ctx = contexto.planejamento_contexto(c, info["pf"], date(2027, 1, 3))
    texto = json.dumps(ctx, ensure_ascii=False).upper()
    assert ctx["nivel_detalhe"] == "N1"
    assert "RESTAURANTE" not in texto and "MERCADO DEMO" not in texto and "EMPRESA DEMO" not in texto
    assert all(re.fullmatch(r"E-[0-9a-f]{6}", e["estabelecimento"]) for e in ctx["estabelecimentos"])
    assert ctx["folga_media_mensal"] > -10**9  # campos agregados presentes
    c.close()


def test_contexto_n0_nao_traz_estabelecimentos(cliente):
    from financas import db
    cl, info = cliente
    c = db.conectar(Path(db.caminho_db()))
    c.execute("INSERT INTO config (chave, valor) VALUES ('nivel_ia','N0') ON CONFLICT(chave) DO UPDATE SET valor='N0'")
    ctx = contexto.planejamento_contexto(c, info["pf"], date(2027, 1, 3))
    assert "estabelecimentos" not in ctx
    c.close()


def test_apelido_estavel_e_diferente_por_estabelecimento(cliente):
    from financas import db
    cl, info = cliente
    c = db.conectar(Path(db.caminho_db()))
    assert contexto.apelido(c, "MERCADO DEMO 123") == contexto.apelido(c, "MERCADO DEMO 456")
    assert contexto.apelido(c, "MERCADO DEMO") != contexto.apelido(c, "POSTO DEMO")
    c.close()


# ----------------------------------------------------------------------------- MCP: a IA não pode confirmar nem aprovar
def test_mcp_nao_expoe_confirmacao_nem_aprovacao():
    from financas import mcp_server
    nomes = {t.name for t in __import__("asyncio").run(mcp_server.mcp.list_tools())}
    assert {"calendario_listar", "caixa_projetar", "planejamento_contexto", "plano_simular", "extrato_preview_importacao", "proposta_criar"} <= nomes
    proibidos = {n for n in nomes if any(p in n for p in ("confirmar", "aprovar", "desfazer", "sql", "query", "executar"))}
    assert proibidos == set()


def test_mcp_preview_nao_devolve_token(tmp_path, monkeypatch):
    from financas import db, mcp_server
    dbp = tmp_path / "m.db"
    monkeypatch.setenv("FINANCAS_DB", str(dbp))
    monkeypatch.setenv("FINANCAS_DADOS", str(tmp_path))
    c = db.conectar(dbp); db.migrar(c)
    info = demo.semear(c, date(2027, 1, 3)); c.close()
    r = mcp_server.extrato_preview_importacao(info["conta_pf"], [{"data": "2027-01-02", "valor_centavos": -1000, "descricao": "TESTE"}])
    assert "token" not in r and r["linhas"] == 1


def test_mcp_leitura_usa_conexao_somente_leitura(tmp_path, monkeypatch):
    import sqlite3
    from financas import db, mcp_server
    dbp = tmp_path / "m.db"
    monkeypatch.setenv("FINANCAS_DB", str(dbp)); monkeypatch.setenv("FINANCAS_DADOS", str(tmp_path))
    c = db.conectar(dbp); db.migrar(c); c.close()
    ro = mcp_server._ro()
    with pytest.raises(sqlite3.OperationalError):
        ro.execute("INSERT INTO categoria (nome) VALUES ('x')")
    ro.close()


# ----------------------------------------------------------------------------- marcadores EVOLUIR x ROADMAP
def test_marcadores_evoluir_seguem_o_padrao_e_o_roadmap():
    raiz = Path(__file__).resolve().parents[2]
    roadmap = (raiz / "ROADMAP.md").read_text(encoding="utf-8")
    motores = set(re.findall(r"`(\w+)`", re.search(r"Motores válidos:(.*)", roadmap).group(1)))
    achados = []
    for f in (raiz / "backend" / "src" / "financas").glob("*.py"):
        for m in re.finditer(r"EVOLUIR\(([^)]*)\)", f.read_text(encoding="utf-8")):
            achados.append((f.name, m.group(1)))
    assert achados, "esperava ao menos um marcador EVOLUIR"
    for arq, conteudo in achados:
        motor, _, ver = [x.strip() for x in conteudo.partition(",")]
        assert motor in motores, f"{arq}: motor '{motor}' não está no ROADMAP"
        assert re.fullmatch(r"v\d+", ver), f"{arq}: versão inválida '{ver}'"


def test_endpoints_fase1b(cliente):
    cl, info = cliente
    assert cl.post("/api/cenario", json={"entidade": info["pf"], "inicio": "2027-01-03", "mudancas": [{"tipo": "gasto_diario", "delta": 1000}]}).json()["saldo_final_depois"] < \
        cl.post("/api/cenario", json={"entidade": info["pf"], "inicio": "2027-01-03", "mudancas": []}).json()["saldo_final_depois"]
    assert cl.post("/api/cenario", json={"entidade": 1, "inicio": "2027-01-03", "mudancas": [{"tipo": "xyz"}]}).status_code == 422
    ct = cl.get("/api/cartoes", params={"hoje": "2027-01-03"}).json()
    assert ct and ct[0]["faturas"]
    assert len(cl.get(f"/api/cartoes/{ct[0]['id']}/simular-compra", params={"data_compra": "2027-01-03", "valor_total": 10000, "parcelas": 2}).json()) == 2
    assert cl.get("/api/alertas", params={"hoje": "2027-01-03"}).json()["email_ativo"] is False
    assert cl.get("/api/previsao", params={"entidade": 1, "hoje": "2027-01-03"}).json()["baseline"]["disponivel"] is True
    z = cl.get("/api/contador/pacote", params={"entidade": 1, "ano": 2026, "mes": 12})
    assert z.status_code == 200 and z.content[:2] == b"PK"
    assert cl.post("/api/backup").json()["arquivo"].startswith("financas-")


def test_endpoints_fases2a5(cliente):
    cl, info = cliente
    a = cl.get("/api/analise", params={"entidade": 1, "de": "2026-07-01", "ate": "2027-01-03"}).json()
    assert a["gastos"]["total"] > 0 and a["mensal"] and "recorrencias" in a
    m = cl.get("/api/previsao/modelos", params={"entidade": 1}).json()
    assert m["disponivel"] and m["monte_carlo"] and any(x["tipo"] == "proprio" for x in m["modelos"])
    c = cl.get("/api/caixa/cenarios", params={"entidade": 1, "inicio": "2027-01-03", "dias": 30}).json()
    assert set(c) == {"otimista", "provavel", "pessimista"}
    d = cl.post("/api/direitos", json={"entidade": 1, "titulo": "RPV", "data_provavel": "2027-05-10", "data_min": "2027-04-01", "data_max": "2027-08-01", "valor_provavel": 100000, "valor_min": 50000, "valor_max": 120000})
    assert d.status_code == 200 and len(cl.get("/api/direitos").json()) == 1
    assert cl.post("/api/direitos", json={"entidade": 1, "titulo": "x", "data_provavel": "2027-05-10", "data_min": "2027-06-01", "data_max": "2027-08-01", "valor_provavel": 1, "valor_min": 1, "valor_max": 1}).status_code == 422
    assert cl.post("/api/categorizacao/regras", json={"padrao": "MERCADO", "categoria": "NaoExiste"}).status_code == 422
    assert cl.post("/api/categorizacao/regras", json={"padrao": "([", "categoria": "Mercado", "modo": "regex"}).status_code == 422
    assert cl.post("/api/config", json={"chave": "nivel_ia", "valor": "N9"}).status_code == 422
    assert cl.post("/api/config", json={"chave": "sal_apelidos", "valor": "x"}).status_code == 422  # chave sensível fora da lista
    assert cl.post("/api/config", json={"chave": "nivel_ia", "valor": "N0"}).status_code == 200
    assert cl.get("/api/config").json()["nivel_ia"] == "N0" and "sal_apelidos" not in cl.get("/api/config").json()
    assert cl.get("/api/planos").status_code == 200
    r = cl.post("/api/rotina", params={"hoje": "2027-01-03"}).json()
    assert "erro" not in str(r.get("eventos")) and r["backup"] in ("criado", "recente")


def test_mcp_novas_tools_e_nenhuma_perigosa():
    import asyncio
    from financas import mcp_server
    nomes = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert {"lei_consultar", "parametros_fiscais", "analise_gastos", "cenario_simular", "parcelas_comprometidas", "previsao_registrar"} <= nomes
    assert not any(p in n for n in nomes for p in ("confirmar", "aprovar", "desfazer", "sql", "capturar", "config", "backup"))
