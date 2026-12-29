# 01 — Projetos parecidos, arquitetura local-first e motores de previsão (Pesquisa A)

Data: 28/12/2026 · Só pesquisa na web (nada instalado, baixado ou digitado; nenhum dado pessoal). Cada parte traz fontes com URL e data de acesso, marcadas como oficial ou blog/opinião, e o que NÃO foi confirmado. Datas de release vêm da API do GitHub.

## Resumo executivo (10 linhas)

1. **Nicho livre:** nenhum projeto aberto ou comercial tem calendário de obrigações e direitos (salário, RPV/precatório, imposto); todos tratam recorrência como conta ou assinatura mensal.
2. **Copiar do Actual Budget (MIT):** agenda com vários dias no mês, "último dia", ajuste de fim de semana, valor exato, aproximado ou faixa, e casamento do previsto com o lançamento real em ±2 dias. Falta nele: feriados.
3. **Copiar do hledger/Beancount:** regras de recorrência separadas dos fatos, previsão por regra e importação CSV por regras com deduplicação; dados em texto aberto e exportável (lição do Mint e do Guiabolso, que acabaram).
4. **Modelo de dados sugerido:** cada item do calendário é um evento esperado (data prevista, faixa de valor, status, fonte legal), reconciliado com o extrato.
5. **Stack recomendada:** FastAPI + SQLite (WAL) + React/Vite servido pelo FastAPI em 127.0.0.1. Sem Docker, Electron nem Tauri na v1. Tauri só se o dono quiser app instalável. Evitar Postgres/Docker para uso individual.
6. **Segurança:** BitLocker + backup restic cifrado em 3-2-1, com teste de restauração mensal. SQLCipher é opcional (no Windows depende de wheels comunitárias). Recovery key e senha do restic ficam fora do PC.
7. **MCP:** stdio de preferência; em HTTP, só 127.0.0.1 com validação de Origin e token. A IA lê por views mascaradas e escreve só em uma tabela de "propostas" que o dono aprova na tela; toda chamada vai para log de auditoria append-only.
8. **Open Finance:** o regulado não dá API direta a pessoa física. O caminho gratuito mais concreto é o Meu Pluggy (fontes de terceiros: grátis para uso pessoal, 5 conexões, sem SLA; não confirmado), com os dados passando por agregador na nuvem. Alternativa sem agregador: importar OFX/CSV à mão.
9. **Previsão:** com 12 a 60 meses de dados irregulares, ETS, Theta e combinações simples costumam bater ML puro. Baseline obrigatório (ingênuo, sazonal, média móvel), backtest em janela deslizante (nunca k-fold aleatório), MASE e cobertura do intervalo. Plano em camadas: L0 regras e baselines; L1 ETS/Theta/linear/Croston; L2 combinação com intervalos; L3 Monte Carlo do saldo; L4 RF/GBM/SVR só se vencerem o L2 por margem clara.
10. **Regra, não ML:** datas, juros, correção, impostos, parcelas, dia útil e recorrências conhecidas. **ML ou estatística:** categorização de transações, detecção de recorrência e anomalia (só sugere; o dono confirma) e receitas irregulares. Precatório/RPV vira faixa de datas com cenários otimista, base e pessimista.

**Perguntas em aberto para o dono:** ver o fim de cada parte (A2 traz 10 perguntas: o que a IA pode ler, SQLCipher ou não, Windows Pro/TPM, destinos de backup, aceitar agregador na nuvem, regime do CNPJ etc.).

**Limites desta pesquisa:** não achei threads úteis de Reddit/HN, só posts de lançamento e blogs com viés; páginas de docs do Firefly deram 403; Open Finance e Meu Pluggy sem confirmação oficial de gratuidade e limites; a Res. Conjunta 21/2026 foi lida só em comentário de escritório e imprensa, não no texto oficial. Cada parte lista seus "não confirmado".

---

# PARTE A1 — Projetos parecidos

Data de acesso de tudo: 28/12/2026. "OFICIAL" = site/docs/repo do projeto; "BLOG" = terceiros. "NÃO CONFIRMADO" = não achei.
Observação: várias páginas oficiais (docs.firefly-iii.org, GitHub UI) devolveram 403/vazio ao leitor; usei a API pública do GitHub (releases) e buscas. Datas de release vêm de api.github.com (oficial).

## Resumo executivo (10 linhas)
1. Nenhum projeto aberto tem "calendário de obrigações e direitos" (salário, RPV/precatório, imposto): todos tratam recorrência como "conta/assinatura mensal". Há nicho livre.
2. Melhor modelo de recorrência: Actual Budget (schedules: dias múltiplos, "último dia", ajuste de fim de semana, valor aproximado ±7,5%, casamento com transação real ±2 dias, pular ocorrência). Falta: feriados.
3. Melhor modelo de motor determinístico/forecast: hledger (regras periódicas `~`, `--forecast` ~6 meses, import CSV por regras com dedup `.latest`/`dedup uid`) e Beancount/Fava (texto simples, importadores, smart_importer).
4. Importação: Actual aceita CSV/QIF/OFX/QFX/CAMT com dedup por id e por data+valor+beneficiário; Firefly usa Data Importer (CSV, camt.053, GoCardless/SaltEdge); GnuCash tem CSV/QIF/OFX com "import matcher".
5. Open Finance Brasil: só o Actual documenta Pluggy.ai (experimental; Meu Pluggy grátis para uso próprio). Firefly/GoCardless fraco fora da Europa.
6. Brasileiros (Organizze, Mobills, Minhas Economias) são SaaS pagos fechados; Organizze separa PF/PJ por tags e já integra com assistentes de IA; Guiabolso acabou em nov/2022 (PicPay).
7. Maybe: empresa fechou em 2023, repo arquivado em 27/07/2025; continua como fork "Sure" (we-promise/sure, AGPL, Rails, release v2026.12.9 em 10/12/2026).
8. Mint encerrou em 23/03/2024: lição de risco de depender de serviço fechado/gratuito -> dado deve ser seu, em formato aberto.
9. Ghostfolio (patrimônio/investimentos, AGPL, release 3.110.1 em 27/12/2026) já tem servidor MCP experimental: precedente da arquitetura "IA via MCP".
10. Recomendação: modelar o calendário como "fatos esperados" (evento com data prevista, intervalo de confiança, valor esperado/faixa, status) + reconciliação com extrato (padrão Actual) + regras de recorrência (padrão hledger/RFC 5545).

---
## 1. Detalhes por projeto

### Firefly III
- Licença AGPL-3.0; PHP (Laravel); Docker. ~25,6 mil estrelas. [OFICIAL github.com/firefly-iii/firefly-iii, 28/12/2026]
- Atividade: última release v6.7.24 em 25/12/2026 [OFICIAL api.github.com/repos/firefly-iii/firefly-iii/releases/latest, 28/12/2026]. Muito ativo (releases frequentes).
- Importação: Data Importer separado (CSV, camt.053, JSON) e bancos via GoCardless e SaltEdge ("6000+ bancos", cobertura fraca fora da Europa; não suporta APIs premium do GoCardless) [OFICIAL docs.firefly-iii.org/tutorials/data-importer/gocardless/, 28/12/2026]. OFX nativo: NÃO CONFIRMADO. Open Finance BR: NÃO CONFIRMADO/improvável.
- Recorrências: README oficial cita "transações recorrentes" e "regras" [OFICIAL repo]; páginas de docs de recorrência/bills deram 403, então detalhes (tipos de repetição, tratamento de fim de semana) NÃO CONFIRMADO. Blog: casa transações com "bills" automaticamente e mostra próximas contas no painel [BLOG selfhosted-sh.pages.dev/actual-budget-vs-firefly-iii, 28/12/2026].
- Multi-conta e multi-moeda: sim (contabilidade de partidas, contas de ativo/despesa/receita). PF+PJ: sem conceito de "entidade"; usaria instâncias separadas ou tags (NÃO CONFIRMADO oficialmente).
- Bom: regras, API REST ampla, maturidade. Ruim: UI pesada, curva de aprendizado, sem calendário nativo (NÃO CONFIRMADO), servidor PHP+DB.
- Copiar: separação Data Importer x núcleo; regras por gatilho/ação; "bills" como contrato esperado com valor mín/máx.

