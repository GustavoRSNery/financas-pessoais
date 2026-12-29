"""Linha de comando: ``python -m financas.cli <init|demo|serve|pasta|mcp>``."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import db, demo, importacao, regras


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="financas")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="cria/migra o banco real e instala categorias e modelos de regra")
    d = sub.add_parser("demo", help="cria um banco SEPARADO com dados fictícios (dados/demo.db)")
    d.add_argument("--db", default=None)
    s = sub.add_parser("serve", help="sobe o painel em 127.0.0.1")
    s.add_argument("--porta", type=int, default=8750)
    s.add_argument("--demo", action="store_true", help="usa o banco de demonstração")
    p = sub.add_parser("pasta", help="processa OFX/CSV de uma pasta monitorada")
    p.add_argument("pasta")
    r = sub.add_parser("rotina", help="rotina diária autônoma (eventos, pasta, categorização, conciliação, alertas, e-mail, backup)")
    r.add_argument("--hoje", default=None)
    sub.add_parser("agendar", help="mostra (não executa) o comando para agendar a rotina no Agendador de Tarefas do Windows")
    lc = sub.add_parser("lei-capturar", help="captura um trecho de lei de domínio oficial para o cache")
    lc.add_argument("url"); lc.add_argument("referencia"); lc.add_argument("--trecho", default=None)
    of = sub.add_parser("of-sync", help="sincroniza Open Finance PF (credenciais do cofre do SO)")
    of.add_argument("--hoje", default=None)
    sub.add_parser("backup", help="cria backup com rodízio e verificação")
    sub.add_parser("mcp", help="servidor MCP (stdio) para a sua IA")
    a = ap.parse_args(argv)

    if a.cmd == "init":
        c = db.conectar()
        db.migrar(c)
        demo.instalar_categorias(c)
        regras.instalar_modelos(c)
        print(f"banco pronto em {db.caminho_db()} (versão {db.versao(c)})")
    elif a.cmd == "demo":
        caminho = Path(a.db) if a.db else db.pasta_dados() / "demo.db"
        if caminho.exists():
            caminho.unlink()
        c = db.conectar(caminho)
        db.migrar(c)
        print("demonstração criada:", demo.semear(c), "->", caminho)
    elif a.cmd == "serve":
        import os
        import uvicorn
        if a.demo:
            os.environ["FINANCAS_DB"] = str(db.pasta_dados() / "demo.db")
            os.environ["FINANCAS_HOJE"] = "2027-01-03"  # data fictícia da demonstração
        uvicorn.run("financas.api:app", host="127.0.0.1", port=a.porta)
    elif a.cmd == "pasta":
        c = db.conectar()
        db.migrar(c)
        for r in importacao.processar_pasta(c, Path(a.pasta)):
            print(r)
    elif a.cmd == "rotina":
        from datetime import date as _d
        from . import automacao
        c = db.conectar(); db.migrar(c)
        rel = automacao.rotina_diaria(c, _d.fromisoformat(a.hoje) if a.hoje else _d.today(), db.pasta_dados() / "entrada")
        print({k: v for k, v in rel.items() if k != "alertas_lista"}, f"| alertas: {len(rel['alertas_lista'])}")
    elif a.cmd == "agendar":
        print('schtasks /Create /SC DAILY /ST 07:30 /TN "Financas rotina" /TR "cmd /c cd /d <PASTA_DO_PROJETO>\\backend && uv run python -m financas.cli rotina"')
    elif a.cmd == "lei-capturar":
        from . import mcp_lei
        c = db.conectar(); db.migrar(c)
        print(mcp_lei.capturar(c, a.url, a.referencia, trecho_regex=a.trecho))
    elif a.cmd == "of-sync":
        from datetime import date as _d
        from . import openfinance
        c = db.conectar(); db.migrar(c)
        print(openfinance.sincronizar(c, openfinance.ClientePluggy(), _d.fromisoformat(a.hoje) if a.hoje else _d.today()))
    elif a.cmd == "backup":
        from . import backup
        c = db.conectar()
        print("backup criado:", backup.fazer_backup(c, db.pasta_dados() / "backups"))
    elif a.cmd == "mcp":
        from .mcp_server import main as mcp_main
        mcp_main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
