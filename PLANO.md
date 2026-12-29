# PLANO — Controle financeiro particular (PF + CNPJ do dono)

> **Status: RASCUNHO v1.2 (28/12/2026) — escopo revisado (seção 11) e complementos aprovados (seção 12).** Consolidadas as 4 pesquisas (01 projetos/arquitetura/previsão, 02 MCP/MCP de Lei, 03 Open Finance, 04 normas/datas/valores/CNPJ). **Atenção: a seção 11 (revisão de escopo de 28/12) prevalece sobre as seções 2, 3.3, 4 e 10 onde houver conflito.** **Nenhum código será escrito antes da aprovação do dono.**
> Projeto particular: não usa nenhum sistema da empresa. Uso 100% local, offline por padrão.

---

## 1. Visão, usuários, escopo

**Visão.** Painel local, limpo (estilo Área do Cliente), cujo centro é o **calendário financeiro**: o que vence, o que se deve, o que se tem a receber e quando — para a PF e para o CNPJ do dono.

**Usuário.** Um só: o dono, no PC de casa (localhost). A IA do dono é um "segundo operador" que alimenta os dados via MCP.

**Dentro do escopo**
- Calendário de obrigações (impostos, parcelas, boletos), deveres (declarações, prazos) e direitos (salário, restituições, ações judiciais/precatórios/RPV, recebíveis).
- Duas entidades separadas e comparáveis: **PF** e **CNPJ** (com fronteira clara entre pró-labore, distribuição de lucros, etc.).
- Ingestão de extratos por MCP (1ª carga) e, depois, Open Finance gratuito.
- Motores determinísticos locais: datas, valores, análise de gastos/recebimentos, previsão.
- MCP de Lei como fonte de embasamento das regras (cada regra guarda fonte + vigência).

**Fora do escopo (o que NÃO é)**
- Não tem IA própria nem chama API de IA; a IA externa só conversa via MCP.
- Não é contador nem emite guias/declarações oficiais; calcula e lembra, o dono confere e transmite.
- Não é multiusuário, não é SaaS, não expõe porta para a internet.
- Não movimenta dinheiro (sem pagamento/PIX iniciado pelo sistema) — somente leitura bancária.
- Projeto particular, sem relação com sistemas ou repositórios de qualquer empresa.

## 2. Requisitos

| # | Requisito | Prioridade |
|---|---|---|
| R1 | Calendário financeiro (mês/semana/lista), filtros PF/CNPJ/tipo/status | MVP |
| R2 | Cadastro de obrigação / dever / direito / recebimento futuro, com recorrência | MVP |
| R3 | Importação de extratos via MCP (OFX/CSV/PDF já interpretados pela IA), idempotente e com revisão | MVP |
| R4 | Motor de datas: dia útil, feriados (nacionais/estaduais/municipais), prazos legais, antecipa/posterga | MVP |
| R5 | Motor de valores: juros, multa, correção monetária (índices), impostos, parcelas | MVP (básico) |
| R6 | Análise de gastos e recebimentos: **views de agregados no sistema; interpretação e padrões pela IA via MCP** (seção 11) | Fase 2 |
| R7 | Previsão **feita pela IA via MCP** (cenários), com baselines e placar de acerto no sistema; modelos próprios (linear, polinomial, k-NN, SVR, RF, Monte Carlo) **opcionais e desligados** (seção 11) | Fase 3 |
| R8 | Regras de negócio com fonte legal + vigência + versionamento | MVP (estrutura) |
| R9 | Leitura automática de contas **PF** via Meu Pluggy (grátis, até 5 conexões, somente leitura); CNPJ segue por OFX/CSV (ver 3.6) | Fase 4 |
| R10 | Painel visual tipo Área do Cliente | MVP |
| R11 | Backup cifrado, exportação, auditoria de alterações | MVP |
| R12 | **Planejamento financeiro pela IA** (quitar contas, guardar dinheiro, pedido livre) a partir dos padrões de gasto, como proposta conferida pelo simulador e aprovada pelo dono | Fase 2 |
| R13 | **Ingestão automática simples:** OFX/CSV por pasta monitorada; Open Finance (PF) atualiza sozinho; PDF/extrato bagunçado fica com a IA | MVP (pasta) / Fase 4 (Open Finance) |
| R14 | MCP em **uso contínuo**, não só na 1ª carga: contexto, planejamento, revisão mensal, reajuste de planos | MVP+ |

Requisitos não funcionais: offline por padrão; sem credenciais em arquivo; dados cifrados em repouso; reprodutibilidade (mesmo input → mesmo cálculo); toda previsão exibe intervalo/incerteza, nunca um número "seco".

## 3. Arquitetura (proposta inicial — validar com pesquisa)

**3.1 Local-first (pesquisa 01).**
- **Stack recomendada:** FastAPI (Python) + SQLite em modo WAL + React/Vite compilado e servido pelo próprio FastAPI em `127.0.0.1`. Sem Docker, Electron nem Tauri na v1 (Tauri só se o dono quiser app instalável, aceitando Rust e sidecar Python). Postgres/Docker: descartado para 1 usuário. Motores em Python (numpy/scikit-learn/statsmodels/statsforecast).
- **Por que:** um escritor por vez basta (dono + MCP); os motores já nascem em Python; é a opção mais leve de manter.
- **Cifra e backup:** BitLocker no disco + backup **restic cifrado 3-2-1** com teste mensal de restauração; SQLCipher é opcional (no Windows depende de wheels comunitárias). Recovery key do BitLocker e senha do restic ficam **fora do PC**.
- **Dinheiro e tempo:** valores em centavos (INTEGER) ou Decimal, **nunca float**; datas em UTC com exibição em America/Sao_Paulo; dias úteis pela tabela ANBIMA (inclui Carnaval/Corpus Christi no mercado financeiro) e feriados civis oficiais, importados e versionados por ano.
- **Análises:** DuckDB opcional, lendo o SQLite em modo somente leitura.
- **Execução:** `uv`/venv + atalho ou Task Scheduler (sobe ao abrir o atalho ou ao ligar — pergunta P12). Migrações com Alembic no início; migração e testes de restauração fazem parte do plano de testes.
- **Projetos de referência (nenhum tem calendário de obrigações e direitos — nicho livre):** copiar do **Actual Budget** (agenda com vários dias, "último dia", ajuste de fim de semana, valor exato/aproximado/faixa, casamento previsto × real em ±2 dias; falta feriado) e do **hledger/Beancount** (regras separadas dos fatos, previsão sob demanda, importação por regras com deduplicação, dados em formato aberto). Lições: Mint e Guiabolso acabaram (dado tem de ser seu e exportável); Sure/Maybe usa IA em nuvem por padrão (contra o requisito).
- **Ideias a incorporar:** reconciliação previsto × realizado guardando o id do lançamento que quitou o evento; "desde a última vez" (GnuCash) para listar o que venceu e pedir baixa; importadores por banco com regras declarativas; PF e CNPJ como livros/contas de topo com transferências marcadas (não tags soltas); feed iCal somente leitura com token (opcional) e painel "próximos N dias".
- **Armadilhas:** misturar previsto com realizado; recorrência sem estado (prevista/confirmada/baixada/pulada); deduplicação frágil; segredos de agregador sem cofre; tratar obrigação/direito como assinatura mensal.

