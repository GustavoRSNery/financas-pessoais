# ROADMAP — evolução e dívida técnica planejada

> Documento vivo. Criado em 28/12/2026 a pedido do dono. **Nenhum código existe ainda**; o plano (`PLANO.md`) aguarda aprovação. Aqui ficam: o que a v1 simplifica de propósito, quando evoluir e quais dúvidas ainda estão abertas.
> Quadro por motor (estado inicial, limitações, próximas versões, gatilho, critério de aceite): `PLANO.md`, seção 10.2.

## 0. Revisão de escopo (28/12/2026) — vale sobre o resto deste arquivo
O MCP passa a ser **uso contínuo**: a IA analisa, prevê e **planeja** (quitar contas, guardar dinheiro, pedido livre) a partir dos padrões de gasto. O sistema fica enxuto: recebe extratos e Open Finance sozinho, cuida do calendário e das contas pequenas e **confere** todo plano com um simulador e um guardião. Modelos próprios de previsão (ETS, linear, polinomial, k-NN, SVR, random forest, Monte Carlo) viram **opcionais e desligados**; entram só se o placar de acerto da IA justificar. Detalhes: `PLANO.md` seção 11.

Itens de evolução novos (marcadores `EVOLUIR`): `planejamento` (v1: plano genérico com ações datadas de 7 tipos, simulador, guardião de capacidade e exibição no calendário; v2: metas múltiplas e priorização entre objetivos; v3: planos que combinam PF e CNPJ), `previsao_ia` (v1: registro e placar vs baseline; v2: recalibração automática; v3: modelo próprio só se superar a IA) e `ingestao` (v1: OFX/CSV por pasta; v2: Open Finance PF; v3: PDFs por IA com conferência de saldo).

### Complementos aprovados (seção 12 do PLANO)
Novos marcadores: `caixa` (v1: projeção diária por entidade, dias no vermelho, livre hoje; v2: aprendizado do gasto variável por dia da semana; v3: sugestões automáticas validadas pelo simulador), `cartao` (v1: fatura e parcelas; v2: detecção de parcelamento nos extratos), `carga` (v1: OFX/CSV + PDF por IA, conferência de saldo, desfazer lote; v2: reimportação incremental), `whatif` (v1: 6 cenários prontos; v2: cenários livres pela IA; v3: combinação de cenários), `contador` (v1: pacote mensal CNPJ + marcação de despesas dedutíveis; v2: informe de rendimentos e checklist do IRPF; v3: integração conforme o formato do contador).

## 1. Convenção de marcadores no código

Em todo ponto onde a v1 é simplificada, deixar um comentário no formato:

```
# EVOLUIR(<motor>, <vN>): <o que falta> | gatilho: <condição> | aceite: <como provar>
```

Motores válidos: `datas`, `valores`, `gastos`, `recebimentos`, `previsao`, `previsao_ia`, `planejamento`, `ingestao`, `caixa`, `cartao`, `carga`, `whatif`, `contador`, `categorizacao`, `precatorio`, `openfinance`, `mcp_lei`, `mcp`.
Exemplos (ilustrativos, sem código real):
- `# EVOLUIR(previsao, v3): Monte Carlo do saldo | gatilho: >=24 meses de dados | aceite: cobertura do intervalo 70-90% no backtest`
- `# EVOLUIR(datas, v2): feriado municipal por cadastro | gatilho: obrigacao local nao coberta | aceite: suite de datas-fronteira verde`

Regra de manutenção: um teste varre o código, lista os marcadores e falha se algum não tiver linha correspondente neste ROADMAP (e vice-versa).

## 2. Regras de entrada para modelos de previsão
1. Interface única `Previsor` (ajustar / prever com ponto + intervalo + nível, nome, versão, requisitos mínimos).
2. Registro com **flag por modelo**; v1 liga só: baselines, ETS/Theta, regressão linear com tendência+mês e combinação simples. Futuros (polinomial, k-NN, SVR, random forest/GBM, ARIMA, Monte Carlo, Croston/SBA/TSB) nascem **desligados**.
3. Harness de backtest em janela deslizante/expansiva desde o início (MAE, MASE, cobertura; sem k-fold aleatório).
4. Teste "porta do baseline": falha se um modelo habilitado não bater o melhor baseline pelo critério definido; modelo novo só liga a flag depois de passar.
5. Fallback automático ao baseline e reavaliação trimestral.

## 3. Itens de evolução (resumo; detalhes em PLANO.md 10.2)