### Actual Budget
- MIT; Node/TypeScript, monorepo (loot-core, desktop-client, electron); ~31 mil estrelas; local-first com sync opcional [OFICIAL github.com/actualbudget/actual, 28/12/2026].
- Release v26.12.0 em 01/12/2026 (cadência mensal) [OFICIAL api.github.com/repos/actualbudget/actual/releases/latest].
- Importação de arquivos: CSV, QIF, OFX, QFX, CAMT; dedup por id e, sem id, por data+valor+beneficiário similares; checkbox "reimportar excluídas" [OFICIAL actualbudget.org/docs/transactions/importing].
- Bank sync: Akahu, Enable Banking, GoCardless (sem novas contas), SimpleFIN, Pluggy.ai (Brasil); é unidirecional; segredos ficam no servidor sem criptografia ponta a ponta; sincroniza só com o app aberto [OFICIAL actualbudget.org/docs/advanced/bank-sync/]. Pluggy é experimental; Meu Pluggy dá rota grátis para pessoa física [OFICIAL actualbudget.org/docs/experimental/pluggyai, via busca; página não lida diretamente].
- Schedules: única ou repetida (a cada N meses, vários dias do mês, "último dia"); "mover" para antes/depois do fim de semana; NÃO considera feriados; valor exato/aproximado (±7,5%)/faixa; casa com transação real dentro de ±2 dias; "Edit as rule"; "Skip scheduled date"; janela de "upcoming" configurável [OFICIAL actualbudget.org/docs/schedules].
- PF+PJ: sem multi-entidade nativa (um arquivo de orçamento por entidade é o jeito natural; NÃO CONFIRMADO em doc).
- Bom: UX, local-first, reconciliação schedule<->transação. Ruim: orçamento por envelope é o centro (não calendário); sem feriados; sem previsão estatística.
- Copiar: casamento ocorrência-prevista x lançamento-real com tolerância; "pular ocorrência"; valor como faixa; schedule -> regra de categorização.

### Maybe (estado atual) e fork Sure
- Maybe Finance Inc. encerrou o negócio em meados de 2023; repo `maybe-finance/maybe` arquivado em 27/07/2025 (somente leitura), última release v0.6.0 (24/07/2025); AGPL-3.0; Rails + PostgreSQL + Hotwire; marca "Maybe" não pode ser usada em forks [OFICIAL github.com/maybe-finance/maybe e api.github.com .../releases/latest, 28/12/2026].
- Sure (we-promise/sure): fork comunitário, AGPLv3, Ruby/Rails, PostgreSQL, Redis, Sidekiq; ~19,8 mil estrelas, 5.413 commits; release v2026.12.9 (10/12/2026; metadado do corpo da release pede confirmação) [OFICIAL github.com/we-promise/sure e API].
- Importação CSV (upload, mapear colunas, publicar); NÃO detecta duplicata no CSV; OFX: NÃO CONFIRMADO [BLOG/doc de terceiros mintlify.com/we-promise/sure/integrations/csv-import, 28/12/2026]. Recorrência: marcar transação como recorrente cria modelo (comerciante, valor, frequência inferida) e projeta próximos 10 dias [mintlify.com/we-promise/sure/features/transactions - doc de terceiros, NÃO oficial]. Integrações bancárias (Plaid/SimpleFIN): NÃO CONFIRMADO.
- Bom: patrimônio líquido/fluxo bonito, API, "LLM agents" como cliente. Ruim: dependência de comunidade, foco EUA, assistente de IA via OpenAI (contra seu requisito).
- Copiar: inferir recorrência a partir do histórico (sugestão, não verdade); painel "próximos 10 dias".

### GnuCash
- Licença GPL (v2+; NÃO verifiquei no repo); C/Scheme/Python; desktop. Release 5.18 em 20/12/2026 [OFICIAL api.github.com/repos/Gnucash/gnucash/releases/latest].
- Importação: CSV, QIF, OFX/QFX com "Import Matcher" (casa com lançamentos existentes) [OFICIAL code.gnucash.org/docs/C/gnucash-manual/trans-import.html].
- Recorrências: "Scheduled Transactions" executadas pelo assistente "Since Last Run" na abertura, que cria o que passou desde a última execução; a própria lista de usuários (dez/2025) diz que só o SLR avalia [OFICIAL manual; lista gnucash-user dez/2025 = fórum]. Bugs conhecidos com adiamento e contagem de ocorrências restantes [bugzilla.gnome.org = fórum/issue tracker].
- Multi-conta e multi-entidade: forte (partidas dobradas, vários arquivos, funcionalidades de pequena empresa: fatura, fornecedores).
- Bom: contabilidade correta, PF+PJ via arquivos/plano de contas separados. Ruim: UI datada, sem Open Finance, recorrência é "gera lançamentos", não calendário.
- Copiar: "Since Last Run" = ao abrir, materializar o que venceu e pedir confirmação; plano de contas hierárquico.

### Beancount / Fava / hledger / Paisa (contabilidade em texto)
- Beancount: GPL-2.0 (NÃO verificado); Python. Tags no GitHub mostram v1/v2; versão atual NÃO CONFIRMADA pela API. Importação via beangulp (framework; comandos bean-extract etc. migrando para scripts próprios) e smart_importer (previsão de contas por ML, usa histórico como treino) [OFICIAL beancount.github.io/docs/importing_external_data e beangulp; PyPI smart-importer].
- Fava: interface web do Beancount; última tag v1.31 (data NÃO confirmada); tem tela de import.
- hledger: GPL-3.0 (NÃO verificado); Haskell; release 2.0.3 em 27/12/2026 [OFICIAL api.github.com/repos/simonmichael/hledger/releases/latest]. Regras periódicas (`~`) geram transações futuras com `--forecast` (padrão: até ~6 meses à frente), `balance --budget` compara com metas; `hledger import` com arquivos .rules por conta, dedup por data mais recente (`.latest`) ou `dedup uid` (`.seen`), `--dry-run` [OFICIAL hledger.org/dev/hledger.html, 28/12/2026].
- Paisa: AGPL-3.0; Go + Svelte, sobre ledger/hledger; ~3,3 mil estrelas; v0.8.2 em 20/12/2026 (data da API, não verifiquei). Recorrência/agenda: NÃO CONFIRMADO.
- Multi-entidade: via contas de topo (Assets:PF, Assets:PJ) ou arquivos separados. Bom: dados em texto (git, auditável, MCP-friendly), motor determinístico. Ruim: curva de aprendizado, sem calendário bonito.
- Copiar: arquivo de dados como verdade (append-only, versionável); regra periódica separada dos fatos; "dry-run" de importação; dedup por id de origem.

### Ghostfolio
- AGPL-3.0; TypeScript, Nx, NestJS, PostgreSQL, Prisma, Redis, Angular; PWA [OFICIAL github.com/ghostfolio/ghostfolio]. Release 3.110.1 em 27/12/2026 [OFICIAL API].
- Foco: investimentos/patrimônio, não fluxo de caixa. Importação por API JSON (/api/v1/import) com BUY/SELL/DIVIDEND/FEE/INTEREST/LIABILITY; erro 400 em duplicata. Tem servidor MCP experimental [OFICIAL README].
- Copiar: endpoint de import idempotente com 400 em duplicata; MCP como cliente de primeira classe. Não serve para calendário (NÃO é o foco).

### Money Manager (Ex) e Realbyte
- MMEX (Money Manager Ex): GPL-2.0 (GitHub); desktop C++, SQLite; página oficial de download lista v1.9.1 (12/12/2025); Softpedia (BLOG) cita 1.9.2 (jan/2026), 1.9.3 (ago/2026), 1.9.4 (set/2026) NÃO confirmado no site oficial. Tem "scheduled transactions" (painel refinado na 1.9.2) [OFICIAL moneymanagerex.org/docs/downloads/latest; github].
- "Money Manager" (Realbyte, app móvel) versão web/self-hosted: NÃO CONFIRMADO (não achei).
- Copiar: SQLite como arquivo único portátil.

### Brasileiros
- Guiabolso: PicPay comprou em jul/2021; app encerrado em nov/2022 após integrar tudo ao PicPay; usuários puderam baixar histórico; sem revival achado [BLOG/imprensa: seudinheiro.com, finsidersbrasil.com.br, 27-28/10/2022; acessado 28/12/2026]. Lição: SaaS gratuito monetizado por crédito some.
- Organizze: SaaS pago desde 2009; planos Manual R$39/mês, Conectado R$49, Conectado Plus R$79 (inclui contas PJ), 12x menor; conexão via Open Finance somente leitura com 90 dias na 1a conexão; alerta de contas a pagar; separa PF/PJ por tags; integra com ChatGPT/Claude [OFICIAL organizze.com.br, 28/12/2026]. Importação OFX/CSV: NÃO CONFIRMADO. Recorrência: NÃO CONFIRMADO na página.
- Mobills: app iOS/Android; página lista contas a pagar, recorrência, Open Finance, importação OFX, gestão MEI/empresa [OFICIAL mobills.com.br, 28/12/2026, texto vindo de resumo do leitor; planos exatos NÃO confirmados]. Blog de comparação (Mobills mesmo, viés comercial) cita leitura de SMS, QR code, Excel e OFX [mobills.com.br/blog/apps-de-controle-financeiro/].
- Minhas Economias: Open Finance para contas/cartões; página inicial não cita preço, contas a pagar nem recorrência (NÃO CONFIRMADO); guia de 2026 (BLOG napratica.org.br) diz Open Finance no plano pago "Meu Clube"; tabela Serasa (BLOG) diz sync bancário só em planos pagos de Organizze e Mobills.
- Pontos fracos comuns: fechados, mensalidade, dados na nuvem, sem motor de previsão, sem conceito de "direito a receber" (RPV/precatório), sem regras tributárias.