**3.2 MCP (servidor próprio do projeto) — consolidado da pesquisa 02.** A IA do dono usa tools; o sistema nunca chama IA.
- **Transporte stdio** (processo filho do cliente de IA), sem porta de rede; HTTP local só se surgir 2º cliente (então 127.0.0.1 + validação de Origin + token local). Em stdio não há OAuth; o isolamento vem do SO.
- **Dois módulos separados:** *leitura* (conexão SQLite aberta em modo somente-leitura) e *escrita*. Annotations (readOnlyHint etc.) são só dica de UX, **não segurança**; a restrição é imposta no código.
- **Ingestão em 3 passos:** `extrato_analisar` (não grava) → `extrato_preview_importacao` (normaliza, marca duplicatas, sugere categorias, devolve **token** atrelado ao estado, com expiração curta) → `extrato_confirmar_importacao(token)` (grava numa transação; idempotente; UNIQUE pelo hash da transação = conta+data+valor+descrição normalizada+nº doc/FITID). Backup automático por lote. **Validação da carga:** saldo inicial + movimentos = saldo final.
- **IA lê por views mascaradas e escreve só em tabela de `propostas`** aprovada pelo dono na tela; toda chamada vai para **log de auditoria append-only** (sem valores/descrições).
- *Outras escritas (sempre em rascunho até confirmação):* `transacao_categorizar_lote`, `regra_categoria_propor/aceitar`, `obrigacao_cadastrar/alterar`, `evento_futuro_cadastrar` (com **origem/fonte obrigatória**).
- *Leitura/cálculo:* `calendario_listar`, `projecao_fluxo_caixa`, `simulacao_executar`, `gastos_resumo`, `recebimentos_resumo`, `saldo_por_conta`. *Resources:* `calendario://mes/AAAA-MM`, `regras://vigentes?data=`, `plano-de-contas://`. *Prompts:* roteiros "primeira carga" e "revisão mensal".
- **Sem tool de SQL livre**; resultados paginados e limitados; arquivos só dentro de pasta permitida (allowlist, sem path traversal).
- **Confirmação humana:** elicitation quando o cliente suportar (nunca para senha/chave); fallback = a tool devolve "pendências" e a IA pergunta no chat. Qual cliente de IA o dono usa define isso.
- **Ressalva de privacidade:** o servidor não sai da máquina, mas **o que a tool devolve vai para o provedor da IA (nuvem)**. Por padrão as tools devolvem o mínimo (agregados, ids, valores mascarados); linhas completas só mediante decisão do dono (pergunta P1).
- **Prompt injection:** descrição de transação/PDF é dado, nunca instrução; nada é executado a partir de campo de texto. Logs registram tool, duração, contagem e ids — **nunca** descrição/valor/conta.
- Ponto a confirmar antes de implementar: qual revisão da spec MCP é a vigente (há 2025-06-18, 2025-11-25, 2026-07-28 e draft).

**3.2.1 MCP de Lei.** Local, **somente leitura**, com cache em disco: busca no LexML (SRU/URN), obtém texto compilado do Planalto/Câmara e devolve **dispositivo + texto + URL + data de captura + hash**. Não existe MCP de lei oficial; há vários de terceiros (LeXML-mcp, brazil-legislation-mcp-server, mcp-brasil…) — **ler o código antes de usar/forkar, não instalar às cegas**. Regra de ouro: *a IA não decora lei*; o motor só usa regras gravadas no banco, cada uma apontando para uma citação capturada, e a lei chega pelo MCP de Lei para **propor/atualizar** regra com conferência humana. DOU via INLABS (cadastro gratuito) só se o dono quiser monitoramento. Pontos [NC]: endpoints atuais do LexML, API de normas da Câmara.

**3.3 Motores (determinísticos, testáveis).**
1. **Datas** (pesquisa 04) — **três funções de dia útil** (bancário, trabalhista com `sábado conta` parametrizado, tributário) e **estratégia por tributo**: `anterior` / `posterior` / `último dia útil do mês seguinte`. Tabela de feriados com tipo (`nacional`, `bancario`, `facultativo_federal`); móveis por Páscoa (Meeus/Gauss; teste: Páscoa 2027 = 28/03). 2027: 10 feriados nacionais, 3 no sábado (1/5, 20/11, 25/12); Carnaval e Corpus Christi (27/05) são só bancários. Pontos facultativos 2027 e calendário FEBRABAN 2027 ainda não publicados.
   | Tributo | Vencimento | Sem expediente |
   |---|---|---|
   | INSS contribuinte individual | dia 15 | próximo dia útil |
   | INSS/DARF da empresa | dia 20 | dia útil anterior |
   | FGTS (Digital) | dia **20** | dia útil anterior |
   | DAS Simples/MEI | dia 20 | próximo dia útil |
   | Carnê-leão, GCAP, renda variável | último dia útil do mês seguinte | — |
   | IRPJ/CSLL (Presumido) | último dia útil do mês seguinte ao trimestre | — |
   | Salário | 5º dia útil (sábado conta) | — |
2. **Valores** (pesquisa 04) — tabelas **versionadas por vigência**, índices (Selic, IPCA, INPC, TR) pela API SGS do BCB com cache.
   - Tributos federais em atraso: multa 0,33%/dia limitada a 20%; juros = Selic acumulada + 1% no mês do pagamento (Lei 9.430/9.065; soma × composição da Selic **[NC]**); usar a tabela de acréscimos da RFB.
   - IRPF mensal: redução da Lei 15.270/2025 desde 01/01/2026 (imposto zero até R$ 5.000/mês; redutor linear até R$ 7.350); dividendos: retenção de 10% sobre o **total** do mês se passar de R$ 50.000 de uma mesma PJ; IRPFM acima de R$ 600 mil/ano.
   - INSS: teto 2026 R$ 8.475,55; **teto 2027 não publicado**. Salário mínimo 2027 R$ 1.743,00 (só imprensa; falta o DOU).
   - MEI 2027: limite **R$ 110.000** (LC 238/2026); DAS-MEI = 5% do SM + ICMS/ISS (≈ R$ 87,15 + 1/5; CBS/IBS no DAS-MEI **[NC]**, parâmetro desligado).
   - Crédito: Price/SAC, IOF, CET; investimentos: rendimento e IR.
   - **Reforma tributária:** CBS/IBS como módulo **desligado** até haver vencimento oficial; no Simples, guardar a opção semestral (março/setembro). Alíquota de referência da CBS: pesquisa 04 cita 10,5% fixada pelo Senado, mas a 02 viu divergência (10,5% × 11,3%) → tratar como parâmetro editável "estimativa".
   - **Testes âncora oficiais:** FGTS 02/2027 → 19/02; DAS 02/2027 → 22/02; INSS CI 05/2027 → 17/05; salário jan/2027 → 07/01; carnê-leão 10/2027 → 29/10; IRRF sobre 6.000 → 394,54; dividendos 60.000 → retém 6.000; Price 945,60; SAC juros totais 1.300,00; IOF 197,90.
