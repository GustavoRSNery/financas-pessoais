"""Pacote para o contador e preparo do IR: CSVs do mês e resumo anual por categoria. Só leitura, sem inventar classificação fiscal.

# EVOLUIR(contador, v2): ficha de bens/dívidas e checklist de informe de rendimentos | gatilho: janeiro | aceite: pacote cobre as fichas do programa da Receita
# EVOLUIR(contador, v3): marcar despesas dedutíveis (saúde, educação) por regra validada | gatilho: regra conferida por contador | aceite: fonte e vigência na regra
"""
from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path


def _csv(cab, linhas) -> str:
    b = io.StringIO()
    w = csv.writer(b, delimiter=";")
    w.writerow(cab)
    w.writerows(linhas)
    return b.getvalue()


def _brl(c: int) -> str:
    return f"{c/100:.2f}".replace(".", ",")


def resumo_anual(conn, entidade_id: int, ano: int) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT COALESCE(c.nome,'SEM CATEGORIA') categoria, COALESCE(c.tipo,'indefinida') tipo, "
        "SUM(CASE WHEN t.valor>0 THEN t.valor ELSE 0 END) entradas, SUM(CASE WHEN t.valor<0 THEN -t.valor ELSE 0 END) saidas, COUNT(*) n "
        "FROM transacao t JOIN conta k ON k.id=t.conta_id LEFT JOIN categoria c ON c.id=t.categoria_id "
        "WHERE k.entidade_id=? AND substr(t.data,1,4)=? AND t.transferencia_propria=0 GROUP BY 1,2 ORDER BY 1", (entidade_id, str(ano)))]


def pacote_mes(conn, entidade_id: int, ano: int, mes: int, destino: Path) -> Path:
    mm = f"{ano:04d}-{mes:02d}"
    tx = conn.execute(
        "SELECT t.data, t.descricao, t.valor, COALESCE(c.nome,'') cat, k.nome conta FROM transacao t JOIN conta k ON k.id=t.conta_id "
        "LEFT JOIN categoria c ON c.id=t.categoria_id WHERE k.entidade_id=? AND substr(t.data,1,7)=? ORDER BY t.data, t.id", (entidade_id, mm)).fetchall()
    pend = [r for r in tx if not r["cat"]]
    ev = conn.execute("SELECT data_prevista, titulo, direcao, valor, status FROM evento_esperado WHERE entidade_id=? AND substr(data_prevista,1,7)=? ORDER BY data_prevista", (entidade_id, mm)).fetchall()
    resumo = [r for r in resumo_anual(conn, entidade_id, ano)]
    destino.mkdir(parents=True, exist_ok=True)
    arq = destino / f"pacote-contador-{entidade_id}-{mm}.zip"
    with zipfile.ZipFile(arq, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("lancamentos.csv", _csv(["data", "descricao", "valor", "categoria", "conta"], [[r["data"], r["descricao"], _brl(r["valor"]), r["cat"], r["conta"]] for r in tx]))
        z.writestr("pendencias_sem_categoria.csv", _csv(["data", "descricao", "valor"], [[r["data"], r["descricao"], _brl(r["valor"])] for r in pend]))
        z.writestr("obrigacoes_e_recebimentos.csv", _csv(["data", "titulo", "direcao", "valor", "status"], [[r["data_prevista"], r["titulo"], r["direcao"], _brl(r["valor"]) if r["valor"] is not None else "", r["status"]] for r in ev]))
        z.writestr(f"resumo_{ano}_por_categoria.csv", _csv(["categoria", "tipo", "entradas", "saidas", "lancamentos"], [[r["categoria"], r["tipo"], _brl(r["entradas"]), _brl(r["saidas"]), r["n"]] for r in resumo]))
        z.writestr("LEIAME.txt", f"Pacote de {mm}. {len(tx)} lançamentos, {len(pend)} sem categoria. Valores em reais; saídas negativas em lancamentos.csv.\n"
                   "Datas e valores de obrigações são estimativas até conferência. Este pacote não classifica nada para fins fiscais.\n")
    return arq
