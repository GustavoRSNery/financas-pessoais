@echo off
cd /d "%~dp0backend"
set FINANCAS_DADOS=%~dp0dados
uv run python -m financas.cli demo
start "" http://127.0.0.1:8750
uv run python -m financas.cli serve --demo