3. **Análise** — gastos/recebimentos por categoria, sazonalidade, recorrências detectadas, anomalias.
4. **Previsão (em camadas; só sobe se o backtest provar ganho):**
   - **L0** regras determinísticas para tudo que é conhecido (salário, parcela, imposto, juros, dia útil) + baselines (ingênuo, sazonal ingênuo, média móvel 3/6/12) e o **harness de backtest** montado ANTES de qualquer modelo (janela expansiva/deslizante, nunca k-fold aleatório; MAE, MASE e cobertura do intervalo — sMAPE evitado por causa de zeros).
   - **L1** ETS/Theta e regressão linear/polinomial de baixo grau com tendência+mês; Croston/SBA/TSB para despesas esporádicas. Critério: MASE < 1 e melhor que a média móvel na maioria das janelas.
   - **L2** combinação simples de 2–3 modelos + intervalos por bootstrap de resíduos ou conformal, com cobertura checada.
   - **L3** Monte Carlo do saldo futuro unindo regras, parte variável e datas incertas.
   - **L4 (opcional)** k-NN, SVR, random forest/GBM só se vencerem o L2 por margem clara (ex.: >10% menos MAE fora da amostra). Com 12–60 meses, o esperado é que não vençam; polinomial de grau alto e árvores extrapolando tendência são armadilhas.
   - Sempre mostrar **faixa**, nunca só o ponto; registrar versão do modelo, data de treino e métrica; fallback automático para baseline; reavaliar por trimestre; marcar outliers (13º, restituição, venda de bem, precatório) e excluir transferências entre contas próprias.
   - **ML/estatística também em:** categorização de transações, detecção de recorrência e anomalia (só *sugere*; o dono confirma).
   - **Precatório/RPV:** não é ML (sem histórico). Dono informa ente devedor e fase; o motor gera data-âncora legal (**EC 136/2025: corte em 1º de fevereiro** — substituiu o corte de 2 de abril da EC 114/2021; pagamento da União historicamente na 1ª quinzena de abril, limite 31/12 do exercício; correção IPCA + 2% a.a. limitada pela Selic), distribuição de datas e **três cenários** (otimista, base, pessimista com atraso de N meses e correção incerta). ADIs 7047/7064 no STF: desfecho **não verificado**. Algoritmo da pesquisa 04: classificar RPV × precatório (União: ≤ 60 SM; Estado/Município: limite da lei local, senão 40/30 SM), RPV ≈ autuação + 2 meses (a confirmar), precatório da União pelo corte de 01/02, saída sempre **{data provável, intervalo otimista(abril) × conservador(31/12), confiança, pendências}**; líquido = valor − 3% IR na fonte (União) − honorários − IR final por RRA. O cronograma CJF 2027 ainda não saiu: toda data é 'estimativa'.
5. **Regras** — avaliador de regras com vigência (a regra certa para a data do fato).

**3.4 Modelo de dados (entidades).**
`entidade` (PF/CNPJ) · `conta` · `transacao` (origem, hash p/ idempotência) · `categoria` · `recorrencia` · `obrigacao` · `direito` (inclui recebível incerto: valor, data estimada, probabilidade) · `evento_esperado` (data prevista + intervalo, faixa de valor, status prevista/confirmada/baixada/pulada, fonte legal ou documento, id do lançamento que quitou) · `modelo_previsao` (versão, treino, métrica) · `norma` · `citacao` (dispositivo, texto, data de captura, hash, URL) · `regra` (versão, parâmetros, `vigencia_inicio/fim`, aplica_se_a, status rascunho→conferida pelo dono→validada por contador, `substitui_regra_id`) · `aplicacao` (qual regra/versão gerou cada evento) · `indice_economico` (série histórica) · `feriado` · `importacao` (lote, auditoria) · `log_auditoria`.
Regras: nunca sobrescrever, sempre nova versão; consulta por `data_do_fato` em `[início, fim)`; **dia útil antecipa/prorroga é parâmetro da regra**, nunca fixo (DAS-MEI prorroga; outros tributos podem antecipar); rotina compara o hash da lei capturada com o texto atual e gera **alerta de revisão** (não altera regra sozinha); distinguir publicação × início de vigência × eficácia.
Ponto delicado: **recebível incerto** (precatório/RPV/ação) → data e valor como faixa + cenário, com `tipo_certeza` (previsto por norma / estimado / confirmado por documento) e fonte (processo/documento). Prazos legais de RPV/precatório **ainda não pesquisados**.

**3.6 Fontes de dados (pesquisa 03).**
- **Open Finance direto é inviável para pessoa física** (exige Diretório de Participantes, certificado ICP-Brasil, DCR, FAPI e certificação). Não montar receptora própria.
- **1ª carga (agora):** OFX/CSV de cada banco (PDF só se não houver), faturas de cartão, mais CNIS (Meu INSS) e extrato FGTS em PDF. OFX/CSV são preferíveis a PDF.
- **Fase autônoma PF:** **Meu Pluggy** (grátis, uso pessoal, até 5 conexões, somente leitura, atualização ~24 h) por conector local somente-leitura; polling baixo (1×/dia). Dado passa por terceiro (Pluggy) → o dono decide (P2). Termos oficiais **não confirmados**.
- **CNPJ:** manter OFX/CSV mensal; **não** conectar contas PJ ao Meu Pluggy até confirmar os termos (risco de violar "uso pessoal") e porque o consentimento PJ ainda é frágil.
- Consentimento sem teto fixo de 12 meses desde a Res. Conjunta 7/2023 (prazo conforme finalidade); planejar renovar ≥1×/ano. Histórico mínimo de 12 meses; mais que isso só por extrato oficial.
- Contingência: guardar sempre o último OFX/PDF mensal; se a oferta grátis mudar, voltar à importação manual sem perder histórico.
- Sem impacto em 2027 para leitura de extratos (JSR, RC nº 21 e agenda do Pix não quebram o uso pessoal); Pix Automático ampliará recorrências visíveis no extrato.

