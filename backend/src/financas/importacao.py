"""Importação de extratos: OFX/CSV -> prévia -> token -> confirmação -> (se preciso) desfazer lote.

Princípios (pesquisa 02/03):
- idempotente: chave UNIQUE por hash da transação; reimportar o mesmo arquivo não duplica;
- nada é gravado sem a conferência de saldo (saldo inicial + movimentos = saldo final do arquivo), quando o arquivo traz o saldo;
- backup do banco antes de cada gravação; "desfazer lote" remove exatamente as linhas daquele lote;
- texto de descrição é DADO (nunca instrução) e nunca vai para log/auditoria.
# EVOLUIR(carga, v2): reimportação incremental e casamento por conta via identificador do OFX; PDF por IA continua via MCP (preview).
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
import secrets
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from .db import agora, auditar, backup, pasta_dados
from .valores import reais

TOKEN_MINUTOS = 10


class ErroImportacao(ValueError):
    pass


# --------------------------------------------------------------------------- normalização
def normalizar(desc: str) -> str:
    s = unicodedata.normalize("NFKD", desc or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s.upper()).strip()


# --------------------------------------------------------------------------- OFX
_TAG = re.compile(r"<([A-Z0-9.]+)>([^<\r\n]*)")


def _ofx_data(s: str) -> date:
    s = s.strip()[:8]
    return date(int(s[0:4]), int(s[4:6]), int(s[6:8]))


def _ofx_valor(s: str) -> int:
    return reais(s.strip().replace(",", ".")) if "," in s and "." not in s else reais(s.strip())


def parse_ofx(texto: str) -> dict:
    """Parser mínimo de OFX 1.x (SGML) e 2.x (XML). Devolve transações e, se houver, o saldo final."""
    corpo = texto[texto.find("<OFX") :] if "<OFX" in texto.upper() else texto
    corpo = corpo.replace("\r", "")
    ident = []
    for tag in ("BANKID", "BRANCHID", "ACCTID", "CREDITCARD"):
        m = re.search(rf"<{tag}>([^<\n]+)", corpo)
        if m:
            ident.append(m.group(1).strip())
    transacoes = []
    for bloco in re.findall(r"<STMTTRN>(.*?)(?:</STMTTRN>|(?=<STMTTRN>)|</BANKTRANLIST>|</CCSTMTTRNRS>)", corpo, flags=re.S | re.I):
        campos = dict(_TAG.findall(bloco))
        if "DTPOSTED" not in campos or "TRNAMT" not in campos:
            raise ErroImportacao("transação OFX sem DTPOSTED/TRNAMT")
        transacoes.append({
            "data": _ofx_data(campos["DTPOSTED"]),
            "valor": _ofx_valor(campos["TRNAMT"]),
            "descricao": (campos.get("MEMO") or campos.get("NAME") or "").strip(),
            "fitid": (campos.get("FITID") or "").strip() or None,
        })
    saldo = None
    m = re.search(r"<LEDGERBAL>.*?<BALAMT>([^<\n]+).*?<DTASOF>([^<\n]+)", corpo, flags=re.S)
    if m:
        saldo = {"valor": _ofx_valor(m.group(1)), "data": _ofx_data(m.group(2))}
    if not transacoes:
        raise ErroImportacao("nenhuma transação encontrada no OFX")
    return {"ident": "|".join(ident) or None, "transacoes": transacoes, "saldo_final": saldo}


# --------------------------------------------------------------------------- CSV
def _parse_data(s: str, formato: str | None) -> date:
    s = s.strip()
    for f in ([formato] if formato else []) + ["%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%Y"]:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            continue
    raise ErroImportacao(f"data não reconhecida: {s!r}")


def parse_csv(texto: str, mapeamento: dict | None = None) -> dict:
    """CSV de banco. ``mapeamento``: {'data','descricao','valor'} ou {'data','descricao','credito','debito'} (nomes de coluna).

    Sem mapeamento, tenta adivinhar por nomes comuns. Decimal com vírgula e delimitador ; ou , são detectados.
    # EVOLUIR(carga, v2): perfis por banco (Nubank, Inter, Itaú…) com regras declarativas.
    """
    amostra = texto[:2000]
    delim = ";" if amostra.count(";") >= amostra.count(",") else ","
    leitor = csv.DictReader(io.StringIO(texto), delimiter=delim)
    if not leitor.fieldnames:
        raise ErroImportacao("CSV vazio")
    campos = {normalizar(c).lower(): c for c in leitor.fieldnames}  # sem acento: 'Histórico' -> 'historico'

    def achar(*nomes):
        for n in nomes:
            for k, orig in campos.items():
                if n in k:
                    return orig
        return None

    mp = mapeamento or {}
    c_data = mp.get("data") or achar("data", "date")
    c_desc = mp.get("descricao") or achar("descri", "histor", "memo", "lancamento", "estabelec")
    c_val = mp.get("valor") or achar("valor", "amount")
    c_cred = mp.get("credito") or (None if c_val else achar("credito"))
    c_deb = mp.get("debito") or (None if c_val else achar("debito"))
    if not c_data or not c_desc or not (c_val or c_cred or c_deb):
        raise ErroImportacao(f"não consegui identificar as colunas (data/descrição/valor) em: {list(campos)}")
    transacoes = []
    for linha in leitor:
        if not (linha.get(c_data) or "").strip():
            continue
        if c_val:
            v = reais(linha[c_val])
        else:
            cr = reais(linha[c_cred]) if (linha.get(c_cred) or "").strip() else 0
            db = reais(linha[c_deb]) if (linha.get(c_deb) or "").strip() else 0
            v = abs(cr) - abs(db)
        transacoes.append({"data": _parse_data(linha[c_data], mp.get("formato_data")), "valor": v,
                           "descricao": (linha[c_desc] or "").strip(), "fitid": None})
    if not transacoes:
        raise ErroImportacao("nenhuma transação encontrada no CSV")
    return {"ident": None, "transacoes": transacoes, "saldo_final": None}


def parse_arquivo(nome: str, conteudo: bytes, mapeamento: dict | None = None) -> dict:
    texto = None
    for enc in ("utf-8-sig", "latin-1"):
        try:
            texto = conteudo.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    ext = Path(nome).suffix.lower()
    if ext in (".ofx", ".qfx") or "<OFX" in (texto or "")[:3000].upper():
        return parse_ofx(texto)
    if ext == ".csv":
        return parse_csv(texto, mapeamento)
    raise ErroImportacao(f"formato não suportado para leitura automática: {ext or 'desconhecido'} (PDF passa pela IA via MCP)")


# --------------------------------------------------------------------------- hash e prévia
def _hash(conta_id: int, t: dict, ocorrencia: int) -> str:
    if t.get("fitid"):
        base = f"{conta_id}|fitid|{t['fitid']}"
    else:
        base = f"{conta_id}|{t['data'].isoformat()}|{t['valor']}|{normalizar(t['descricao'])}|{ocorrencia}"
    return hashlib.sha256(base.encode()).hexdigest()


def saldo_da_conta(conn, conta_id: int, ate: str | None = None) -> int:
    c = conn.execute("SELECT saldo_inicial FROM conta WHERE id=?", (conta_id,)).fetchone()
    if not c:
        raise ErroImportacao("conta inexistente")
    sql, args = "SELECT COALESCE(SUM(valor),0) s FROM transacao WHERE conta_id=?", [conta_id]
    if ate:
        sql += " AND data<=?"
        args.append(ate)
    return c["saldo_inicial"] + conn.execute(sql, args).fetchone()["s"]


def _estado_hash(conn, conta_id: int) -> str:
    r = conn.execute("SELECT COUNT(*) n, COALESCE(MAX(id),0) m FROM transacao WHERE conta_id=?", (conta_id,)).fetchone()
    return f"{r['n']}:{r['m']}"


def preview(conn, conta_id: int, parsed: dict, origem: str = "ofx", arquivo: str | None = None) -> dict:
    """Cria o lote em 'preview' (nada entra em ``transacao``). Devolve resumo + token."""
    ocorr: Counter = Counter()
    linhas = []
    for t in parsed["transacoes"]:
        chave = (t["data"], t["valor"], normalizar(t["descricao"]))
        ocorr[chave] += 1
        h = _hash(conta_id, t, ocorr[chave])
        dup = conn.execute("SELECT 1 FROM transacao WHERE hash=?", (h,)).fetchone() is not None
        linhas.append((t, h, dup))
    novas = [x for x in linhas if not x[2]]
    datas_ = [x[0]["data"] for x in linhas]
    diferenca = None
    saldo_arq = None
    if parsed.get("saldo_final"):
        saldo_arq = parsed["saldo_final"]["valor"]
        # saldo esperado na data do saldo do arquivo = saldo atual da conta + soma das novas com data <= data do saldo
        d_ref = parsed["saldo_final"]["data"]
        esperado = saldo_da_conta(conn, conta_id, d_ref.isoformat()) + sum(x[0]["valor"] for x in novas if x[0]["data"] <= d_ref)
        diferenca = esperado - saldo_arq
    token = secrets.token_hex(16)
    expira = (datetime.now() + timedelta(minutes=TOKEN_MINUTOS)).isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO lote_importacao (conta_id, origem, arquivo, periodo_ini, periodo_fim, linhas, duplicadas, saldo_final_arquivo, "
        "diferenca, status, token, token_expira, estado_hash, criado_em) VALUES (?,?,?,?,?,?,?,?,?,'preview',?,?,?,?)",
        (conta_id, origem, arquivo, min(datas_).isoformat(), max(datas_).isoformat(), len(linhas), len(linhas) - len(novas),
         saldo_arq, diferenca, token, expira, _estado_hash(conn, conta_id), agora()),
    )
    lote_id = cur.lastrowid
    conn.executemany(
        "INSERT INTO lote_linha (lote_id, data, valor, descricao, descricao_norm, fitid, hash, duplicada) VALUES (?,?,?,?,?,?,?,?)",
        [(lote_id, t["data"].isoformat(), t["valor"], t["descricao"], normalizar(t["descricao"]), t["fitid"], h, int(d)) for t, h, d in linhas],
    )
    auditar(conn, "sistema", "importacao.preview", f"lote={lote_id} linhas={len(linhas)} duplicadas={len(linhas)-len(novas)}")
    conn.commit()
    return {"lote_id": lote_id, "token": token, "linhas": len(linhas), "novas": len(novas), "duplicadas": len(linhas) - len(novas),
            "diferenca": diferenca, "confere": diferenca in (None, 0), "expira_em": expira,
            "periodo": [min(datas_).isoformat(), max(datas_).isoformat()]}


def confirmar(conn, token: str, forcar_divergencia: bool = False, dir_backup: Path | None = None) -> dict:
    lote = conn.execute("SELECT * FROM lote_importacao WHERE token=?", (token,)).fetchone()
    if not lote:
        raise ErroImportacao("token inválido")
    if lote["status"] == "aprovado":  # idempotente: confirmar de novo devolve o mesmo resultado
        return {"lote_id": lote["id"], "gravadas": conn.execute("SELECT COUNT(*) n FROM transacao WHERE lote_id=?", (lote["id"],)).fetchone()["n"], "ja_aprovado": True}
    if lote["status"] != "preview":
        raise ErroImportacao(f"lote em estado '{lote['status']}' não pode ser confirmado")
    if datetime.fromisoformat(lote["token_expira"]) < datetime.now():
        conn.execute("UPDATE lote_importacao SET status='expirado' WHERE id=?", (lote["id"],))
        conn.commit()
        raise ErroImportacao("token expirado; gere uma nova prévia")
    if _estado_hash(conn, lote["conta_id"]) != lote["estado_hash"]:
        raise ErroImportacao("o estado da conta mudou desde a prévia; gere uma nova prévia")
    if lote["diferenca"] not in (None, 0) and not forcar_divergencia:
        conn.execute("UPDATE lote_importacao SET status='divergente' WHERE id=?", (lote["id"],))
        conn.commit()
        raise ErroImportacao(f"saldo não confere (diferença de {lote['diferenca']} centavos); explique a diferença antes de aprovar")
    destino = (dir_backup or pasta_dados() / "backups") / f"antes-lote-{lote['id']}.db"
    backup(conn, destino)
    gravadas = 0
    try:
        for ln in conn.execute("SELECT * FROM lote_linha WHERE lote_id=? AND duplicada=0", (lote["id"],)).fetchall():
            cur = conn.execute(
                "INSERT OR IGNORE INTO transacao (conta_id, data, valor, descricao, descricao_norm, fitid, hash, lote_id) VALUES (?,?,?,?,?,?,?,?)",
                (lote["conta_id"], ln["data"], ln["valor"], ln["descricao"], ln["descricao_norm"], ln["fitid"], ln["hash"], lote["id"]),
            )
            gravadas += cur.rowcount
        conn.execute("UPDATE lote_importacao SET status='aprovado', aprovado_em=?, backup_path=? WHERE id=?", (agora(), str(destino), lote["id"]))
        auditar(conn, "dono", "importacao.confirmar", f"lote={lote['id']} gravadas={gravadas}")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {"lote_id": lote["id"], "gravadas": gravadas, "backup": str(destino)}


def desfazer(conn, lote_id: int) -> dict:
    """Remove exatamente as transações do lote (e as baixas de eventos ligadas a elas)."""
    lote = conn.execute("SELECT * FROM lote_importacao WHERE id=?", (lote_id,)).fetchone()
    if not lote or lote["status"] != "aprovado":
        raise ErroImportacao("só é possível desfazer um lote aprovado")
    ids = [r["id"] for r in conn.execute("SELECT id FROM transacao WHERE lote_id=?", (lote_id,)).fetchall()]
    if ids:
        marca = ",".join("?" * len(ids))
        conn.execute(f"UPDATE evento_esperado SET status='prevista', transacao_id=NULL WHERE transacao_id IN ({marca})", ids)
        conn.execute(f"DELETE FROM transacao WHERE id IN ({marca})", ids)
    conn.execute("UPDATE lote_importacao SET status='desfeito', token=NULL WHERE id=?", (lote_id,))
    auditar(conn, "dono", "importacao.desfazer", f"lote={lote_id} removidas={len(ids)}")
    conn.commit()
    return {"lote_id": lote_id, "removidas": len(ids)}


def processar_pasta(conn, pasta: Path, auto_aprovar: bool = True) -> list[dict]:
    """Lê OFX/CSV de uma pasta monitorada. Aprova sozinho só se a conta for identificada E o saldo conferir.

    Arquivos processados vão para ``processados/``; o que precisa de decisão fica como prévia pendente.
    """
    resultados = []
    pasta = Path(pasta)
    (pasta / "processados").mkdir(parents=True, exist_ok=True)
    for arq in sorted(p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() in (".ofx", ".qfx", ".csv")):
        try:
            parsed = parse_arquivo(arq.name, arq.read_bytes())
            conta = None
            if parsed["ident"]:
                conta = conn.execute("SELECT id FROM conta WHERE ident_externa=?", (parsed["ident"],)).fetchone()
            if not conta:
                resultados.append({"arquivo": arq.name, "situacao": "conta_nao_identificada"})
                continue
            prev = preview(conn, conta["id"], parsed, origem=arq.suffix.lower().strip("."), arquivo=arq.name)
            if auto_aprovar and prev["confere"] and prev["diferenca"] == 0:
                r = confirmar(conn, prev["token"])
                resultados.append({"arquivo": arq.name, "situacao": "aprovado", **r})
            else:
                resultados.append({"arquivo": arq.name, "situacao": "previa_pendente", "lote_id": prev["lote_id"], "confere": prev["confere"]})
            arq.rename(pasta / "processados" / arq.name)
        except ErroImportacao as e:
            resultados.append({"arquivo": arq.name, "situacao": "erro", "motivo": str(e)})
    return resultados