### Outros
- Lunch Money (SaaS pago): recorrentes semanais/mensais/anuais, calendário de entradas/saídas, API (v2 em alpha aberto), CSV, multi-moeda, 30 dias grátis; preço ~US$10/mês (BLOG); não é open source (NÃO confirmado oficialmente além das páginas) [OFICIAL lunchmoney.app/features; API docs]. Há MCPs comunitários (ex.: akutishevsky/lunchmoney-mcp) = prova de conceito de IA+MCP+finanças.
- YNAB (US$14,99/mês ou US$109/ano) e Monarch (US$99,99/ano; Plus US$199,99 segundo BLOG de nov/2026): preços de sites de comparação, NÃO oficiais [costbench.com, getfinny.app, 28/12/2026].
- Mint: encerrado em 23/03/2024 (inicialmente 01/01/2024), usuários migrados ao Credit Karma, que não tem orçamento equivalente [BLOG/imprensa: Engadget, Bloomberg 01/11/2023, Wikipedia].
- Wallos (ellite/Wallos): GPLv3, rastreador de assinaturas auto-hospedado, ~8,2 mil estrelas, calendário de próximos pagamentos com feed por token somente leitura [BLOG linuxlinks.com, apps.umbrel.com]. Copiar: feed iCal com token read-only.
- Kresus (AGPL-3.0, JS/TS, ~346 estrelas; sync via Woob NÃO CONFIRMADO no README lido) - atividade: tags v0.8.0 (data não confirmada). Cashew (app Flutter): última release no GitHub 5.3.4 em 01/07/2024 = parado ao menos 18 meses (sujeito a erro: só consultei latest release). Paisa: acima.
- Wealthfolio (local-first, investimentos; web/desktop/Docker) e Mina (local-first com partida dobrada, alpha) citados em buscas HN/blog; NÃO li documentação oficial.
- Fóruns: não encontrei threads de Reddit/HN com conteúdo útil via busca (só posts de lançamento "Show HN" e blogs). NÃO CONFIRMADO qualquer consenso de comunidade. Comparativos (selfhosted-sh, beancount.io) são BLOG e têm viés (beancount.io vende alternativa).

---
## 2. Tabela comparativa
| Projeto | Licença | Stack | Última release (API GitHub, 28/12/26) | Import arquivo | Open Finance/banco | Recorrência/agenda | Multi-entidade PF+PJ |
|---|---|---|---|---|---|---|---|
| Firefly III | AGPL-3.0 | PHP/Laravel | v6.7.24 (25/12/26) | CSV, camt.053 (OFX nc) | GoCardless/SaltEdge (EU) | recurring + bills (detalhe nc) | sem; tags/instâncias |
| Actual Budget | MIT | Node/TS | v26.12.0 (01/12/26) | CSV, QIF, OFX, QFX, CAMT | Pluggy (BR, experimental), outros | schedules ricos, sem feriado | 1 arquivo por entidade |
| Sure (ex-Maybe) | AGPL-3.0 | Rails/PG/Redis | v2026.12.9 (10/12/26) | CSV (sem dedup) | nc | recorrente inferido, 10 dias | nc |
| Maybe original | AGPL-3.0 | Rails | v0.6.0 (07/2025), arquivado | - | - | - | - |
| GnuCash | GPL | C/Scheme | 5.18 (20/12/26) | CSV, QIF, OFX + matcher | AQBanking (EU) | Since Last Run | forte (contabil.) |
| hledger | GPL-3 (nv) | Haskell | 2.0.3 (27/12/26) | CSV por .rules, dedup | não | `~` + --forecast 6m | contas de topo |
| Beancount/Fava | GPL-2 (nv) | Python | Fava v1.31 (tag) | beangulp, smart_importer | não | plugins; nc | contas de topo |
| Paisa | AGPL-3.0 | Go/Svelte | v0.8.2 (20/12/26) | via ledger | não | nc | via ledger |
| Ghostfolio | AGPL-3.0 | TS/Nest/Angular | 3.110.1 (27/12/26) | API JSON | dados de mercado | não | multi-conta |
| MMEX | GPL-2.0 | C++/SQLite | 1.9.1 oficial (12/2025) | CSV/QIF | não | scheduled | multi-conta |
| Organizze | SaaS | - | - | nc | Open Finance (BR) | alertas contas a pagar | PF/PJ por tags; PJ no plano Plus |
| Mobills | SaaS | - | - | OFX (BLOG) | Open Finance | recorrência, contas a pagar | MEI/empresa |
| Minhas Economias | SaaS | - | - | nc | Open Finance | alertas | nc |
| Lunch Money | SaaS | - | - | CSV, API | agregadores | recorrentes + calendário | multi-moeda |
| Guiabolso | encerrado nov/2022 | - | - | - | - | - | - |
(nc = não confirmado; nv = não verificado)

---
## 3. As 10 melhores ideias a copiar
1. Reconciliação "previsto x realizado" com tolerância de data e valor (Actual: ±2 dias, ±7,5%); cada evento do calendário guarda o id do lançamento do extrato que o quitou.
2. Valor esperado como FAIXA/aproximado + intervalo de datas (essencial para RPV/precatório e imposto com correção).
3. Recorrência com regras ricas: vários dias no mês, "último dia", ajuste p/ dia útil (antes/depois) - e ir além do Actual usando calendário de feriados próprio (dia útil bancário).
4. Regras periódicas separadas dos fatos + forecast gerado sob demanda (hledger `~`/`--forecast`): previsto nunca se mistura com realizado no armazenamento.
5. "Since Last Run" (GnuCash): ao abrir, listar o que venceu desde a última vez e pedir confirmação/baixa.
6. Importação idempotente: id de origem (FITID do OFX) + fallback data+valor+beneficiário; `--dry-run`; log de importados (hledger `.latest`/`.seen`; Ghostfolio 400 em duplicata).
7. Importadores como módulos por conta/banco com regras declarativas (hledger .rules, beangulp), mais sugestão por histórico de categoria (smart_importer) - sem IA externa.
8. Dados em arquivo único/texto versionável (SQLite ou plain-text) com eventos append-only: auditável, portátil, bom para a IA operar via MCP (Ghostfolio e Lunch Money mostram o padrão).
9. Separar entidades como contas de topo ou "livros" (PF, PJ) com transferências entre elas marcadas, em vez de tags soltas (Organizze usa tags; contabilidade correta usa contas).
10. Feed iCal somente leitura com token (Wallos) e painel "próximos N dias" (Sure) para a UI de calendário e lembretes locais.

## 4. As 5 armadilhas a evitar
1. Depender de serviço fechado/gratuito (Mint, Guiabolso, Maybe): dados em formato aberto e exportável sempre.
2. Segredos de agregador (Pluggy/Open Finance) guardados sem criptografia no servidor (limitação admitida pelo Actual): usar cofre do SO/variável de ambiente e escopo somente leitura; nunca expor via MCP.
3. Misturar previsto com realizado ou materializar recorrências sem controle (bugs de adiamento e contagem do GnuCash): manter regra + ocorrência com estado (prevista/confirmada/baixada/pulada).
4. Dedup frágil (Sure CSV sem dedup; reimportação de excluídas no Actual): exigir chave estável e política explícita de exclusão.
5. Tratar "obrigação/direito" como assinatura mensal: RPV/precatório/impostos têm data incerta, regra legal e valor corrigido; modelar como evento com incerteza e fonte legal (MCP de Lei), não como cobrança fixa. Também: não pôr nada de nuvem/IA nativa (Sure usa OpenAI por padrão) contra o requisito local.

## 5. Não confirmado / lacunas
- Docs oficiais Firefly (recurring/bills) inacessíveis (403); detalhes e OFX nativo nc.
- Licença exata e release de Beancount, Fava, Kresus, MMEX 1.9.2+; Money Manager Realbyte web; Minhas Economias recorrência; importação OFX do Organizze.
- Datas de releases vêm só da API do GitHub (metadados), sem ler notas de release.
- Reddit/HN: sem threads relevantes lidas; "local-first" apareceu em Wealthfolio, Mina, Actual (README/blogs).
- Preços de YNAB/Monarch/Lunch Money: apenas blogs.