**3.7 Direitos e recebimentos futuros (pesquisa 04).** Além de precatório/RPV: restituição de IR (lotes e correção; lotes de 2027 **[NC]**), abono PIS/Pasep (abono 2027 começa em 15/02/2027), seguro-desemprego, acordos trabalhistas, FGTS e valores esquecidos. Todos entram como `evento_esperado` com selo **"estimativa"** até haver norma/calendário oficial.

**3.8 CNPJ (pesquisa 04).** Obrigações dependem do regime (pergunta P17): MEI (DAS dia 20, DASN-SIMEI até 31/05 **[NC]**), Simples (DAS dia 20 por PGDAS-D; DEFIS, Fator R, sublimite **não pesquisados**), Presumido (IRPJ/CSLL trimestral, ECD/ECF, EFD-Reinf; DIRF extinta desde 2025, substituída por eSocial/EFD-Reinf). Pró-labore: INSS 11% **[NC]** e IRRF pela tabela com a redução da Lei 15.270. **Separação PF × PJ:** conta e categoria separadas; três saídas da PJ para a PF (pró-labore, distribuição de lucros sujeita à retenção, reembolso/empréstimo documentado) com alerta de mistura patrimonial. Lucros apurados até 2025 e aprovados até 31/12/2025 ficam fora da retenção (transição, art. 6º-A §3º).

**3.5 UX.** Painel inicial com "próximos 30 dias", saldo projetado, alertas de vencimento, calendário, abas PF/CNPJ.

## 4. Fases

| Fase | Entrega | Critério de pronto |
|---|---|---|
| 0 | Plano aprovado + decisões das perguntas abertas | Dono aprova PLANO.md |
| 1 — MVP ✅ | Calendário + cadastro + importação via MCP (1ª carga) + 2 motores (datas e valores básicos) + backup | Carga real dos extratos conciliada; calendário correto de 3 meses conferido à mão |
| 2 ✅ | Análise de gastos/recebimentos; categorização assistida (regras declarativas + sugestão por histórico, sem IA externa); detecção de recorrência/anomalia como sugestão | Relatórios batem com extratos |
| 3 ✅ | Previsão em camadas L0→L3 (L4 opcional) com backtest | Harness pronto antes dos modelos; erro e cobertura exibidos por modelo |
| 4 ✅ (código + testes com cliente falso; sem credenciais do dono) | Meu Pluggy (PF) + conciliação automática; CNPJ continua por OFX/CSV | Conciliação sem intervenção para o fluxo comum |
| 5 ✅ | Regras de negócio autônomas para processos definidos; reforma tributária 2027 | Alertas sem pedir à IA |

## 5. Riscos
- **Dado financeiro sensível** em disco → cifrar, backup cifrado, sem nuvem, sem logs com valores.
- **Erro de cálculo tributário/legal** → toda regra com fonte+vigência; testes com casos oficiais; disclaimer de que não substitui contador.
- **Qualidade da extração dos extratos pela IA** → staging + revisão humana + idempotência (hash) + conferência de saldo.
- **Previsão sobre pouco histórico/recebível judicial** → faixas e cenários; nunca valor único.
- **Meu Pluggy:** terceiro vê seus extratos; limite de 5 conexões e de consultas mensais por produto; plano grátis pode mudar; chaves da API dão acesso aos dados (cofre do SO, nunca em arquivo/chat).
- **Perda da recovery key do BitLocker/senha do restic ou disco único do PC** = perda total → chaves fora do PC, backup 3-2-1 testado.
- **Previsão enganosa com poucos dados** (12–60 meses, irregulares) → baselines obrigatórios, backtest, faixas.
- **Dados PF e PJ misturados** (fronteira contábil/fiscal) → livros separados com transferências marcadas.
- **Vazamento via contexto da IA** (nuvem do provedor vê o que a tool devolver) → tools devolvem o mínimo.
- **Regra legal errada/desatualizada** → status de conferência, alerta de hash, aviso 'não substitui contador'; dependência de HTML do Planalto e de MCPs de lei de terceiros sem auditoria (cadeia de suprimentos).
- **Dado de 2027 que ainda não é norma** (IRPF 2027, teto INSS 2027, ITR, cronograma CJF 2027, pontos facultativos, FEBRABAN) → parâmetros editáveis com fonte, data e selo 'estimativa'.
- **Leitura por resumo:** parte das regras da pesquisa 04 está marcada O-ind/NC; antes de codificar cada uma, confirmar o texto literal via MCP de Lei.
- **Prazo vencendo agora:** saque do abono PIS/Pasep 2026 termina em **30/12/2026** (o dono deve conferir se tem direito a sacar).
- **Prompt injection** via texto de extrato/PDF/lei.
- **Serviços online de conversão OFX/PDF** enviam dado para fora → proibidos.
- **Mudanças legais 2027:** CBS começa em 01/01/2027 (LC 214/2025); Res. CGSN 199/2026 (DOU 22/12/2026) alterou a CGSN 140/2018; alíquota de referência diverge entre fontes e **não deve ser usada sem fonte oficial** → regras versionadas por vigência. Calendário do DAS-MEI 2027 (dia 20) precisa conferir fins de semana/feriados reais.
- **Perda do PC** → backup testado.

## 6. Privacidade e segurança
Sem credenciais/chaves em arquivo (usar cofre do SO/Windows Credential Manager); bind só em localhost; MCP local (stdio/localhost) com escopo mínimo; dados reais jamais em exemplos/testes (usar dados sintéticos); nada de commit/push/GitHub sem pedido do dono.

## 7. Testes
Testes unitários dos motores com casos de referência oficiais; testes de propriedade em datas (dia útil/feriado); backtesting dos modelos; importação com extratos **sintéticos**; teste de restauração de backup; checklist de reconciliação manual na 1ª carga.

## 8. Perguntas em aberto para o dono (rascunho)

**Escopo e perfil**
1. Regime do CNPJ (MEI, Simples, Presumido, Real)? CNAE/atividade principal? Há funcionários/pró-labore?
2. Estado/município de domicílio (feriados e tributos locais)?
3. PF: declara IRPF completo ou simplificado? Tem carnê-leão, aluguéis, investimentos, dependentes?
4. Quais obrigações do CNPJ o sistema deve controlar vs. o contador já cuida? (DCTFWeb, DAS, FGTS, eSocial…)

**Dados e bancos**
5. Quantos bancos/contas/cartões e quais instituições (para saber formatos de extrato e cobertura Open Finance)?
6. Quanto histórico importar na 1ª carga (12, 24, 60 meses)?
7. Cartão de crédito: importar fatura e parcelas futuras?

**Direitos / recebíveis**
8. Quais recebimentos futuros existem (salário, ação judicial, precatório/RPV, restituição, aluguel)? Já há estimativa de data/valor?
9. Como tratar incerteza: prefere cenários (otimista/provável/pessimista)?

