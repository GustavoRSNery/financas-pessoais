# Finanças.local

Controle financeiro pessoal (PF + CNPJ) 100% local: FastAPI + SQLite + painel React, servido só em `127.0.0.1`. Sem login (uso local, dados do próprio dono). A IA entra por MCP e só **propõe**; nada vale sem sua aprovação no painel. O sistema não move dinheiro.

## Requisitos
Python 3.12+ com [uv](https://docs.astral.sh/uv/), Node 20+ (só para compilar o painel).

## Primeiro uso
```
cd backend
uv sync
cd ..\frontend && npm install && npm run build && cd ..\backend
uv run python -m financas.cli init          # cria o banco real em ..\dados\financas.db
uv run python -m financas.cli serve         # painel em http://127.0.0.1:8750
```
Demonstração com dados FICTÍCIOS (banco separado): `... cli demo` e depois `... cli serve --demo`.
Atalho no Windows: `iniciar.bat` (painel) e `iniciar-demo.bat`.

## Cadastro inicial (antes da 1ª carga)
Entidades (PF/CNPJ), contas (com `ident_externa` = `banco|conta` do OFX para identificar sozinho), categorias e, se quiser, cartões. Pode ser feito pela sua IA via MCP (propostas) ou direto no banco/API.
Depois: coloque OFX/CSV em `dados\entrada\` — a rotina importa sozinha quando a conta é identificada e o saldo confere; senão fica como prévia para você decidir em "1ª carga".

## Rotina e agendamento
`uv run python -m financas.cli rotina` roda: eventos do calendário → faturas de cartão → pasta monitorada → Open Finance (se configurado) → categorização por regras → conciliação → alertas/e-mail → backup semanal.
`uv run python -m financas.cli agendar` mostra o comando do Agendador de Tarefas (não executa nada).

## MCP (sua IA)
Servidor stdio: `uv run python -m financas.cli mcp`. Exemplo de configuração de cliente:
```json
{ "mcpServers": { "financas": { "command": "uv", "args": ["run", "--directory", "<PASTA>\\backend", "python", "-m", "financas.cli", "mcp"], "env": { "FINANCAS_DADOS": "<PASTA>\\dados" } } } }
```
A IA lê (conexão somente leitura), simula e cria **propostas**/prévias. Não existe tool para confirmar importação, aprovar proposta, desfazer, alterar configuração, capturar leis (rede) ou rodar SQL livre. O nível de detalhe que ela vê (N0/N1/N2) é seu, em Configurações.

## Segredos
Nunca em arquivo/banco/chat. Gmail e Pluggy ficam no cofre do SO:
```
uv sync --extra email
python -c "import keyring; keyring.set_password('financas-local','smtp','<senha de app do Gmail>')"
python -c "import keyring; keyring.set_password('financas-local','pluggy_client_id','...'); keyring.set_password('financas-local','pluggy_client_secret','...')"
```
Depois, em Configurações: ligar e-mail e informar destino/remetente. Open Finance: mapear a conta PF (`openfinance.mapear_conta`) e rodar `cli of-sync`.

## Backup e restauração
`cli backup` (rodízio de 14, verificado). Para o 3-2-1 cifrado, agende o restic sobre `dados\backups\` (`backup.comando_restic`), com a senha do repositório fora do PC. Restaurar: `financas.backup.restaurar(arquivo, destino)` (guarda o banco atual antes). Habilite BitLocker no disco.

## Leis e regras
Regras de vencimento nascem como **rascunho**. Capture o texto oficial (`cli lei-capturar <url https de domínio oficial> "<referência>"`) e só então marque como conferida (hash do trecho). Se o texto mudar, a rotina alerta. Parâmetros de 2027 ainda sem norma ficam vazios até você informar valor e fonte. Isto não substitui o contador.

## Testes
`cd backend && uv run pytest -q`
