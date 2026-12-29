"""API local (FastAPI). Escuta só em 127.0.0.1; valida Host e Origin (defesa contra DNS rebinding).

# EVOLUIR(mcp, v2): token local por sessão e CSRF explícito se a API passar a aceitar mais de um cliente.
"""
from __future__ import annotations

import os
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import analise, automacao, backup, cartao, caixa, categorizacao, contador, contexto, datas, direitos, importacao, mcp_lei, notificacao, parametros, previsao, propostas, regras, simulador
from .db import conectar, migrar, pasta_dados

class Acao(BaseModel):
    tipo: str
    data: date
    data_fim: date | None = None
    valor: int | None = None
    economia: int | None = None
    no_caixa: bool = True
    ativa: bool = True


class Simular(BaseModel):
    entidade: int
    inicio: date
    dias: int = 120
    acoes: list[Acao]


class Token(BaseModel):
    token: str
    forcar_divergencia: bool = False


class Mudanca(BaseModel):
    tipo: str
    delta: int | None = None
    data: date | None = None
    valor: int | None = None
    dia: int | None = None
    meses: int = 12


class Cenario(BaseModel):
    entidade: int
    inicio: date
    dias: int = 120
    mudancas: list[Mudanca]


class NovoDireito(BaseModel):
    entidade: int
    titulo: str
    data_provavel: date
    data_min: date
    data_max: date
    valor_provavel: int
    valor_min: int
    valor_max: int
    fonte: str | None = None


class NovaRegraCat(BaseModel):
    padrao: str
    categoria: str
    modo: str = "contem"
    entidade: int | None = None
    sinal: str | None = None


class Cfg(BaseModel):
    chave: str
    valor: str


CHAVES_CFG = {"nivel_ia", "saldo_minimo", "limiar_caixa_apertado", "email_ativo", "email_destino", "email_remetente", "email_smtp", "email_porta"}


class NovoCartao(BaseModel):
    entidade: int
    nome: str
    dia_fechamento: int
    dia_vencimento: int
    limite: int | None = None


class NovaCompra(BaseModel):
    cartao_id: int
    descricao: str
    data_compra: date
    valor_total: int
    parcelas: int


HOSTS_OK = {"127.0.0.1", "localhost", "[::1]", "testserver"}