**Produto**
10. Alertas: só na tela, ou também e-mail/notificação do Windows (única saída de rede além de MCP/Open Finance)?
11. Qual IA/cliente se conecta ao MCP (para ajustar o contrato das tools)?
12. Prioridade entre os motores se o MVP precisar ser enxuto?
13. PF e CNPJ no mesmo banco de dados com separação lógica, ou bases separadas?
14. Quer HTML no padrão limpo do plano para leitura?

**CNPJ, tributos e direitos (da pesquisa 04)**
P17. O CNPJ é MEI, Simples ou Presumido? Tem empregados ou paga pró-labore?
P18. Retira lucros acima de R$ 50 mil/mês? Existe ata de lucros apurados até 2025 e aprovados até 31/12/2025? Renda anual esperada acima de R$ 600 mil (IRPFM)?
P19. Ações judiciais/precatórios/RPV: ente devedor, data de expedição, valor, preferências (idoso/doente/PCD, alimentar), há cessão de crédito?
P20. Optante do saque-aniversário do FGTS? Tem abono PIS/Pasep a sacar até 30/12/2026?
P21. Prazos trabalhistas com `sábado conta` (padrão) ou só seg–sex?
P22. Estimativas de 2027: mostrar com selo "estimativa" ou só após publicação oficial?

**Privacidade e IA (da pesquisa 02/03)**
P1. O que as tools podem devolver à IA (que roda em nuvem): só agregados/mascarado, ou linhas completas?
P2. Aceita que a Pluggy (terceiro) veja os extratos PF na fase autônoma? Se não, só OFX/PDF manual mensal.
P3. Qual cliente de IA (suporta elicitation, resources, prompts)?
P4. Prefere revisar/forkar um MCP de lei de terceiros ou construir o próprio?
P5. Quem valida as regras: você, o contador? Quer o status 'validada por contador'?
P6. Quer pesquisa dedicada sobre prazos de RPV/precatório?
P7. Quer monitoramento do DOU (INLABS exige cadastro)?
P8. Contas do CNPJ: PJ de banco comum, MEI ou conta PF usada pela empresa? Alguma passa de 5 conexões somadas com a PF?
P9. Quais bancos exportam OFX (Nubank/Inter não confirmados)?

**Dados e previsão (da pesquisa 01)**
P10. Quantos meses reais de histórico por conta? O CNPJ tem faturamento por cliente?
P11. Horizonte de previsão que interessa (30/90/365 dias)? Quer faixa ou data única nos itens incertos?
P13. Há precatório/RPV já expedido (ente devedor, fase processual)?
P14. Alguma escrita automática sem aprovação é aceitável (ex.: reconciliação)?

**Infra**
P12. O sistema sobe sozinho ao ligar o PC ou só ao abrir o atalho?
P15. Windows Pro (BitLocker) com TPM? Onde guarda recovery key e senha do restic? Cifrar o arquivo (SQLCipher) ou BitLocker + backup cifrado basta?
P16. Destinos de backup (HD externo, nuvem cifrada no cliente, segundo local)?
15. Windows no PC de casa? Aceita Python instalado? Onde fica o backup (disco externo, pen drive, outro PC)?
16. Orçamento zero? (impacta Open Finance, que depende de parceiro gratuito.)

---

## 9. Consolidação da pesquisa (a preencher)
- [x] `01-projetos-parecidos-e-motores.md` — consolidado em 3.1, 3.3 (previsão), 3.4, fases 2–3, riscos (v0.3).
- [x] `02-mcp-e-mcp-de-lei.md` — consolidado em 3.2, 3.2.1, 3.4, 5 (v0.2).
- [x] `03-open-finance.md` — consolidado em 3.6, fase 4, 5 (v0.2).
- [x] `04-normas-datas-valores-cnpj.md` — consolidado em 3.3 (datas/valores), 3.7, 3.8, riscos e perguntas (v1.0-candidata).

As 4 pesquisas foram consolidadas. Próximo passo: aprovação do dono (e respostas às perguntas da seção 8).

---

## 10. EVOLUÇÃO / DÍVIDA TÉCNICA PLANEJADA (pedido do dono, 28/12/2026)

Princípio: **a v1 é deliberadamente simples e a evolução já está escrita.** Nenhum modelo mais complexo entra sem vencer o baseline em backtest. Os gatilhos abaixo são hipóteses a calibrar com os dados reais; os números (X%, 24 meses) são pontos de partida, não fatos pesquisados. Detalhe vivo, marcadores e pendências: `ROADMAP.md` (raiz).

### 10.1 Regras de desenho que valem para todo motor
- **Marcador padronizado no código** (futuro): `# EVOLUIR(motor, vN): <o que falta> | gatilho: <condição> | aceite: <backtest>` em cada ponto onde a v1 simplifica. Um teste/lint lista todos os marcadores e o ROADMAP os espelha (nenhum marcador órfão).
- **Interface única de modelo de previsão (plugável):** contrato `Previsor` com `ajustar(serie, contexto)`, `prever(horizonte) → {ponto, intervalo_inf, intervalo_sup, nivel}`, `nome`, `versao`, `requisitos_minimos` (ex.: nº de pontos). Registro de modelos com **flag por modelo** (ligado/desligado em configuração); v1 liga apenas baseline(s), ETS/Theta e a combinação simples; os demais existem como stubs desligados.
- **Harness de backtest desde o dia 1:** janela deslizante/expansiva (nunca k-fold aleatório), MAE, MASE e cobertura do intervalo, relatório por modelo e por série; roda antes de qualquer modelo novo ser habilitado.
- **Testes que travam o baseline:** um teste de "porta de entrada" falha se um modelo habilitado não superar o melhor baseline pelo critério do motor (ex.: MASE < 1 e menor MAE na maioria das janelas); modelo novo só entra por flag após passar. Fallback automático ao baseline se o erro explodir em produção.
- **Versionar tudo:** modelo, data de treino, métrica, parâmetros, regra legal usada.

### 10.2 Quadro por motor