---

# PARTE A2 — Arquitetura local-first


Legenda: [OFICIAL] = doc do projeto/governo; [BLOG] = blog/opinião/secundária; [NÃO CONFIRMADO] = não verifiquei.
Todas as URLs acessadas em 28/12/2026 via busca web (só resultados/trechos de busca; poucas páginas abertas na íntegra). Sem código, sem instalar, sem dados reais.

## 1. Resumo executivo (10 linhas)
1. Recomendação: stack (a) - FastAPI + SQLite (WAL) + React/Vite buildado e servido pelo próprio FastAPI em 127.0.0.1; sem Docker, sem Electron/Tauri na v1.
2. Cifra em repouso em duas camadas: BitLocker no disco (barato, sem senha extra) + backup cifrado (restic/age). SQLCipher só se o dono quiser o arquivo cifrado mesmo com PC ligado/logado; custo é build/wheels no Windows.
3. Valores em centavos (INTEGER) ou Decimal em TEXT; nunca float. Datas em UTC + tz America/Sao_Paulo na exibição; dias úteis pela tabela ANBIMA (inclui Carnaval/Corpus Christi no mercado financeiro) e feriados do governo (Portaria MGI) para o calendário civil.
4. DuckDB entra como motor analítico OPCIONAL, lendo o SQLite via ATTACH (somente leitura) - sem segundo banco de verdade.
5. MCP: servidor local em stdio (sem rede) ou HTTP só em 127.0.0.1 com validação de Origin + token; IA LÊ por views e ESCREVE só em tabela de "propostas" que o dono aprova na UI; toda chamada vai para log de auditoria append-only.
6. Backup 3-2-1 com restic (cifrado por padrão) + teste de restauração agendado; a senha/recovery key do BitLocker e do restic ficam fora do PC (papel/cofre).
7. Open Finance: o regulado NÃO tem API direta para o CPF/CNPJ do dono - só instituições participantes (receptoras) consomem. Caminho gratuito realista: Meu Pluggy (uso pessoal, conexões limitadas, sem SLA) ou importar OFX/CSV; condições vigentes em 2027 NÃO CONFIRMADAS.
8. Em 2026 a Res. Conjunta 21/2026 (22/10/2026) mexeu em parcerias/JSR de Open Finance - reforça que agregadores precisam de contrato de parceria; impacto sobre o uso pessoal gratuito não verificado.
9. Riscos centrais: perder chave de cifra, PC único (disco morre), exposição do MCP a páginas web (DNS rebinding), dependência de terceiro (Pluggy) para dados automáticos.
10. Perguntas abertas ao dono no fim.

## 2. Comparação das 3 stacks

| Item | (a) FastAPI + SQLite/SQLCipher + React/Vite local | (b) Desktop Tauri/Electron + SQLite | (c) Postgres local (Docker/serviço) |
|---|---|---|---|
| Banco | SQLite arquivo único (WAL); SQLCipher opcional | SQLite (plugin/driver do app); SQLCipher possível | Postgres 16/17 |
| Backend | Python/FastAPI (domina) - motores de data/valor/previsão em Python (numpy/sklearn) | Tauri = Rust no núcleo (curva nova) ; Electron = Node. Motores Python teriam de virar sidecar ou reescrita | Python/FastAPI igual a (a) |
| Front | React/TS buildado, servido pelo FastAPI (`StaticFiles`) | React/TS dentro de webview | React/TS igual a (a) |
| Empacotamento | `uv`/venv + script de atalho/Task Scheduler; PyInstaller opcional | Instalador pronto (MSI/NSIS); auto-update embutido | Docker Desktop (licença/consumo) ou serviço Windows do Postgres; mais peças para manter |
| Atualização | `git pull`/`uv sync` + migração Alembic no start | Updater do framework | Idem (a) + upgrade major de Postgres é trabalhoso |
| Complexidade/peso | Menor | Média-alta (Rust ou 150+ MB Electron) | Média; overkill para 1 usuário |
| Concorrência | 1 escritor por vez (suficiente: 1 dono + MCP) | idem | Multiusuário real (desnecessário) |
| Cifra | BitLocker + SQLCipher opcional | idem | Postgres não cifra em repouso nativamente; depende de BitLocker/pgcrypto |
| MCP | Processo irmão/mesma app, trivial | MCP fica fora do app desktop; precisa processo separado | Idem (a) |
| Veredito | RECOMENDADA | Só se quiser "app instalável" para terceiros | Não recomendada para 1 usuário |

Fontes e nuances:
- Tauri vs Electron (tamanho/memória): comparativos de blog sugerem Tauri bem menor (ex.: ~42 MB vs ~168 MB de RAM ociosa), mas são números de autores com viés e discordam entre si. [BLOG] https://tech-insider.org/tauri-vs-electron-2026/ ; https://moklabs-research.pages.dev/reports/technology/2026-03-20-tauri-vs-electron-desktop-framework-decision . A mesma análise cita Electron mais maduro e Tauri com build inicial Rust mais lento.
- Tauri + SQLCipher: relato de que o crate com OpenSSL vendored compila OpenSSL e exige Perl no Windows (custo de build). [BLOG] https://dev.to/od1n/building-a-zero-knowledge-password-manager-with-rust-and-tauri-20-5hgp . NÃO encontrei comparação independente de SQLCipher entre Tauri e Electron.
- Para quem já domina Python + React, (b) joga fora a vantagem: motores determinísticos já seriam Python. Conclusão minha (inferência, não fonte).
- Panorama local-first (conceitual): https://smashingmagazine.com/2026/05/architecture-local-first-web-development/ [BLOG, não lido na íntegra].