def criar_app(caminho_db: str | Path | None = None, pasta_front: Path | None = None) -> FastAPI:
    app = FastAPI(title="Controle financeiro local", docs_url=None, redoc_url=None)

    def conn():
        c = conectar(caminho_db)
        migrar(c)
        return c

    @app.middleware("http")
    async def so_local(request: Request, call_next):
        host = (request.headers.get("host") or "").rsplit(":", 1)[0] if not (request.headers.get("host") or "").startswith("[") else "[::1]"
        if host not in HOSTS_OK:
            return JSONResponse({"erro": "host não permitido"}, status_code=403)
        origem = request.headers.get("origin")
        if origem and request.method not in ("GET", "HEAD"):
            h = origem.split("://", 1)[-1].rsplit(":", 1)[0]
            if h not in HOSTS_OK:
                return JSONResponse({"erro": "origem não permitida"}, status_code=403)
        resp = await call_next(request)
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    def rows(q):
        return [dict(r) for r in q]

    @app.get("/api/saude")
    def saude():
        c = conn()
        try:
            import os
            hoje = os.environ.get("FINANCAS_HOJE") or date.today().isoformat()  # FINANCAS_HOJE só para a demonstração
            return {"ok": True, "hoje": hoje, "entidades": rows(c.execute("SELECT id, tipo, nome FROM entidade")), "nivel_ia": contexto.nivel(c)}
        finally:
            c.close()

    @app.get("/api/contas")
    def contas():
        c = conn()
        try:
            return rows(c.execute("SELECT id, entidade_id, nome, tipo FROM conta WHERE ativa=1"))
        finally:
            c.close()

    @app.get("/api/calendario")
    def calendario(de: date, ate: date, entidade: int | None = None):
        c = conn()
        try:
            extras = regras.extras_locais(c)
            evs = rows(regras.listar_eventos(c, de, ate, entidade))
            fer = []
            d = de
            while d <= ate:
                nome = datas.feriado(d, "bancario", extras)
                if nome:
                    fer.append({"data": d.isoformat(), "nome": nome})
                d += timedelta(days=1)
            return {"eventos": evs, "feriados": fer}
        finally:
            c.close()

    @app.get("/api/caixa")
    def get_caixa(entidade: int, inicio: date, dias: int = 90):
        c = conn()
        try:
            serie = caixa.projetar(c, entidade, inicio, dias)
            return {
                "serie": [{**p, "data": p["data"].isoformat()} for p in serie],
                "dias_criticos": [{k: (v.isoformat() if isinstance(v, date) else v) for k, v in x.items()} for x in caixa.dias_criticos(serie)],
                "livre_hoje": {k: (v.isoformat() if isinstance(v, date) else v) for k, v in caixa.livre_hoje(c, entidade, inicio).items()},
                "estimativa": True,
            }
        finally:
            c.close()

    @app.post("/api/simular")
    def simular(corpo: Simular):
        c = conn()
        try:
            v = simulador.validar_plano(c, corpo.entidade, [a.model_dump() for a in corpo.acoes], corpo.inicio, corpo.dias)
            return _json_seguro(v)
        finally:
            c.close()

    @app.get("/api/contexto")
    def get_contexto(entidade: int, hoje: date):
        c = conn()
        try:
            return contexto.planejamento_contexto(c, entidade, hoje)
        finally:
            c.close()

    # --------------------------------------------------------------- importação (confirmação é SEMPRE do dono, aqui)
    @app.post("/api/importacao/preview")
    async def importacao_preview(conta_id: int = Form(...), arquivo: UploadFile = File(...)):
        c = conn()
        try:
            conteudo = await arquivo.read()
            if len(conteudo) > 20_000_000:
                raise HTTPException(413, "arquivo grande demais")
            parsed = importacao.parse_arquivo(arquivo.filename or "", conteudo)
            return importacao.preview(c, conta_id, parsed, origem=Path(arquivo.filename or "x").suffix.strip(".").lower() or "ofx", arquivo=arquivo.filename)
        except importacao.ErroImportacao as e:
            raise HTTPException(422, str(e))
        finally:
            c.close()

    @app.post("/api/importacao/confirmar")
    def importacao_confirmar(corpo: Token):
        c = conn()
        try:
            return importacao.confirmar(c, corpo.token, corpo.forcar_divergencia)
        except importacao.ErroImportacao as e:
            raise HTTPException(409, str(e))
        finally:
            c.close()

    @app.post("/api/importacao/{lote_id}/desfazer")
    def importacao_desfazer(lote_id: int):
        c = conn()
        try:
            return importacao.desfazer(c, lote_id)
        except importacao.ErroImportacao as e:
            raise HTTPException(409, str(e))
        finally:
            c.close()

    @app.get("/api/lotes")
    def lotes():
        c = conn()
        try:
            return rows(c.execute("SELECT id, conta_id, origem, arquivo, periodo_ini, periodo_fim, linhas, duplicadas, diferenca, status, criado_em FROM lote_importacao ORDER BY id DESC"))
        finally:
            c.close()

    # --------------------------------------------------------------- propostas
    @app.get("/api/propostas")
    def listar_propostas(status: str = "pendente"):
        c = conn()
        try:
            return rows(c.execute("SELECT id, tipo, resumo, status, criado_por, criado_em, payload FROM proposta WHERE status=? ORDER BY id DESC", (status,)))
        finally:
            c.close()

    @app.post("/api/propostas/{pid}/aprovar")
    def aprovar(pid: int, forcar: bool = False):
        c = conn()
        try:
            return propostas.aprovar(c, pid, forcar)
        except propostas.ErroProposta as e:
            raise HTTPException(409, str(e))
        finally:
            c.close()

    @app.post("/api/propostas/{pid}/rejeitar")
    def rejeitar(pid: int):
        c = conn()
        try:
            propostas.rejeitar(c, pid)
            return {"ok": True}
        except propostas.ErroProposta as e:
            raise HTTPException(409, str(e))
        finally:
            c.close()

    @app.get("/api/regras")
    def listar_regras():
        c = conn()
        try:
            return rows(c.execute("SELECT codigo, versao, titulo, tipo, parametros, vigencia_inicio, vigencia_fim, fonte, status FROM regra ORDER BY codigo, versao"))
        finally:
            c.close()

    # --------------------------------------------------------------- E se?, cartão, contador, alertas, previsão, backup
    @app.post("/api/cenario")
    def cenario_ep(corpo: Cenario):
        c = conn()
        try:
            return _json_seguro(simulador.cenario(c, corpo.entidade, corpo.inicio, [m.model_dump(exclude_none=True) for m in corpo.mudancas], corpo.dias))
        except ValueError as e:
            raise HTTPException(422, str(e))
        finally:
            c.close()

    @app.get("/api/cartoes")
    def cartoes(hoje: date):
        c = conn()
        try:
            out = []
            for k in c.execute("SELECT * FROM cartao WHERE ativo=1"):
                f = cartao.faturas_futuras(c, k["id"], hoje, 12)
                out.append({**dict(k), "faturas": [{"mes": f"{a:04d}-{m:02d}", "valor": v} for (a, m), v in f.items()]})
            return out
        finally:
            c.close()

    @app.post("/api/cartoes")
    def novo_cartao(corpo: NovoCartao):
        c = conn()
        try:
            cur = c.execute("INSERT INTO cartao (entidade_id, nome, dia_fechamento, dia_vencimento, limite) VALUES (?,?,?,?,?)",
                            (corpo.entidade, corpo.nome, corpo.dia_fechamento, corpo.dia_vencimento, corpo.limite))
            c.commit()
            return {"id": cur.lastrowid}
        except Exception as e:
            raise HTTPException(422, str(e))
        finally:
            c.close()

    @app.post("/api/compras-parceladas")
    def nova_compra(corpo: NovaCompra, hoje: date):
        c = conn()
        try:
            cid = cartao.cadastrar_compra(c, corpo.cartao_id, corpo.descricao, corpo.data_compra, corpo.valor_total, corpo.parcelas)
            cartao.gerar_eventos_fatura(c, hoje)
            return {"id": cid}
        except Exception as e:
            raise HTTPException(422, str(e))
        finally:
            c.close()

    @app.get("/api/cartoes/{cid}/simular-compra")
    def simular_compra(cid: int, data_compra: date, valor_total: int, parcelas: int):
        c = conn()
        try:
            return cartao.simular_compra(c, cid, data_compra, valor_total, parcelas)
        finally:
            c.close()

    @app.get("/api/contador/resumo")
    def contador_resumo(entidade: int, ano: int):
        c = conn()
        try:
            return contador.resumo_anual(c, entidade, ano)
        finally:
            c.close()

    @app.get("/api/contador/pacote")
    def contador_pacote(entidade: int, ano: int, mes: int):
        c = conn()
        try:
            arq = contador.pacote_mes(c, entidade, ano, mes, pasta_dados() / "exports")
            return FileResponse(arq, filename=arq.name, media_type="application/zip")
        finally:
            c.close()

    @app.get("/api/alertas")
    def alertas(hoje: date):
        c = conn()
        try:
            return {"alertas": notificacao.alertas_do_dia(c, hoje), "email_ativo": notificacao.email_ativo(c)}
        finally:
            c.close()

    @app.get("/api/previsao")
    def previsao_ep(entidade: int, hoje: date):
        c = conn()
        try:
            return {"baseline": previsao.previsao_baseline_proximo_mes(c, entidade, hoje),
                    "placar": previsao.placar(c, f"despesa_mensal:{entidade}", previsao.despesa_mensal(c, entidade))}
        finally:
            c.close()

    @app.post("/api/backup")
    def fazer_backup():
        c = conn()
        try:
            return {"arquivo": backup.fazer_backup(c, pasta_dados() / "backups").name}
        finally:
            c.close()

    # --------------------------------------------------------------- fases 2–5
    @app.get("/api/analise")
    def analise_ep(entidade: int, de: date, ate: date):
        c = conn()
        try:
            return {"gastos": analise.gastos_por_categoria(c, entidade, de, ate), "recebimentos": analise.recebimentos(c, entidade, de, ate),
                    "mensal": analise.serie_mensal(c, entidade, de, ate), "top": analise.top_estabelecimentos(c, entidade, de, ate),
                    "recorrencias": categorizacao.detectar_recorrencias(c, entidade), "anomalias": categorizacao.detectar_anomalias(c, entidade),
                    "sugestoes": [{k: v for k, v in x.items() if k != "transacoes"} | {"n": len(x["transacoes"])} for x in categorizacao.sugerir_por_historico(c)],
                    "sem_categoria": c.execute("SELECT COUNT(*) n FROM transacao t JOIN conta k ON k.id=t.conta_id WHERE k.entidade_id=? AND t.categoria_id IS NULL", (entidade,)).fetchone()["n"]}
        finally:
            c.close()

    @app.get("/api/categorias")
    def categorias():
        c = conn()
        try:
            return rows(c.execute("SELECT id, nome, tipo FROM categoria ORDER BY nome"))
        finally:
            c.close()

    @app.post("/api/categorizacao/regras")
    def nova_regra_cat(corpo: NovaRegraCat):
        c = conn()
        try:
            cat = c.execute("SELECT id FROM categoria WHERE nome=?", (corpo.categoria,)).fetchone()
            if not cat:
                raise HTTPException(422, "categoria inexistente")
            try:
                rid = categorizacao.criar_regra(c, corpo.padrao, cat["id"], corpo.modo, corpo.entidade, corpo.sinal)
            except Exception as e:
                raise HTTPException(422, f"regra inválida: {e}")
            return {"regra_id": rid, "aplicadas": categorizacao.aplicar_regras(c)}
        finally:
            c.close()

    @app.post("/api/categorizacao/aplicar-sugestoes")
    def aplicar_sug():
        c = conn()
        try:
            return {"aplicadas": categorizacao.aplicar_sugestoes(c, categorizacao.sugerir_por_historico(c))}
        finally:
            c.close()

    @app.get("/api/previsao/modelos")
    def previsao_modelos(entidade: int):
        c = conn()
        try:
            serie = list(previsao.despesa_mensal(c, entidade).values())
            if len(serie) < 8:
                return {"disponivel": False, "motivo": "menos de 8 meses de histórico para backtest", "meses": len(serie)}
            fluxos = previsao.fluxo_mensal_liquido(c, entidade)
            from .caixa import saldo_atual
            hoje = date.fromisoformat(os.environ.get("FINANCAS_HOJE") or date.today().isoformat())
            mc = previsao.monte_carlo_saldo(saldo_atual(c, entidade, hoje), fluxos, 6) if len(fluxos) >= 6 else None
            return {"disponivel": True, "modelos": previsao.avaliar_modelos(serie), "monte_carlo": mc}
        finally:
            c.close()

    @app.get("/api/caixa/cenarios")
    def caixa_cenarios(entidade: int, inicio: date, dias: int = 180):
        c = conn()
        try:
            return {k: [{"data": p["data"].isoformat(), "saldo": p["saldo"]} for p in caixa.projetar(c, entidade, inicio, dias, cenario=k)] for k in ("otimista", "provavel", "pessimista")}
        finally:
            c.close()

    @app.get("/api/direitos")
    def direitos_ep(entidade: int | None = None):
        c = conn()
        try:
            q = "SELECT * FROM evento_esperado WHERE incerteza='estimada_faixa' AND status IN ('prevista','confirmada')" + (" AND entidade_id=?" if entidade else "")
            return [{**dict(r), "cenarios": direitos.cenarios(r)} for r in c.execute(q, (entidade,) if entidade else ())]
        finally:
            c.close()

    @app.post("/api/direitos")
    def novo_direito(corpo: NovoDireito):
        c = conn()
        try:
            return {"id": direitos.cadastrar(c, corpo.entidade, corpo.titulo, corpo.data_provavel, corpo.data_min, corpo.data_max, corpo.valor_provavel, corpo.valor_min, corpo.valor_max, corpo.fonte)}
        except ValueError as e:
            raise HTTPException(422, str(e))
        finally:
            c.close()

    @app.get("/api/planos")
    def planos():
        c = conn()
        try:
            return [{**dict(p), "acoes": rows(c.execute("SELECT * FROM acao_planejada WHERE plano_id=? ORDER BY data", (p["id"],)))} for p in c.execute("SELECT * FROM plano ORDER BY id DESC")]
        finally:
            c.close()

    @app.get("/api/parametros")
    def parametros_ep(hoje: date):
        c = conn()
        try:
            return {"parametros": parametros.listar(c), "pendentes": parametros.pendentes(c, hoje)}
        finally:
            c.close()

    @app.get("/api/config")
    def get_config():
        c = conn()
        try:
            return {r["chave"]: r["valor"] for r in c.execute("SELECT chave, valor FROM config") if r["chave"] in CHAVES_CFG}
        finally:
            c.close()

    @app.post("/api/config")
    def set_config(corpo: Cfg):
        c = conn()
        try:
            if corpo.chave not in CHAVES_CFG:
                raise HTTPException(422, "chave de configuração não permitida")
            if corpo.chave == "nivel_ia" and corpo.valor not in ("N0", "N1", "N2"):
                raise HTTPException(422, "nível inválido")
            from .db import cfg_set, auditar
            cfg_set(c, corpo.chave, corpo.valor)
            auditar(c, "dono", "config.alterar", f"chave={corpo.chave}")  # sem o valor
            c.commit()
            return {"ok": True}
        finally:
            c.close()

    @app.post("/api/rotina")
    def rotina(hoje: date):
        c = conn()
        try:
            return _json_seguro(automacao.rotina_diaria(c, hoje, pasta_dados() / "entrada"))
        finally:
            c.close()

    @app.get("/api/leis")
    def leis(referencia: str):
        c = conn()
        try:
            return mcp_lei.consultar(c, referencia)
        finally:
            c.close()

    # --------------------------------------------------------------- front estático (se já compilado)
    pasta = pasta_front or Path(__file__).resolve().parents[3] / "frontend" / "dist"
    if pasta.exists():
        app.mount("/assets", StaticFiles(directory=pasta / "assets"), name="assets") if (pasta / "assets").exists() else None

        @app.get("/")
        def raiz():
            return FileResponse(pasta / "index.html")

    return app


def _json_seguro(o):
    import json
    return json.loads(json.dumps(o, default=lambda x: x.isoformat() if isinstance(x, date) else str(x)))


app = criar_app()