| Motor | Estado inicial (v1) | Limitações conhecidas | Próximas versões | Gatilho para evoluir | Critério de aceite (backtest/teste) |
|---|---|---|---|---|---|
| **Datas** | Dia útil, feriados nacionais + UF/município do dono (ANBIMA e civil), antecipa/prorroga como parâmetro da regra, "N-ésimo dia útil" | Feriado municipal manual; regras de prazo processual (RPV/precatório) fora; pontos facultativos | v2: prazos processuais e contagem em dias corridos × úteis por norma; importação automática de feriados; v3: calendário por ente devedor | Aparecer obrigação com prazo processual ou feriado local não coberto | Suíte de datas-fronteira (virada de ano, Carnaval, Corpus Christi, fim de semana) 100% verde; divergência zero contra calendário oficial dos 3 últimos anos |
| **Valores** | Juros simples/compostos, multa/mora, correção por série de índice carregada à mão, parcelas Price/SAC, tabelas vigentes por data | Impostos do CNPJ ainda não detalhados; reforma tributária 2027 (CBS/IBS); sem pro rata complexo; índices sem atualização automática | v2: carga automática de índices (IPCA/SELIC/TR) e tabelas de imposto versionadas por vigência; v3: CBS/IBS e regimes do CNPJ; simulação de cenários de parcelamento | Mudança de lei/tabela; regime do CNPJ confirmado; índice novo | Casos de referência oficiais (calculadoras/guias oficiais) com diferença ≤ R$ 0,01; regra errada para a data do fato = teste falha |
| **Gastos** | Totais por categoria e mês, média móvel, top variações, detecção de recorrência por regra simples | Categorias manuais no início; transferências entre contas próprias podem contar em dobro; sem sazonalidade | v2: sazonalidade, orçamento por categoria, normalização de outliers (13º, restituição); v3: anomalias estatísticas | ≥ 12 meses de dados categorizados; > 5% das transações sem categoria; falsos positivos de transferência | Relatório bate com extrato (soma por conta); transferências próprias excluídas em 100% dos casos de teste |
| **Recebimentos** | Recebimentos conhecidos por regra (salário, aluguel) + média móvel do variável (faturamento PJ) | Receita irregular tratada como estável; sem cliente a cliente | v2: ETS/Theta por fonte de receita; v3: probabilidade de atraso por pagador; cenários de faturamento PJ | ≥ 24 meses ou ≥ 3 ciclos sazonais; erro do baseline > X% | MASE < 1 e cobertura do intervalo próxima do nominal (ex.: 80% nominal entre ~70–90%) |
| **Previsão** | L0 regras + baselines (ingênuo, sazonal ingênuo, média móvel 3/6/12); L1 ETS/Theta e regressão linear com tendência+mês; L2 combinação simples com intervalo por bootstrap | Poucos dados (12–60 meses irregulares); intervalos podem ser otimistas; sem Monte Carlo do saldo | v2: Croston/SBA/TSB (despesas esporádicas), conformal; v3: **Monte Carlo do saldo**, polinomial de grau baixo, ARIMA/SARIMA; v4 (opcional): **k-NN, SVR, random forest/GBM** | ≥ 24 meses de dados; MAPE/MASE do baseline acima do limite definido (ex.: MAPE > X%); mudança de regime detectada | Novo modelo só habilita por flag se superar o L2 por margem clara (ex.: > 10% menos MAE fora da amostra) em ≥ N janelas e sem piorar a cobertura; senão fica desligado |
| **Categorização** | Regras declarativas por descrição/beneficiário + sugestão por histórico (sem IA externa); a IA do dono propõe, o dono confirma | Descrições ruidosas; novos estabelecimentos; conflito entre regras | v2: fuzzy de beneficiários; v3: classificador leve (ex.: TF-IDF + regressão logística) só como *sugestão* | ≥ 500–1.000 transações já confirmadas; taxa de correção manual > Y% | Acurácia ≥ meta em conjunto de validação separado por tempo (não aleatório); nunca aplica sem confirmação |
| **Precatório/RPV** | Dono informa ente devedor e fase; motor gera data-âncora legal (EC 136/2025: corte 1º/fev; pagamento até fim do exercício seguinte), 3 cenários (otimista/base/pessimista) | Prazo de RPV por ente `[NC]`; ADIs 7047/7064 `[NC]`; sem histórico estatístico | v2: tabela de prazos por ente via MCP de Lei com conferência; v3: distribuição de datas (triangular/PERT) e correção/deságio por cenário; ligação ao Monte Carlo do saldo | Decisão do STF; processo com precatório expedido; dados de atraso do ente | Teste com casos conhecidos; cenários sempre exibidos como faixa; mudança de regra gera alerta, não recálculo silencioso |
| **Open Finance** | **Sem automação**: OFX/CSV/PDF por MCP; fase 4 = Meu Pluggy só para PF (5 conexões, leitura, ~1×/dia) | Termos oficiais e uso por CNPJ `[NC]`; dado passa por terceiro; consentimento a renovar ≥ 1×/ano | v2: conector local somente-leitura com conciliação automática; v3: CNPJ se os termos permitirem; trocar de agregador se a oferta grátis mudar | Dono aceitar agregador (P2); termos confirmados | Conciliação sem intervenção para o fluxo comum; zero duplicata em reimportação; chaves só no cofre do SO |
| **MCP de Lei** | Consulta LexML/Planalto com cache, devolve dispositivo+texto+URL+data+hash; regra gravada manualmente com citação; alerta quando o hash mudar | Parser do HTML do Planalto frágil; endpoints do LexML `[NC]`; sem DOU | v2: monitoramento de mudança por hash e fila de revisão; v3: DOU/INLABS; propostas de regra pela IA com diff | Primeira regra quebrada por mudança de lei; dono pedir DOU (P7) | Leis-âncora (LC 123/2006, LC 214/2025, Lei 8.213/1991) parseadas com artigos corretos; mudança de texto detectada em teste com fixture |

### 10.3 Ordem sugerida de evolução
1. Harness de backtest + baselines (fase 1) → 2. ETS/Theta + combinação (fase 3) → 3. Monte Carlo do saldo → 4. Modelos de ML (k-NN/SVR/RF) **somente** se o gatilho disparar. Categorização/anomalia por ML permanece como sugestão em qualquer versão.

### 10.4 O que é entregue já no desenho (sem código até o plano ser aprovado)
`ROADMAP.md` na raiz (itens por motor, convenção `EVOLUIR`, lista de pendências); esta seção; e, na fase 1 (após aprovação), esqueleto com a interface `Previsor`, o registro por flag, o harness e o teste "porta do baseline".

---

## 11. REVISÃO DE ESCOPO (pedido do dono, 28/12/2026) — IA em uso contínuo e sistema enxuto

**Decisão do dono:** o MCP não serve só para importar dados antigos; é **uso contínuo**. Para não ter um backend grande e complexo, a parte analítica e de planejamento fica com a IA; o sistema faz o básico e as contas pequenas. As propostas da IA devem incluir **planejamentos financeiros** a partir dos padrões de gasto: quitar contas, guardar dinheiro ou o que o dono pedir.

### 11.1 Nova divisão de trabalho
| Sistema (determinístico, sem IA, sempre ligado) | IA do dono, via MCP (uso contínuo) |
|---|---|
| Receber extratos OFX/CSV (pasta monitorada), deduplicar, popular, conciliar previsto × realizado | Ler PDFs e extratos não estruturados; categorizar; achar padrões, recorrências e anomalias |
| Atualizar contas pelo Open Finance (PF, fase 4) | Analisar gastos e recebimentos; prever com cenários |
| Calendário, dia útil, vencimentos, **contas pequenas** (juros, parcelas, multa, correção por índice) | **Planejar:** quitar contas, guardar dinheiro, pedido livre; revisão mensal; reajuste quando houver desvio |
| Agregados e views baratas (totais por categoria, médias, saldos), regras de categoria declarativas | Propor regras legais com citação (MCP de Lei) |
| **Simulador determinístico** e **guardião** que conferem qualquer plano | Tudo entra como **proposta**; nada vale sem aprovação |

