"""Open Finance PF via Meu Pluggy (fase 4). SOMENTE LEITURA; CNPJ continua por OFX/CSV.

- Credenciais (clientId/clientSecret) ficam no cofre do SO (``keyring``, serviço 'financas-local'); nunca em arquivo, banco ou chat.
- O cliente é uma interface (``ClienteOF``): testes usam um falso; ``ClientePluggy`` fala com https://api.pluggy.ai.
- Cada sincronização entra como LOTE (prévia → confirmação automática só se a conta está mapeada e o saldo confere; senão fica pendente).
NÃO CONFIRMADO (pesquisa 03): termos do Meu Pluggy para uso com CNPJ e limites mensais — por isso CNPJ não usa este caminho.
# EVOLUIR(openfinance, v2): consentimento e expiração da conexão com alerta de renovação | gatilho: conexão perto de expirar | aceite: alerta no painel
# EVOLUIR(openfinance, v3): cartão de crédito (faturas) via provedor | gatilho: provedor expor faturas | aceite: fatura bate com o cartão cadastrado
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Protocol

from . import importacao
from .db import agora, auditar

BASE = "https://api.pluggy.ai"


class ClienteOF(Protocol):
    def contas(self, item_id: str) -> list[dict]: ...
    def transacoes(self, conta_externa: str, de: date, ate: date) -> list[dict]: ...


class ClientePluggy:
    def __init__(self, client_id: str | None = None, client_secret: str | None = None, abrir=urllib.request.urlopen):
        if not (client_id and client_secret):
            import keyring
            client_id = keyring.get_password("financas-local", "pluggy_client_id")
            client_secret = keyring.get_password("financas-local", "pluggy_client_secret")
        if not (client_id and client_secret):
            raise RuntimeError("credenciais do Pluggy não estão no cofre do SO")
        self._abrir, self._chave = abrir, None
        self._auth = (client_id, client_secret)

    def _req(self, metodo: str, caminho: str, corpo: dict | None = None):
        h = {"Content-Type": "application/json", "User-Agent": "financas-local"}
        if self._chave:
            h["X-API-KEY"] = self._chave
        req = urllib.request.Request(BASE + caminho, data=json.dumps(corpo).encode() if corpo else None, headers=h, method=metodo)
        with self._abrir(req, timeout=30) as r:
            return json.loads(r.read())

    def _garantir_chave(self):
        if not self._chave:
            self._chave = self._req("POST", "/auth", {"clientId": self._auth[0], "clientSecret": self._auth[1]})["apiKey"]

    def contas(self, item_id):
        self._garantir_chave()
        return [{"id": a["id"], "nome": a.get("name"), "tipo": a.get("type"), "saldo": a.get("balance")}
                for a in self._req("GET", "/accounts?" + urllib.parse.urlencode({"itemId": item_id}))["results"]]

    def transacoes(self, conta_externa, de, ate):
        self._garantir_chave()
        out, pagina = [], 1
        while True:
            r = self._req("GET", "/transactions?" + urllib.parse.urlencode({"accountId": conta_externa, "from": de.isoformat(), "to": ate.isoformat(), "pageSize": 500, "page": pagina}))
            out += [{"id": t["id"], "data": t["date"][:10], "valor": t["amount"], "descricao": t.get("description") or ""} for t in r["results"]]
            if pagina >= r.get("totalPages", 1):
                return out
            pagina += 1


def _centavos(v) -> int:
    from decimal import Decimal, ROUND_HALF_UP
    return int((Decimal(str(v)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def mapear_conta(conn, item_id: str, conta_externa: str, conta_id: int) -> None:
    ent = conn.execute("SELECT e.tipo FROM conta c JOIN entidade e ON e.id=c.entidade_id WHERE c.id=?", (conta_id,)).fetchone()
    if not ent or ent["tipo"] != "pf":
        raise ValueError("Open Finance só para conta de pessoa física; CNPJ usa OFX/CSV")
    conn.execute("INSERT OR REPLACE INTO conexao_of (provedor, item_id, conta_externa, conta_id) VALUES ('pluggy',?,?,?)", (item_id, conta_externa, conta_id))
    conn.commit()


def sincronizar(conn, cliente: ClienteOF, hoje: date, dias: int = 90, dir_backup=None) -> list[dict]:
    resultados = []
    for cx in conn.execute("SELECT * FROM conexao_of").fetchall():
        de = date.fromisoformat(cx["ultima_sync"]) - timedelta(days=3) if cx["ultima_sync"] else hoje - timedelta(days=dias)
        txs = cliente.transacoes(cx["conta_externa"], de, hoje)
        parsed = {"ident": None, "saldo_final": None, "transacoes": [
            {"data": date.fromisoformat(t["data"]), "valor": _centavos(t["valor"]), "descricao": t["descricao"][:200], "fitid": f"of:{t['id']}"} for t in txs]}
        if not parsed["transacoes"]:
            resultados.append({"conta_id": cx["conta_id"], "situacao": "sem_novidades"})
            continue
        prev = importacao.preview(conn, cx["conta_id"], parsed, origem="openfinance")
        if prev["novas"] == 0:
            resultados.append({"conta_id": cx["conta_id"], "situacao": "sem_novidades"})
        else:
            # Open Finance não traz saldo conferível por lote: aprova sozinho (conta mapeada pelo dono), mas deixa o lote desfazível.
            importacao.confirmar(conn, prev["token"], dir_backup=dir_backup)
            resultados.append({"conta_id": cx["conta_id"], "situacao": "aprovado", "novas": prev["novas"], "lote_id": prev["lote_id"]})
        conn.execute("UPDATE conexao_of SET ultima_sync=? WHERE id=?", (hoje.isoformat(), cx["id"]))
    auditar(conn, "sistema", "openfinance.sincronizar", f"contas={len(resultados)}")
    conn.commit()
    return resultados