| Motor | v1 | v2 | v3+ | Gatilho principal |
|---|---|---|---|---|
| datas | feriados nac./UF/município, antecipa/prorroga por regra | prazos processuais, importação de feriados | calendário por ente devedor | obrigação com prazo processual |
| valores | juros, multa, correção, parcelas, tabelas por vigência | índices e tabelas automáticos | CBS/IBS, regimes do CNPJ | mudança de lei; regime do CNPJ confirmado |
| gastos | totais, média móvel, recorrência simples | sazonalidade, orçamento, outliers | anomalias | ≥12 meses categorizados |
| recebimentos | regras + média móvel | ETS/Theta por fonte | atraso por pagador | ≥24 meses |
| previsão | baselines, ETS/Theta, linear, combinação | Croston, conformal | Monte Carlo, polinomial, ARIMA; k-NN/SVR/RF | ≥24 meses e baseline fraco |
| categorização | regras + histórico | fuzzy | classificador leve (só sugestão) | ≥500–1.000 confirmadas |
| precatório/RPV | âncora EC 136/2025 (corte 1º/fev) + 3 cenários | prazos por ente (MCP de Lei) | distribuição de datas + Monte Carlo | decisão do STF; processo expedido |
| openfinance | OFX/CSV/PDF | Meu Pluggy PF | CNPJ se permitido | dono aceitar agregador; termos |
| mcp_lei | consulta + citação + hash | monitor de mudança | DOU/INLABS | primeira regra quebrada |
| mcp | stdio, views mascaradas, propostas, auditoria | elicitation (se o cliente suportar) | HTTP local só se houver 2º cliente | cliente de IA definido |

Limiares numéricos (X%, N janelas, 24 meses) são **hipóteses** a calibrar com os dados reais.

## 4. Perguntas abertas ao dono
Lista completa: `PLANO.md` seção 8 e seção 11.7 (P1–P33). Críticas para o planejamento: P23 (nível de detalhe que a IA vê), P24 (saldo mínimo), P25 (objetivos iniciais). Críticas para destravar a fase 1: regime do CNPJ; UF/município; bancos e formatos; histórico a importar; o que a IA pode ler (P1); cliente de IA (P3); Windows Pro/TPM e destino de backup (P15–P16).

## 5. Pontos NÃO CONFIRMADOS das pesquisas

**01 — projetos/arquitetura/previsão**
- Páginas oficiais do Firefly III devolveram 403; sem threads úteis de Reddit/HN.
- Gratuidade e limites do Meu Pluggy; Res. Conjunta 21/2026 lida só em imprensa.
- Licenças de numpy/scipy/scikit-learn/statsmodels/prophet; suporte conformal do AutoETS/Croston no statsforecast.
- Classificação ADI/CV², Isolation Forest, TF-IDF+LR para extratos brasileiros.
- Prazo de RPV por ente; desfecho das ADIs 7047/7064; texto vigente do art. 100 da CF/ADCT após EC 136/2025 (a pesquisa 04 corrigiu: corte é 1º/fev, não 2/abr).

**02 — MCP e MCP de Lei**
- Qual revisão da spec MCP é a vigente (2025-06-18, 2025-11-25, 2026-07-28, draft); texto exato da proibição de senha em elicitation na 2025-11-25.
- Endpoints/limites atuais do LexML; API de normas federais da Câmara; API oficial de consulta do DOU.
- Qualidade, manutenção e licença dos MCPs de lei de terceiros e dos MCPs financeiros do GitHub (nenhum auditado; nenhum cobre bancos brasileiros).
- Hash canônico de lote e expiração do token de preview; redação de dados sensíveis em logs (desenho próprio).
- Artigo da Resolução CGSN que fixa o vencimento do DAS; "antecipa" em DARF/INSS só por blog; valores do DAS-MEI 2027 divergem; alíquota de referência da reforma (10,5% × 11,3%).
- Prazos legais de RPV/precatório não pesquisados.

**03 — Open Finance (saneamento)**
- Termos oficiais do Meu Pluggy e uso por CNPJ; prazo exato de consentimento pedido pela Pluggy.
- Cobertura do Meu Pluggy para conta PJ; regra oficial sobre uso em localhost.
- e-CAC, eSocial, B3/CEI; bancos que exportam OFX (Nubank/Inter); Pix por aproximação; cronograma oficial de novas fases do Open Finance em 2027.
- Datas divergentes (JSR, RC nº 21) entre fontes.