### 11.2 Ciclo do planejamento
1. O dono pede (ex.: "quitar o cartão até junho", "guardar R$ 20 mil em 12 meses", ou texto livre).
2. A IA lê o **contexto** no nível de detalhe permitido e testa ações no simulador do sistema.
3. A IA grava uma **proposta de plano**: objetivo, premissas, ações com datas e valores, impacto, 3 cenários, riscos.
4. O **guardião** confere a aritmética (refeita pelo simulador), as restrições (saldo nunca abaixo do mínimo do dono) e marca premissas e estimativas.
5. O dono aprova o plano inteiro ou ação por ação; as ações viram **eventos planejados** no calendário (lembretes — **o sistema não move dinheiro**).
6. O sistema acompanha a **aderência** (planejado × realizado); se desviar, a IA propõe ajuste (nova versão do plano).

### 11.3 Mudanças no MCP (acrescentar à seção 3.2)
- *Leitura:* `planejamento_contexto(periodo, nivel)` (padrões de gasto, folga mensal, dívidas e vencimentos, recorrências, metas); `plano_acompanhar(plano_id)`; resources `padroes://gastos`, `dividas://`, `metas://`; prompts "planejar quitação", "criar reserva", "pedido livre", "revisão mensal".
- *Cálculo:* `plano_simular(acoes[], horizonte)` — saldo dia a dia, juros pagos, violações de saldo mínimo; usado pela IA e pelo guardião.
- *Escrita (só rascunho/proposta):* `plano_propor(plano)`, `meta_cadastrar`, `divida_cadastrar`, `previsao_registrar` (para o placar).
- **Níveis de detalhe que a IA enxerga** (decisão do dono, P1): **N0** totais por categoria e mês; **N1** + estabelecimentos mascarados/agrupados (sugerido como padrão); **N2** linhas completas. Planejamento funciona bem em N0/N1.
- **Limite do planejamento:** metas, prazos e cortes de gasto. **Sem recomendar produtos de investimento específicos** nem aconselhamento regulado; avisos de que não substitui profissional.

### 11.4 Impacto nos motores (substitui, no que conflitar, as seções 3.3 e 10)
- **Mantidos no sistema:** datas, contas pequenas, agregados, conciliação, simulador, guardião, baselines simples (média móvel, ingênuo, sazonal ingênuo).
- **Passam para a IA:** análise de gastos/recebimentos e previsão (L1 em diante). O **harness de backtest** continua, mas agora mede a **IA**: cada previsão registrada é comparada ao realizado e ao baseline (**placar de acerto**); se a IA piorar que o baseline, o painel avisa.
- **Modelos próprios** (ETS/Theta, regressão linear/polinomial, k-NN, SVR, random forest, Monte Carlo): **opcionais e desligados** por flag, para o futuro; só entram se o placar mostrar que a IA erra de forma recorrente num ponto específico e um modelo simples a supera. A interface `Previsor` e o teste "porta do baseline" permanecem (agora também servem para validar a IA).
- **Precatório/RPV:** a IA propõe a janela e os cenários, o sistema guarda o evento com intervalo e confiança.

### 11.5 Mudanças no modelo de dados e nas fases
- Novas entidades: `meta`, `divida`, `plano` (versão, objetivo, premissas, status), `acao_planejada` (liga-se a `evento_esperado` com origem = plano), `previsao_ia` (para o placar), `nivel_detalhe_ia` (configuração).
- **Fase 1 (MVP):** + importação automática OFX/CSV por pasta + simulador e guardião (base dos planos).
- **Fase 2:** **contexto por MCP + planos** (quitar, guardar, pedido livre) + painel "Planos" e aprovação por ação. Categorização/análise passam a ser feitas pela IA (sistema só guarda regras e views).
- **Fase 3:** acompanhamento de aderência + registro e placar das previsões da IA; precatório em cenários.
- **Fase 4:** Open Finance PF atualizando sozinho. **Fase 5:** regras autônomas e, só se o placar justificar, modelos próprios.

### 11.6 Novos riscos
- **Mais dado vai para a nuvem da IA** (planejamento exige padrões de gasto) → níveis N0/N1/N2 configuráveis; padrão N1; log sem valores; pergunta P1 vira decisão **crítica**.
- **IA errar a conta ou ser otimista demais** → simulador refaz tudo; placar de acerto; 3 cenários; premissas visíveis.
- **Plano que quebra o caixa** → guardião rejeita proposta que viole o saldo mínimo.
- **Confundir plano com aconselhamento financeiro** → só metas e cortes, sem produto de investimento; aviso padrão.
- **Dependência da IA no uso diário** (disponibilidade, mudança de modelo/custo) → o sistema funciona sozinho no básico (calendário, importação, alertas) mesmo sem a IA.
- **Prompt injection** em dado importado afetando um plano → texto de extrato é só dado; toda ação passa por aprovação.

### 11.7 Novas perguntas ao dono
P23. Nível de detalhe que a IA pode ver para planejar: N0, N1 (sugerido) ou N2?
P24. Saldo mínimo de segurança (valor) que nenhum plano pode violar? Em PF e em CNPJ?
P25. Quais objetivos já quer cadastrar (dívidas a quitar, metas de reserva, compras planejadas) e com que prazos?
P26. Como acompanhar o plano: alerta quando desviar X% do planejado? Frequência da revisão mensal?
P27. Quer que o sistema liste, nos planos, ações que mexem no CNPJ (pró-labore, distribuição de lucros) ou só PF por enquanto?
P28. Qual IA/cliente vai fazer o planejamento, e há algum limite de custo ou de uso por mês?