## 3. Banco, cifra e chaves
- SQLite + Python: stdlib `sqlite3` basta. Modo WAL recomendado para leitura concorrente (UI + MCP + DuckDB); só um escritor por vez (confirmado pela doc do DuckDB abaixo).
- SQLCipher: cifra o arquivo todo (AES-256 por página, descrição em blog: https://dev.to/od1n/building-a-zero-knowledge-password-manager-with-rust-and-tauri-20-5hgp [BLOG]). Python no Windows: o guia oficial da Zetetic aponta pacote próprio/compilação manual (https://www.zetetic.net/sqlcipher/sqlcipher-python/ [OFICIAL]); existem wheels comunitárias `sqlcipher3-wheels` (Windows x64, CPython 3.13/3.14, SQLCipher 4) (https://www.pypi.org/project/sqlcipher3-wheels [comunidade, não oficial]). `sqlcipher3-binary` parece focado em Linux - NÃO CONFIRMADO para Windows. Risco: dependência de fork de terceiros em dado financeiro; avaliar a supply chain (fixar versão + hash).
- BitLocker: a recovery key deve ser salva fora do PC (conta Microsoft, USB, impressão); a Microsoft não consegue recriar chave perdida. [OFICIAL] https://support.microsoft.com/windows/security/encryption/back-up-your-bitlocker-recovery-key . Disponibilidade no Windows 11 Pro (edição do dono): a página não detalha edição - NÃO CONFIRMADO; Pro costuma ter BitLocker (conhecimento geral).
- Gerenciar chave sem digitar senha em lugar errado (recomendação minha, não verificada em fonte): chave do SQLCipher/restic gerada aleatoriamente, guardada no Windows Credential Manager/DPAPI (protegida pelo login do usuário) via biblioteca `keyring`; cópia de recuperação em papel/cofre físico. Nunca em .env versionado, nunca em prompt de IA, nunca no log do MCP. DPAPI/keyring NÃO foi pesquisado a fundo (a busca não cobriu).
- Camadas sugeridas: (1) BitLocker; (2) SQLCipher opcional; (3) backup sempre cifrado.

## 4. Backup
- 3-2-1 (3 cópias, 2 mídias, 1 fora do local): citado pela CISA como regra recomendada. [OFICIAL] https://www.cisa.gov/back-business-data ; explicação genérica [BLOG] https://www.ninjaone.com/blog/the-3-2-1-backup-rule-explained/ . Variante 3-2-1-1-0 (cópia imutável/offline + zero erros de verificação) mencionada em fontes secundárias; texto da CISA sobre isso NÃO CONFIRMADO.
- restic: repositório cifrado por padrão, `restic check` para integridade, `--use-fs-snapshot` (VSS) no Windows, restaurar em pasta de teste; perder a senha = perder tudo. [OFICIAL] https://restic.readthedocs.io/en/stable/faq.html ; https://restic.readthedocs.io/en/v0.14.0/040_backup.html ; [BLOG] https://karl-voit.at/2018/05/31/restic-cygwin
- age (cifra de arquivo simples, ideal para exportar dump): NÃO pesquisado (a busca não cobriu); conhecimento geral, marcar como não confirmado. URL candidata: https://github.com/FiloSottile/age (não aberta).
- Para SQLite: usar API de backup online do SQLite/`VACUUM INTO` (não copiar arquivo aberto em WAL) - conhecimento geral, não verificado aqui.
- Plano: cópia 1 = banco vivo; cópia 2 = restic em HD externo; cópia 3 = restic em nuvem (ou HD em outro local). Rotina mensal de "restore drill" restaurando em pasta temporária e rodando `PRAGMA integrity_check` + contagem de linhas.

## 5. Empacotamento e execução no Windows (a)
- Iniciar: atalho/Task Scheduler "ao fazer logon" subindo uvicorn em 127.0.0.1 e abrindo o navegador. Serviço Windows (NSSM etc.) só se precisar rodar sem login - NÃO pesquisado (busca não cobriu NSSM vs Task Scheduler).
- Ambiente: `uv` + lockfile para reproduzir; PyInstaller só se quiser .exe; SQLCipher complica PyInstaller (DLL) - inferência.
- Atualizações: migrações Alembic automáticas no start com backup prévio do arquivo. Alembic em SQLite exige "batch mode" para ALTER - conhecimento geral, NÃO verificado (a busca não retornou doc).
- Front: build Vite estático servido pelo FastAPI evita CORS e segundo servidor.

## 6. MCP local seguro
- Spec: autorização OAuth 2.1 aplica-se a transportes HTTP; para stdio a spec manda NÃO seguir esse fluxo e pegar credenciais do ambiente. [OFICIAL] https://modelcontextprotocol.io/specification/latest/basic/authorization (via trecho de busca; versões da spec divergem entre resultados - confirmar a versão em uso).
- Streamable HTTP: servidor DEVE validar o header Origin (anti DNS rebinding) e, localmente, bind em 127.0.0.1 (não 0.0.0.0). [OFICIAL] https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices (conforme resumos); SDKs TS/Python/Go tiveram falhas por não ativar isso por padrão (CVE-2025-66414/66416, CVE-2026-34742). [OFICIAL-advisory] https://github.com/modelcontextprotocol/typescript-sdk/security/advisories/GHSA-w48q-cv73-mx4w ; [BLOG] https://dev.to/mspro3210/localhost-is-not-a-boundary-52ce . Manter SDK atualizado (Python MCP >= 1.23.0 cita proteção ligada por padrão para localhost).
- OWASP: rejeitar Origin presente e inválido com 403; não rejeitar clientes sem Origin só por isso; exigir autenticação para dados não públicos. [OFICIAL-comunidade] https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- Anotações de tool (readOnly/destructive) são dicas, não garantia de segurança. [OFICIAL blog MCP, mar/2026] https://blog.modelcontextprotocol.io/tags/security/ ; definições/valores padrão exatos NÃO confirmados.
- Desenho recomendado (minha proposta):
  1. Preferir stdio (cliente da IA lança o processo; sem porta de rede). Se precisar HTTP: 127.0.0.1 + token longo + Origin allowlist + checagem de Host.
  2. Leitura: tools somente-leitura sobre VIEWS (sem acesso à tabela crua com dados desnecessários; mascarar número de conta/CPF).
  3. Escrita: a IA nunca grava em tabelas finais; grava em `propostas` (JSON + origem + hash do arquivo-fonte + confiança); o dono aprova/rejeita na UI; só aprovada vira lançamento. Idempotência por hash de transação.
  4. Auditoria: tabela append-only (quem/qual tool/args/resultado/hora), sem segredos; trigger impede UPDATE/DELETE.
  5. Contas separadas de papéis: PF e PJ em "entidades" distintas; MCP com escopo por entidade.
  6. Cuidado: dados lidos pela IA vão para o provedor da IA do dono (sai do "offline"); decidir o que a IA pode ver (ver perguntas).
  7. Injeção via conteúdo de extrato (descrição de transação com instruções) - tratar todo texto importado como dado não confiável (risco geral de MCP; sem fonte específica aqui).

## 7. Dados, tempo e calendário
- Dinheiro: inteiros em centavos (ou Decimal com `quantize`); nunca float; armazenar moeda e escala. Previsões (sklearn/Monte Carlo) podem usar float, mas só em cálculo derivado, nunca no razão. (conhecimento geral)
- Fuso: guardar instantes em UTC e datas de vencimento como DATE "civil" sem fuso; exibir em America/Sao_Paulo (Brasil sem horário de verão desde 2019 - conhecimento geral, não verificado nesta pesquisa).
- Feriados/dias úteis:
  - ANBIMA: planilha de feriados nacionais até 2099 e tabela anual (ex. 2026); critério = dias sem sensibilização das reservas bancárias; NÃO inclui feriados municipais, eleições e último dia do ano. Inclui Carnaval/Corpus Christi no calendário financeiro. [OFICIAL] https://www.anbima.com.br/feriados/ ; https://www.anbima.com.br/feriados/fer_nacionais/2026.asp
  - Governo federal: feriados e pontos facultativos de 2026 por Portaria MGI nº 11.460 (29/12/2025). [BLOG/imprensa] https://www.bandab.com.br/?p=1824874 ; página oficial gov.br de download NÃO CONFIRMADA. Pontos facultativos NÃO são feriado bancário.
  - Banco Central dados abertos: dataset de feriados do SML. [OFICIAL] https://dadosabertos.bcb.gov.br/dataset/feriados-e-instituicoes-autorizadas-a-operar-no-sistema-de-pagamentos-em-moeda-local-sml (escopo é pagamentos em moeda local, avaliar).
  - BrasilAPI `/api/feriados/v1/{ano}`: gratuita, mas é online e comunitária; documentação oficial NÃO confirmada. [BLOG/comunidade] via https://apify.com/dignified_xanadu/feriados-brasil.md . Para uso offline: baixar uma vez e guardar tabela versionada no banco; revisar todo dezembro.
  - Feriados estaduais/municipais: não vêm da ANBIMA; cadastrar manualmente (cidade do dono).
- Regra de negócio: cada obrigação deve registrar a convenção (antecipa/posterga p/ dia útil) - varia por tributo/contrato; usar MCP de Lei para embasar, mas a regra fica na tabela de parâmetros.

## 8. Importação OFX/CSV
- OFX: bibliotecas Python `ofxparse` (MIT) e `ofxtools`. [OFICIAL-pypi] https://pypi.org/project/ofxparse/ ; https://github.com/jseutter/ofxparse ; versões atuais e manutenção em 2026 NÃO CONFIRMADAS.
- Bancos brasileiros exportam OFX com variações (encoding Latin-1, FITID repetido/ausente, datas com fuso) - problema conhecido, mas NÃO verifiquei fonte; tratar FITID + hash(data,valor,descrição) para deduplicar.
- Fluxo: arquivo -> parser -> staging -> propostas (mesmo funil do MCP) -> aprovação -> razão. Guardar o arquivo original (hash) cifrado.

## 9. DuckDB para análises
- DuckDB anexa SQLite direto: `ATTACH ... (TYPE sqlite)`, leitura e escrita; vários leitores, um escritor (travamento é do SQLite). Opções como JOURNAL_MODE WAL. Aviso: múltiplas cópias da lib SQLite no mesmo processo podem causar erros. [OFICIAL] https://duckdb.org/docs/current/core_extensions/sqlite.html
- Uso sugerido: relatórios agregados/séries para os motores de previsão em conexão READ ONLY; escrita só pelo app. Extensão carrega do repositório oficial (precisa de internet na 1a vez - para ficar offline, pré-instalar; detalhe NÃO verificado).
- Alternativa: pandas/polars sobre SQLite bastam para volume de uma pessoa; DuckDB é conveniência, não requisito.

## 10. Open Finance Brasil - consumo gratuito pelo próprio dono
Fatos:
- Compartilhamento é gratuito para o cliente pessoa física e feito nos canais digitais das instituições. [BLOG/institucional] https://www.c6bank.com.br/blog/open-finance-o-que-e ; https://www.serasaexperian.com.br/conteudos/o-que-e-open-finance-como-funciona-quais-os-beneficios/
- Arcabouço: Resolução Conjunta nº 1/2020 (CMN/BCB), com versões até a v10 no portal de normativos. [OFICIAL] https://normativos.bcb.gov.br/Lists/Normativos/Attachments/51028/Res_Conj_0001_v10_L.pdf . "Receptora" = participante que pede dados à "transmissora" com consentimento do cliente; só participantes certificados publicam/consomem APIs (conformidade via OpenID Foundation, DCR/certificados). [OFICIAL] BCB acima; guia de conformidade https://openfinancebrasil.atlassian.net/wiki/download/attachments/17378905/20220912_OpenFinance-Guia_Motor_De_Conformidade_V7.pdf?api=v2 (2022, pode estar defasado). Requisitos exatos de credenciamento (ICP-Brasil, DCR) NÃO CONFIRMADOS.
- Consequência: uma pessoa física NÃO consegue "chamar a API do banco" diretamente; precisa passar por uma instituição receptora/integradora (agregador com contrato de parceria).
- Mudança 2026: Resolução Conjunta nº 21 de 22/10/2026 amplia a Jornada Sem Redirecionamento (JSR) e obriga agregadores a assinar contratos de parceria de Open Finance antes de repassar dados a terceiros; define "instituição integradora". [BLOG/imprensa jurídica] https://www.machadomeyer.com.br/inteligencia-juridica/bancario-seguros-e-financeiro/open-finance-novas-regras-ampliam-a-jornada-sem-redirecionamento-jsr-e-reforcam-controle-sobre-parcerias-de-dados ; https://capitalaberto.com.br/regulacao/2026/10/bc-endurece-regras-de-parcerias-no-open-finance ; texto oficial não lido - CONFIRMAR em normativos.bcb.gov.br.
- Consentimento: limite de 12 meses foi flexibilizado em 2023 (Res. Conjunta 7/2023), renovação simplificada; fontes divergem se hoje não há prazo máximo. [BLOG/imprensa] https://agenciagov.ebc.com.br/noticias/202310/bc-simplifica-renovacao-de-consentimentos-no-open-finance-e-amplia-prazo-de-validade-do-compartilhamento ; estado 2026 NÃO CONFIRMADO. Jornada simplificada começou para PF; PJ (CNPJ do dono) pode ter menos cobertura - NÃO CONFIRMADO em 2026.
- Caminho gratuito mais concreto: Meu Pluggy. README oficial: conecta banco pelo Pluggy Passport, uso pessoal via API (verifica CPF, cria time pessoal, API key, itemId copiado da interface) e também via MCP com assistente de IA. [OFICIAL] https://github.com/pluggyai/meu-pluggy . Gratuidade/limites: o README não informa; terceiros dizem gratuito para uso pessoal, 5 conexões ativas por titular, sem SLA/contrato [BLOG] https://freedom251.com/apps/pluggy/ ; relato de dev que achou a API comercial cara (a partir de ~R$2,5 mil/mês) [BLOG] https://www.tabnews.com.br/GuilhermeVieira/estou-desenvolvendo-um-app-de-financas-pessoais-e-nao-consigo-pagar-o-open-finance-pluggy-r2-5k-mes-belvo-r6k-mes-tecnospeed-r1-5k-de-entrada-r540 . Verificar preço/limites/CNPJ/termos no site da Pluggy antes de adotar.
- Implicação de privacidade: dados passam pelo agregador (nuvem de terceiro), contrariando o "offline por padrão"; deve ser opt-in, só leitura, e com revogação fácil do consentimento.
- Alternativas gratuitas sem agregador: (1) exportar OFX/CSV/PDF manualmente dos apps/internet banking (confiável, manual); (2) extratos de impostos/benefícios (INSS/gov.br, Receita) conforme o caso; (3) Registrato/SCR do Banco Central para consultar relacionamento e dívidas - NÃO pesquisado, conhecimento geral. Outros agregadores (Belvo, etc.) são cobrados pelos relatos; planos pessoais gratuitos NÃO confirmados.
- Custo/limites do regulado em si para o dono: sem tarifa ao consumidor (fontes de marketing); regras sobre cobrança entre instituições não encontradas.

## 11. Testes e migração (recomendações)
- pytest com banco SQLite em memória + banco real de cópia sintética; testes de propriedade para dias úteis/feriados e arredondamento; golden files dos motores (valores esperados calculados à mão para juros/correção/IR).
- Migração: Alembic com revisão linear, backup automático antes de migrar, teste "migrar banco antigo" em CI local. Se um dia mudar para Postgres, evitar SQL específico de SQLite (a suíte local não pega divergência).
- Teste de restauração do backup como teste automatizado mensal.

## 12. Recomendação
Principal: (a) FastAPI + SQLite WAL + React/Vite servido localmente, MCP stdio com camada de "propostas", BitLocker + backup restic cifrado 3-2-1, DuckDB opcional somente leitura, tabela ANBIMA de feriados importada e versionada, entrada de dados por OFX/CSV/MCP; Open Finance via Meu Pluggy como fase 2 opt-in.
Alternativa: (b) Tauri, se no futuro quiser app instalável com ícone/atualização automática (aceitando Rust e sidecar Python), ou (a) com SQLCipher se exigir cifra do arquivo.
Evitar: (c) Postgres/Docker para uso individual.

## 13. Riscos
- Perda de chave/senha de backup ou recovery key do BitLocker = perda total.
- Disco único do PC de casa; backup não testado.
- MCP exposto em HTTP localhost sem Origin/token (DNS rebinding).
- Injeção de prompt por texto de extrato bancário; IA propondo lançamento errado (mitigado por aprovação humana).
- Dependência de wheels de terceiros (SQLCipher) e de um agregador (Pluggy) cujas regras/preço podem mudar em 2027; regras de Open Finance em mudança (Res. Conj. 21/2026).
- Feriados/ regras de vencimento desatualizados entre anos; reforma tributária 2027 muda alíquotas/obrigações (não tratado aqui).
- Dados PJ e PF misturados (fronteira contábil/fiscal).

## 14. Perguntas em aberto para o dono
1. O que a IA pode LER (valores exatos? descrições? CPF/contas mascarados)? Aceita que isso vá ao provedor da IA?
2. Quer cifrar o arquivo do banco (SQLCipher) ou BitLocker + backup cifrado basta? O PC é de uso compartilhado?
3. O Windows de casa é Pro (BitLocker)? Tem TPM? Onde guardará a recovery key e a senha do restic (fora do PC)?
4. Que destinos de backup tem (HD externo, nuvem, segundo local)? Aceita nuvem com cifra no cliente?
5. O sistema deve subir sozinho ao ligar o PC ou só quando abrir o atalho?
6. Aceita agregador (Meu Pluggy) em nuvem para Open Finance, ou prefere só OFX/CSV manual? Precisa cobrir o CNPJ também?
7. Quais bancos/contas/cartões (para checar cobertura OFX e Open Finance)?
8. Município/UF para feriados locais; convenção de vencimento padrão (antecipar ou postergar)?
9. Regime do CNPJ (MEI/Simples/Presumido) - define os motores de impostos e dados a importar.
10. Qualquer escrita automática sem aprovação é aceitável para algum fluxo (ex.: reconciliação)?

## 15. O que NÃO foi confirmado (resumo)
Estado atual (fim/2026) de gratuidade e limites do Meu Pluggy; texto oficial da Res. Conj. 21/2026 e tarifas; prazos de consentimento hoje; cobertura PJ; página oficial gov.br de feriados; docs oficiais BrasilAPI; age, DPAPI/keyring, NSSM vs Task Scheduler, Alembic batch (não pesquisados); sqlcipher3-binary no Windows; definições exatas das tool annotations do MCP; versão de spec do MCP aplicável.

---

# PARTE A3 — Motores de previsão


Data de acesso de todas as fontes: 28/12/2026. Só pesquisa web, sem código/instalação/dados reais.
Legenda: [OF/AC] = oficial/acadêmico; [BLOG] = blog/opinião/agregador; [NC] = NÃO confirmei na web nesta pesquisa (vem de conhecimento geral, validar).

## Resumo executivo (10 linhas)
1. Com 12-60 meses de dados irregulares, o que a literatura sustenta é: baselines + métodos estatísticos simples (ETS, Theta, combinações) costumam bater ML puro em séries curtas (M4: ML puro foi mal; maioria das séries é curta) [AC].
2. Obrigatório: baseline ingênuo, sazonal ingênuo e média móvel; modelo mais complexo só entra se ganhar no backtest.
3. Validação: janela expanding/rolling (origem móvel); nunca k-fold aleatório. O TimeSeriesSplit do scikit-learn tem `gap`, `test_size`, `max_train_size` e dispensa shuffle [OF].
4. Métrica: MASE é a recomendada por Hyndman & Koehler; sMAPE é desaconselhada (instável perto de zero) [AC]. Como fluxo de caixa tem zeros/negativos, usar MAE + MASE + cobertura do intervalo.
5. Intervalos: preferir conformal/bootstrap de resíduos com backtest de cobertura; EnbPI/MAPIE (BSD-3) é a opção conformal para séries, com garantia só aproximada/assintótica [AC].
6. Bibliotecas: statsforecast (Apache-2.0), statsmodels, scikit-learn, sktime (BSD-3), darts (Apache-2.0), prophet (em manutenção, instalação no Windows mais trabalhosa) - todas rodam offline depois de instaladas (instalação é o único passo online).
7. Itens com data certa (salário, parcela, imposto, juros, dia útil) = REGRA determinística, não ML.
8. ML vale em: categorização de transações, detecção de anomalia, estimar valor/atraso de receitas irregulares, e intervalos.
9. Precatório/RPV: modelar como distribuição de datas + cenários (otimista/base/pessimista) ancorados em regras constitucionais (EC 114/2021: corte 2 de abril, pagamento até fim do exercício seguinte), com aviso de litígio no STF (ADIs 7047/7064) [OF/AC, resultado atual NC].
10. Plano em camadas: L0 baselines -> L1 regras+ETS/Theta -> L2 combinação+intervalos -> L3 ML só se provar ganho.

## 1. Modelos de previsão (o que funciona com poucos dados)

Contexto: PF/PJ pequena = receita irregular, 12-60 pontos mensais. Para dados diários há mais pontos, mas muito ruído e zeros.

| Modelo | Poucos dados | Quando falha | Overfitting | Custo | Interpretável |
|---|---|---|---|---|---|
| Ingênuo / sazonal ingênuo / média móvel | Sim, sempre | Quebras de nível, tendência | Nenhum | trivial | total |
| Regressão linear (tendência + dummies mês) | Bom com 24+ meses | Não-linearidade, outliers | Baixo; cuidado com muitas dummies em 12-24 pts | trivial | alta |
| Polinomial | Só grau 2 | Extrapola de forma explosiva fora da amostra (grau>=3) | ALTO | trivial | média | 
| k-NN | Fraco: precisa de muitos exemplos/lags | Série curta, tendência (não extrapola) | Médio | baixo | média |
| SVR | Funciona em tabelas pequenas se escalar e ajustar C/epsilon | Sensível a hiperparâmetros e escala; sem intervalo nativo | Médio-alto | baixo-médio | baixa |
| Random forest / gradient boosting | Precisam de features de lag/calendário; árvores não extrapolam tendência | <60 pts, tendência, regime novo | Alto se muitas features | médio | média (importâncias) |
| ARIMA/SARIMA | Sazonal exige várias temporadas (>=3 anos ideal) | Série curta + sazonalidade; escolha de ordens instável | Médio | baixo-médio | média |
| ETS / Holt-Winters | Bom: poucos parâmetros, bem estudado; AutoETS escolhe por AICc | Dados intermitentes, quebras | Baixo | baixo | alta (nível/tendência/sazonal) |
| Theta | Robusto e simples; bom benchmark em séries curtas | Fluxos com muitos zeros | Baixo | baixo | alta |
| Prophet | Feito p/ séries diárias com feriados; ruim em mensais curtas [NC quanto a limitações] | Poucos ciclos; instalação (cmdstan/compilador) | Médio | médio (MCMC/otimização) | média-alta |
| Croston/SBA/TSB | Específico p/ séries com muitos zeros (despesas esporádicas, recebimentos raros) | Série não-intermitente | Baixo | baixo | alta |
| Monte Carlo / bootstrap | Ótimo p/ distribuição de saldo futuro, não p/ ponto | Se a amostra for viés/regime diferente | Baixo | baixo | alta |
| Quantile regression / conformal | Dá intervalos calibrados; conformal é pós-processamento do modelo | Poucos dados de calibração; dependência temporal | Baixo-médio | baixo | média |

Evidências:
- M4: métodos puros de ML foram piores que o benchmark de combinação estatística; um participante descartou redes por séries curtas; anual+trimestral+mensal = 95% da amostra, logo domina o ranking. [AC] https://pure.unic.ac.cy/en/publications/the-m4-competition-results-findings-conclusion-and-way-forward/ ; https://www.nuffield.ox.ac.uk/economics/Papers/2019/2019W01_M4_forecasts.pdf. Observação: não achei tabela por subconjunto curto; ressalva [NC].
- Croston é enviesado (positivamente); SBA (Syntetos-Boylan 2005) corrige quase todo o viés; TSB reduz a previsão após zeros (obsolescência); Teunter&Sani: Croston melhor com poucos zeros, SBA com muitos. [AC] https://eprints.lancs.ac.uk/79130/1/Petropoulos_2016_another_look_at_estimators_for_intermittent_demand.pdf ; https://orca.cardiff.ac.uk/id/eprint/73482/1/2%20Babai%20et%20al%20%282014%20-%20IJPE%29.pdf. Classificação ADI/CV² (liso/errático/intermitente/irregular) [NC na web aqui; conhecimento geral].
- Para dinheiro, Croston serve para "despesas/receitas que aparecem de vez em quando"; o valor e o intervalo entre ocorrências são estimados separado.

### Intervalos de confiança
- ETS/ARIMA têm intervalos analíticos (premissa de resíduos normais - frágil com 24 pts).
- statsforecast aceita `ConformalIntervals` em modelos (AutoARIMA confirmado; AutoETS aceita parâmetro semelhante, suporte conformal exato NC) [OF] https://github.com/Nixtla/statsforecast
- EnbPI (Xu & Xie): conformal sequencial sem split e sem retreino; garantia só aproximada sob resíduos estacionários/mixing; pode falhar com resíduos dependentes [AC] https://arxiv.org/pdf/2010.09107 ; MAPIE usa bootstrap em blocos p/ séries, licença BSD-3, v1 mudou API [OF] https://pypi.org/project/mapie/ ; https://github.com/scikit-learn-contrib/MAPIE (URL do README via busca; conferir).
- Benchmark recente de conformal para séries: https://arxiv.org/pdf/2601.18509 [AC, preprint, não li em detalhe].
- Com 12-36 pontos, preferir bootstrap de resíduos/Monte Carlo simples e CHECAR cobertura no backtest; intervalo "90%" que cobre 70% é pior que nenhum.

## 2. Validação
- Janela expanding (treino cresce) ou rolling (tamanho fixo), origem móvel; horizonte igual ao uso real (ex.: 1, 3, 6 meses). Hyndman: escolher o modelo pelo menor erro validado cruzado no horizonte de interesse. [AC] https://f0nzie.github.io/hyndman-bookdown-rsuite/accuracy.html (edição antiga; conferir FPP3 atual).
- Nunca k-fold aleatório: TimeSeriesSplit exige índices de teste crescentes; tem `gap` (v0.24+), `test_size`, `max_train_size`. [OF] https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html
- Métricas: MAE (interpretável em R$); MASE (escala pelo erro do ingênuo; funciona com zeros/negativos; <1 = melhor que ingênuo) [AC] https://www.doi.org/10.1016/J.IJFORECAST.2006.03.001 ; sMAPE: desaconselhada por Hyndman & Koehler; instável perto de zero (muito comum em fluxo de caixa) [AC]. Cobertura de intervalo (% reais dentro do intervalo nominal) e largura média; pinball loss p/ quantis [NC, geral].
- Pitfalls de avaliação: https://arxiv.org/pdf/2203.10716 (Forecast Evaluation for Data Scientists) [AC].
- Com poucos folds, reportar mediana e pior caso, não só média; evitar escolher entre muitos modelos no mesmo backtest (overfit de seleção) - separar um período final nunca tocado.
- Agregar: prever o total mensal costuma ser mais estável que o diário.

## 3. Bibliotecas (licença / offline Windows)
| Lib | Licença | Windows offline | Fonte |
|---|---|---|---|
| numpy, scipy, scikit-learn, statsmodels | BSD (3-cláusulas) [NC na web nesta busca; conhecimento geral] | Sim (wheels), sem rede após instalar | validar nas páginas oficiais |
| statsforecast (Nixtla) | Apache-2.0 [OF] https://github.com/Nixtla/statsforecast ; https://pypi.org/project/statsforecast | Sim, em geral (usa numba - 1ª execução compila e pode ser lenta [NC]) | |
| sktime | BSD-3 [BLOG/agregador] https://snyk.io/advisor/python/sktime | Sim, extras opcionais pesam | |
| darts (Unit8) | Apache-2.0 [BLOG/agregador] https://pypi.org/project/darts/0.46.1/ | Pesada (traz torch opcional); excessiva p/ este projeto | |
| prophet | MIT [NC na busca; conhecimento geral] | Windows exige cmdstan + compilador (mingw); README oficial diz isso; repositório em modo de manutenção sem features novas (info de espelho, confirmar) https://facebook.github.io/prophet/docs/installation.html | |
| MAPIE | BSD-3 [OF] https://pypi.org/project/mapie/ | Sim | |
Recomendação: statsmodels + statsforecast + scikit-learn + numpy/scipy cobrem tudo; evitar darts/prophet até provar necessidade. Nota de risco: instalar só em venv, travar versões, espelho local dos wheels p/ reinstalar offline (a instalação em si é online uma vez).

## 4. Categorização de transações
- Camadas: (1) regras exatas/regex sobre descrição normalizada (CNPJ/nome do estabelecimento, MCC se houver, tipo da operação Pix/TED/boleto); (2) fuzzy matching (distância de edição/token-set) contra dicionário de merchants confirmados; (3) modelo leve (TF-IDF de n-gramas de caracteres + regressão logística ou naive Bayes) só para o resto; (4) fila de revisão humana (ou da IA do dono via MCP) para baixa confiança, e cada correção vira nova regra.
- Normalizar descrições (remover datas, números de parcela, sufixos de cidade) antes de tudo.
- Não achei fonte direta comparando TF-IDF+LR em extratos brasileiros [NC]; é prática comum de classificação de texto curto, validar com dados do próprio dono (rótulo vem da primeira carga).
- Risco: classe desbalanceada, merchants novos; usar limiar de confiança e nunca auto-categorizar abaixo dele.

## 5. Anomalias e recorrências
- Recorrência: agrupar por merchant/contraparte normalizada; calcular média e desvio dos intervalos entre datas e do valor; regras com tolerância para jitter (meses com dias diferentes, feriados/fim de semana) [AC] https://arxiv.org/pdf/1806.05362 ; patentes descrevem regras sobre média/desvio das diferenças de datas e modelos supervisionados com features de concentração por merchant [BLOG/patente, só como ideia] https://patents.google.com/patent/US11144935 .
- Tipos: assinatura (valor fixo, ~30 dias, mesma contraparte), salário (mesmo pagador, dia útil ~fixo), parcela (valor fixo + contador "x/n" na descrição, número de parcelas finito), conta de consumo (valor variável, data fixa).
- Periodicidade: mediana dos intervalos (robusta), checar múltiplos (semanal/quinzenal/mensal/trimestral/anual); autocorrelação/FFT só para séries longas e não necessária aqui [NC].
- Anomalias: z-score robusto (mediana/MAD) por categoria, regra "valor > X vezes o habitual", duplicidade (mesmo valor/contraparte em N dias), novo merchant com valor alto. Isolation Forest/LOF só se regras não bastarem [NC]. Alertar, nunca corrigir sozinho.

## 6. Datas incertas: precatório/RPV
- Regra constitucional (oficial): EC 114/2021 fixou 2 de abril como corte para inclusão no orçamento do ano seguinte (antes era 1º de julho), com pagamento até o fim do exercício seguinte; RPV tem prioridade sobre precatórios. [OF/AC] https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc114.htm ; análise: https://www.migalhas.com.br/depeso/357466/novas-regras-para-pagamento-de-precatorios-e-seus-impactos [BLOG]
- Pagamento em parcela única com deságio de 40% é uma opção (acordo) para quem não entrou no orçamento [BLOG] mesmo link Migalhas; conferir texto oficial.
- Regime transitório questionado no STF (ADI 7047 e 7064) [OF] nota AGU https://www.gov.br/agu/pt-br/comunicacao/noticias/agu-pede-que-stf-reconheca-inconstitucionalidade-do-regime-vigente-de-pagamento-de-precatorios-1/ADIs7047e7064.pdf - desfecho atual NÃO verifiquei.
- Prazo de RPV (60 dias etc.) NÃO confirmei; depende do ente (União/estado/município) e da lei local - consultar via "MCP de Lei".
- Modelo: o dono informa fase processual e ente devedor; o motor gera (a) data-âncora legal (corte 2/4 -> pagamento até 31/12 do ano seguinte), (b) distribuição de datas: massa no fim do exercício, cauda de atraso (inadimplência de estados/municípios), (c) três cenários: otimista (primeira data possível), base (data legal), pessimista (atraso de N meses + redução/correção incerta). Valor também com cenários (correção SELIC/IPCA-E conforme decisão, deságio de acordo). Sem ML: sem histórico suficiente; usar triangular/PERT ou lista discreta de cenários com probabilidades que o dono define, e mostrar como "faixa" no calendário, NÃO como data exata. Monte Carlo só para ver impacto no saldo.

## 7. Conclusões pedidas

### (1) Melhor como REGRA determinística (não ML)
- Datas: dia útil, feriados nacionais/estaduais/municipais, "quinto dia útil", ajuste p/ próximo/anterior dia útil, prazos legais.
- Juros, correção monetária, multa, pro rata, amortização (Price/SAC), índice publicado (IPCA/SELIC/TR).
- Impostos: tabelas e alíquotas vigentes (IRPF, DAS/Simples, INSS, ISS...), vencimentos de guias; regras mudam por lei (reforma tributária 2027) - versionar vigência por data.
- Parcelas e financiamentos com contrato conhecido; assinaturas e salário com regra confirmada; contratos de aluguel com reajuste; cartões (data de fechamento/vencimento).
- Recorrências já conhecidas: cadastro explícito vale mais que detecção.
Por quê: o resultado é exato e auditável; ML só adiciona erro. Testes de unidade com casos de fronteira.

### (2) O que vale ML/estatística
- Categorização de transações (classe leve) e fuzzy de merchants.
- Detecção de recorrências novas e anomalias (sugerir ao dono, que confirma).
- Valor e timing de receitas irregulares (PJ: faturamento, clientes) e despesas variáveis (ETS/Theta/média móvel + intervalos).
- Despesas esporádicas (Croston/SBA/TSB).
- Distribuição do saldo futuro (Monte Carlo/bootstrap) e intervalos calibrados (conformal).

### (3) Plano em camadas (sobe só se o backtest provar ganho)
- L0: regras determinísticas p/ tudo que é conhecido + baselines (ingênuo, sazonal ingênuo, média móvel 3/6/12) para a parte variável. Montar o harness de backtest (expanding window, MAE/MASE/cobertura) ANTES de qualquer modelo.
- L1: ETS/Theta e regressão linear com tendência+mês; Croston/SBA/TSB p/ séries intermitentes. Critério: MASE < 1 e melhor que a média móvel em maioria dos folds.
- L2: combinação simples (média/mediana de 2-3 modelos) + intervalos por bootstrap de resíduos ou conformal; critério: cobertura próxima do nominal (ex.: 80% nominal entre ~70-90%).
- L3: Monte Carlo de saldo (unindo regras + variável + datas incertas do precatório com cenários).
- L4 (opcional): random forest/GBM/SVR com features de lag/calendário; só entra se superar L2 por margem clara (ex.: >10% menor MAE) em backtest fora da amostra, e se o dono aceitar perda de interpretabilidade. Com <60 pontos, esperar que não supere.
- Governança: registrar versão do modelo, data do treino, métrica; reavaliar a cada trimestre; fallback automático p/ baseline se erro explodir; mostrar sempre a faixa, não só o ponto.

### (4) Armadilhas
- k-fold aleatório / vazamento de futuro (ex.: normalizar com a série inteira, features que usam dados posteriores).
- Escolher o "melhor" entre muitos modelos no mesmo backtest curto (seleção overfitada).
- sMAPE/MAPE com valores perto de zero; falta de baseline.
- Polinomial de grau alto e árvores extrapolando tendência (árvores não extrapolam).
- Tratar receita irregular como sazonal (ruído visto como padrão); sazonalidade com <2-3 ciclos.
- Outliers únicos (13º, restituição, venda de bem, precatório recebido) contaminando o treino: marcar e excluir/modelar à parte.
- Transferências entre contas próprias contadas como receita/despesa (duplicam).
- Intervalos otimistas sem checar cobertura; garantia conformal é aproximada em séries dependentes.
- Mudança de regime (troca de emprego, novo cliente, nova lei) sem detectar; reforma tributária 2027 muda regras - versionar.
- Data incerta tratada como data exata (precatório); litígio no STF pode alterar o regime.
- Prophet/darts: instalação pesada no Windows e pouco ganho; dependências sem travar versão.
- Dados pessoais: logs e arquivos de treino ficam locais; não mandar a serviços externos.

## Não confirmei / perguntas em aberto
- Licenças de numpy/scipy/scikit-learn/statsmodels/prophet (MIT/BSD) - conferir nos repositórios oficiais.
- Suporte conformal exato do AutoETS e do Croston em statsforecast; versão atual das APIs.
- Classificação ADI/CV²; Isolation Forest para anomalias; TF-IDF+LR para extratos brasileiros.
- Prazo de RPV por ente; desfecho das ADIs 7047/7064; texto vigente do art. 100 CF e do ADCT pós-EC 114.
- Para o dono: quantos meses reais por conta? PJ tem faturamento por cliente? Qual horizonte de previsão interessa (30/90/365 dias)? Quer faixa ou data única nos itens incertos? Há processo com precatório/RPV já expedido (ente devedor, fase)?