**04 — normas, datas, valores, CNPJ (DCTFWeb)**
- Pontos de 2027 ainda sem norma: portaria de pontos facultativos, calendário FEBRABAN, IRPF/ITR 2027, teto INSS 2027, decreto do SM 2027 em fonte oficial, cronograma CJF de precatórios/RPV 2027, lotes da restituição 2027.
- Texto literal: CLT art. 459 §1º, Lei 8.212 art. 30 I–II, Lei 9.430 art. 61, Res. CJF 983/2026; soma × composição da Selic nos juros de mora; Selic acumulada (SGS 4390), CDI, série 432.
- CNPJ: DAS-MEI 2027 e CBS/IBS no DAS-MEI, DASN-SIMEI, DEFIS, Fator R, sublimite, ECD/ECF 2027, DCTFWeb dia 15/20, tolerância de 20% do limite MEI, lucros de 2025 sem prazo no ato, art. 50 CC, pró-labore 11%.
- Reforma tributária: vencimento da CBS, split payment, fases das notas fiscais, prorrogação do Simples (IBS/CBS); alíquota de referência (10,5% na pesquisa 04 × divergência na 02).
- Direitos: prazo de 2 meses da RPV, superpreferência, cessão de crédito, fórmula RRA, acordo trabalhista (prazo/INSS/IR), FGTS não sacado, SPVAT, datas do abono 2026.
- Divergências: último lote da restituição 2026 (28/08 × 31/08); base legal da Sexta-feira Santa; IOF no STF.
- **Prazo urgente:** abono PIS/Pasep 2026 vence 30/12/2026.

## 6. Registro de decisões
- 28/12/2026 — **Dono aprovou o plano e autorizou começar a Fase 1.** Decisões: nível de detalhe da IA = **N1** (totais por categoria + estabelecimentos mascarados/agrupados); alertas = **dentro do painel + e-mail**; o e-mail (Gmail) será configurado depois pelo dono, então nasce **desligado**, e nenhuma credencial entra em arquivo (cofre do SO). Respostas às demais perguntas (regime do CNPJ, bancos etc.) seguem pendentes; a Fase 1 usa regras como modelos inativos até o dono responder.
- 28/12/2026 — Dono aprovou os seis complementos: envelopes (quanto posso gastar hoje), dias críticos do caixa, cartão e parcelas, 1ª carga guiada com desfazer lote, simulador E se?, pacote do contador e IR.
- 28/12/2026 — Dono: MCP em uso contínuo; planejamento financeiro feito pela IA (quitar, guardar, pedido livre); sistema enxuto no básico (extratos, Open Finance, contas pequenas); "mais robusto e melhor".
- 28/12/2026 — Pesquisa 04 corrigiu premissas: MEI R$ 110.000 em 2027; precatório com corte 1º/fev (EC 136/2025); dividendos retêm 10% sobre o total; FGTS dia 20.
- 28/12/2026 — Dono: previsão começa com ETS/Theta e combinações simples; ML só para categorizar/recorrência/anomalia; evolução já escrita no desenho.

## Registro de decisões — 28/12/2026 (continuação)

- **Sem tela de login** (decisão do dono): uso só em localhost, dados do próprio dono. Mantidos apenas bind em 127.0.0.1 e validação de Host/Origin (defesa contra DNS rebinding, não é autenticação).
- **Fase 1 entregue** (backend FastAPI/SQLite, painel React, MCP stdio): calendário e regras de datas, importação OFX/CSV com prévia/token/desfazer, caixa e dias críticos, "quanto posso gastar hoje", simulador e guardião, "E se?", cartão e parcelas, propostas com aprovação do dono, contexto N1 para a IA, pacote do contador, backup com rodízio e verificação, e-mail desligado por padrão (senha só no cofre do SO), interface `Previsor` + baselines + backtest + porta do baseline + placar da IA.
- **Pendente (depende do dono ou de fases seguintes):** regras em rascunho até P17 (regime do CNPJ), UF/município e bancos; configurar Gmail (senha de app no cofre do SO via `keyring`); restic agendado para o 3-2-1; Open Finance PF (fase 4); modelos de previsão além dos baselines (marcadores `EVOLUIR(previsao, v2/v3)`).

## Estado de entrega — 28/12/2026 (fim)

Fases 1 a 5 implementadas e testadas (117 testes; mutações nos pontos críticos derrubam a suíte). Itens que dependem do dono/ambiente e NÃO foram exercitados de verdade: Pluggy real (sem credenciais; testado só com cliente falso e API simulada), e-mail real (Gmail), restic agendado, captura real de leis (rede). Regras de vencimento seguem em rascunho até conferência com o texto oficial e respostas P17/UF/bancos. Backlog técnico = marcadores `EVOLUIR` + tabela por motor acima.