### 11.8 Plano agnóstico e integração com o calendário (refinamento do dono, 28/12/2026)
O plano **não é um tipo fixo** (quitar ou guardar eram só exemplos). É uma estrutura genérica que a IA preenche para qualquer objetivo.
- **`plano`:** nome, objetivo em texto livre, entidade (PF/CNPJ), horizonte, restrições (ex.: saldo mínimo), premissas, status (proposta → aprovado → em acompanhamento → concluído/cancelado), versão.
- **`acao_planejada`:** data (ou janela início–fim), **tipo**, descrição, valor-alvo ou teto, categoria, **motivo** ("por quê", ligado ao padrão de gasto que a IA viu), economia esperada, condição opcional, status (planejado / cumprido / desviado, preenchido pela conciliação com o extrato).
- **Tipos iniciais (extensíveis):** 💡 economizar · 🐷 guardar/separar · 🛒 comprar (com teto e data) · 🧾 gastar até (teto por categoria e período) · 💳 pagar/antecipar · 💰 receber · 🔍 revisar. Novos tipos entram como dado, sem mudar o motor.
- **No calendário:** cada ação aparece na sua data com ícone, cor por tipo e valor ("Guardar R$ 500", "Comprar notebook, teto R$ 4.000", "Teto de delivery R$ 450 no mês"); tetos de período aparecem como faixa nos dias da janela; ação de plano **não aprovado aparece tracejada** (pré-visualização); filtro para ligar/desligar cada plano; clique mostra plano, motivo, valor e status. O sistema **não move dinheiro**: só informa o que fazer.
- **Guardião de capacidade (genérico):** soma os compromissos de todos os planos ativos (guardar, comprar, tetos) e compara com a folga habitual + economias previstas; avisa quando os planos juntos não cabem no orçamento e quando violam o saldo mínimo.
- **Vários planos ao mesmo tempo**, PF e CNPJ, cada um com chave "mostrar no calendário". O protótipo (`plano-visual.html`, aba Planos) usa exemplos propositalmente variados: reserva de emergência, compra de um item, redução de gastos variáveis e reserva de impostos do CNPJ.
- **Acompanhamento:** ao conciliar o extrato, cada ação vira cumprida ou desviada; a revisão mensal da IA lê esse resultado e propõe uma nova versão do plano.

---

## 12. COMPLEMENTOS APROVADOS (28/12/2026) — seis itens

Todos são **determinísticos e locais**, exceto onde a IA é citada. Visualização: `plano-visual.html`.

### 12.1 "Quanto posso gastar hoje" (envelopes)
- Por categoria: limite (vindo de plano ou do padrão de gastos), gasto no período, resta, ritmo diário.
- **Livre hoje** = menor saldo previsto entre hoje e a próxima entrada de dinheiro (descontando vencimentos, reservas e planos); mostra 0 e o motivo quando gastar levaria o caixa ao vermelho.
- Dados: `envelope` (categoria, período, limite, origem = plano/padrão). MCP (leitura): `envelopes_listar`, `livre_hoje`.

### 12.2 Dias críticos do caixa
- O sistema projeta o **saldo dia a dia** (eventos do calendário + reservas dos planos + gasto variável habitual), separado por entidade (PF/CNPJ), e marca no calendário **dia no vermelho** (saldo < 0) e **caixa apertado** (saldo abaixo de um limiar, hoje R$ 300, configurável).
- Clicar no dia mostra saldo, movimentos e **sugestões** (propostas da IA: mover vencimento do cartão, antecipar recebimento, adiar reserva). O painel lista os trechos críticos dos próximos 30 dias com a data em que o saldo volta ao positivo.
- É a base do guardião (saldo mínimo, P24). MCP: `caixa_projetar(entidade, horizonte)`.

### 12.3 Cartão de crédito e parcelas futuras
- Entidades: `cartao` (fechamento, vencimento), `fatura` (aberta/fechada/paga, valor), `compra_parcelada` (valor da parcela, parcela atual/total, término).
- O calendário mostra **fechamento e vencimento** da fatura e cada parcela já assumida; o caixa projetado e o guardião **sempre** consideram o que já está comprometido antes de aceitar um plano.
- Importação: faturas por OFX/CSV (ou PDF pela IA, com conferência do total).

### 12.4 Primeira carga guiada
- Fluxo por conta: escolher → importar → conferir saldo (inicial + movimentos = final) → aprovar lote → concluir. OFX/CSV entram sozinhos (pasta); PDF e extratos ruins passam pela IA, com conferência.
- **Backup automático antes de cada lote e "Desfazer lote"** (restaura o estado anterior, sem perda). Diferença de saldo **bloqueia** a aprovação até ser explicada (a IA pode localizar o lançamento faltante como proposta).
- Entidades: `lote_importacao` (conta, origem, período, linhas, duplicadas, diferença de saldo, status, backup_id).

### 12.5 Simulador "E se?"
- Cenários sobre o caixa projetado: perder uma receita por N meses, imprevisto de R$ X, compra à vista, mudar vencimento do cartão, entrada do precatório (estimativa), plano sem economia.
- Saída: menor saldo e data, dias no vermelho (antes × depois), saldo final, efeito sobre os planos (o guardião sugere pausar reserva ou adiar compra). **Não altera dados.** MCP: `cenario_simular(parametros)`.

### 12.6 Pacote do contador e preparo do IR
- **Fechamento mensal do CNPJ:** checklist (receitas por cliente, notas, extratos PJ conciliados, despesas, retenções e impostos pagos, pró-labore/INSS, distribuição de lucros) e geração local de resumo em PDF e planilhas CSV. Nada sai do PC sem ação do dono.
- **IRPF:** ao longo do ano, marcação de despesas dedutíveis (saúde, educação, previdência, doações) com cobrança de comprovantes faltantes e reunião dos rendimentos (inclui retenção de dividendos da Lei 15.270). Calendário do IRPF 2027 ainda não publicado: usar padrão anterior como **estimativa**. O sistema **não declara**: dono e contador conferem e transmitem.

### 12.7 Impacto nas fases
- **Fase 1 (MVP):** + 1ª carga guiada com desfazer lote, cartão e parcelas, dias críticos do caixa, "quanto posso gastar hoje".
- **Fase 2:** + "E se?" e pacote do contador/IR (a IA ajuda a categorizar despesas dedutíveis).
- **Notificações:** apenas avisos locais do Windows (sem e-mail), conforme recomendação; decisão do dono pendente (P29).

### 12.8 Novos riscos
- **Projeção de caixa errada** (evento esquecido, data de recebimento incerta) → rótulo "estimativa", margem de segurança (limiar de caixa apertado) e comparação previsto × realizado.
- **Saldo inicial desconhecido** → a 1ª carga exige conferir o saldo de cada conta antes de liberar a projeção.
- **Pacote do contador com dado sensível** → gerado só localmente, em pasta cifrada; o envio é ação manual do dono.
- **Falsa sensação de segurança no IR** → aviso de que não substitui contador e marcação das pendências.

### 12.9 Novas perguntas
P29. Notificações: só avisos locais do Windows, ou também outro canal? Com que antecedência avisar vencimentos e dias críticos?
P30. Limiar de "caixa apertado" (hoje R$ 300) e saldo mínimo por entidade (P24).
P31. Cartões: quantos, datas de fechamento/vencimento, e as compras parceladas em andamento.
P32. Quem é o contador do CNPJ e que formato ele aceita (PDF, CSV, outro)?
P33. Despesas dedutíveis: quer que a IA categorize e cobre comprovantes durante o ano?
