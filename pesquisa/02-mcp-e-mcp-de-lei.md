# Pesquisa B — Desenho do MCP do sistema e "MCP de Lei"

Data da pesquisa: 28/12/2026. Só pesquisa web (resultados de busca; páginas não abertas integralmente). Nenhum código, instalação, credencial ou dado pessoal usado.
Legenda: **[oficial]** = site de governo/spec oficial; **[blog/opinião]** = terceiros; **[NC]** = não consegui confirmar.

## 1. Resumo executivo

1. O MCP tem 3 primitivas de servidor (tools, resources, prompts) e utilitários de cliente (elicitation, sampling, roots). Para o caso local: **transporte stdio** (processo filho do cliente de IA), sem porta de rede. HTTP local só se algo precisar de mais de um cliente.
2. Em stdio não há OAuth: a spec manda pegar credenciais do ambiente. Cliente e servidor stdio compartilham o mesmo domínio de confiança; **o isolamento tem de vir do SO** (usuário dedicado, pasta com permissão, sem rede de saída).
3. Annotations (readOnlyHint, destructiveHint, idempotentHint) são **dicas de UX, não segurança**. A regra "só leitura" tem de ser imposta no código do servidor.
4. **Elicitation em modo formulário não pode pedir senha/chave/token**; isso fica fora do MCP (arquivo local/cofre do SO). Útil para confirmações humanas (sim/não, escolher categoria).
5. Padrão recomendado para ingestão: **preview (dry-run) → token de confirmação atrelado ao estado → commit**, com deduplicação por chave natural (hash da transação) dentro de uma transação de banco.
6. Já existem MCPs de extrato/OFX/CSV/GnuCash no GitHub para servir de referência de desenho (lista na seção 3), mas nenhum foi auditado; usar como inspiração, **não instalar** sem revisão.
7. "MCP de Lei": existem vários MCPs independentes de legislação brasileira (LexML, Planalto, Senado, Câmara). **Nenhum é oficial.** A fonte oficial estruturada é o **LexML (SRU/URN)** e o **texto compilado do Planalto**; o DOU em XML vem do INLABS (com cadastro).
8. Vigência não vem pronta em API: no Planalto ela está em notas do texto ("Redação dada pela Lei…", "Revogado", "Vide"). Por isso o sistema deve guardar **regra + fonte + vigência próprias** (não depender de consultar a lei a cada cálculo).
9. Modelo recomendado: regra versionada com `vigencia_inicio/fim`, citação (URN LexML + artigo/inciso + URL + data de captura + hash do texto), status de conferência humana, e datas de **dois tipos** (vigência da norma × data de aplicação ao fato).
10. 2027: CBS começa em 01/01/2027 (reforma tributária), Resolução CGSN 199/2026 (DOU 22/12/2026) alterou a CGSN 140/2018; o calendário precisa nascer versionado, pois regras de 2027 ainda mudam.

## 2. Desenho do MCP (padrões)

### 2.1 Primitivas e quando usar cada uma
| Primitiva | Uso no sistema | Observação |
|---|---|---|
| Tools | ações: importar extrato, confirmar categorias, cadastrar obrigação, rodar simulação | cada tool com esquema de entrada fechado |
| Resources | leitura de contexto: calendário do mês, plano de contas, regras vigentes | boa para a IA "ler" sem efeito colateral |
| Prompts | roteiros fixos: "primeira carga de extratos", "revisão mensal" | reduz variação de comportamento da IA |
| Elicitation | pedir confirmação/escolha ao dono no meio de uma tool | form mode: dados estruturados (visíveis ao cliente); URL mode: fluxo fora do cliente |

Fonte: spec MCP [oficial] — https://modelcontextprotocol.io/specification/latest/basic/index (versões em circulação: 2025-06-18, 2025-11-25, 2026-07-28 e draft; **qual é a "atual" não ficou claro na busca → [NC], conferir antes de implementar**). Elicitation: https://modelcontextprotocol.io/specification/draft/client/elicitation [oficial].

### 2.2 Transporte e autenticação
- stdio para servidores locais; Streamable HTTP para remotos (HTTP+SSE antigo está descontinuado). A revisão mais nova descreve o protocolo como sem estado (sem Mcp-Session-Id) [oficial, versão 2026-07-28; conferir se é a vigente].
- Autorização OAuth é para HTTP; em stdio, credenciais vêm do ambiente [oficial].
- Se usar HTTP local: ligar só em 127.0.0.1, validar Origin/Host, exigir token local (riscos de DNS rebinding e de outro processo do PC chamar o servidor). Guia oficial: https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices e página "local server security" [oficial]. Cheat sheet OWASP: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html [oficial de comunidade/OWASP].
- **Recomendação:** stdio, um único cliente (a IA do dono). Sem porta.

### 2.3 Annotations não são segurança
O blog oficial (16/03/2026) e a spec dizem que clientes devem tratar annotations como não confiáveis, salvo servidor confiável: https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/ [oficial]; análise: https://dev.to/gyorgy/mcp-annotations-are-a-ux-layer-not-a-security-layer-mdh [blog]. Implicação: separar as tools em **módulo somente leitura** (conexão SQLite aberta em modo read-only) e **módulo de escrita**, em vez de confiar na etiqueta.

### 2.4 Elicitation
- Form mode: dados estruturados, **expostos ao cliente**; **proibido** pedir senha, chave de API, token, credencial de pagamento (MUST NOT) — vai por URL mode ou fora do MCP [oficial, draft/2026-07-28; texto exato na 2025-11-25 não confirmado → NC].
- Nem todo cliente de IA implementa elicitation → desenhar fallback: a tool devolve "pendências de confirmação" e a IA pergunta no chat.

### 2.5 Idempotência e confirmação humana (fontes de blog/comunidade, padrão consolidado)
- Dry-run devolve diff + token de confirmação (ex.: HMAC dos parâmetros + versão do estado); o commit só aceita o token; se o estado mudou, rejeita. https://dev.to/jeff_pdc/mcp-tool-idempotency-for-safe-retry-blp, https://nango.dev/blog/how-to-make-agent-tool-calls-safe-to-retry, https://kindatechnical.com/agentic-ai/side-effect-safe-tools-dry-runs-idempotency-keys-and-confirmations [blogs].
- Deduplicação: chave de domínio com restrição UNIQUE; reivindicar chave e gravar na mesma transação; lote todo-ou-nada (ou relatório por linha, mas nunca meio aplicado sem aviso).
- Não encontrei fonte sobre hash canônico de lote, nem sobre expiração do token do preview → [NC]; desenhar por conta própria (sugestão: expira em minutos, invalida se o estado mudar).

### 2.6 Desenho sugerido de tools (proposta, não fonte)
**Ingestão (escrita, com preview):**
- `extrato_analisar(arquivo|texto, formato)` → detecta formato (OFX/CSV/PDF), conta/banco, período, nº de linhas; **não grava**.
- `extrato_preview_importacao(lote)` → normaliza, marca duplicatas (hash = conta+data+valor+descrição normalizada+nº doc/FITID), sugere categorias; devolve `token`.
- `extrato_confirmar_importacao(token)` → grava; idempotente por token e por chave de linha.
- `transacao_categorizar_lote(itens[])` e `regra_categoria_propor/aceitar` → a IA propõe, o dono aceita (elicitation ou chat).
- `obrigacao_cadastrar/alterar(...)`, `evento_futuro_cadastrar(...)` (ex.: previsão de RPV) com campo obrigatório de **origem/fonte**.
**Consulta (somente leitura):** `calendario_listar(periodo, entidade)`, `projecao_fluxo_caixa(horizonte, cenário)`, `simulacao_executar(motor, parâmetros)`, `gastos_resumo`, `recebimentos_resumo`, `saldo_por_conta`.
**Resources:** `calendario://mes/AAAA-MM`, `regras://vigentes?data=…`, `plano-de-contas://`.
**Boas práticas:** poucas tools com intenção clara (evitar uma por tabela); resultados paginados/limitados; PDFs: extração local, tool recebe o texto já extraído ou caminho dentro de pasta permitida (**allowlist de diretório**, sem path traversal).

### 2.7 Segurança dos dados financeiros
- Nada sai do PC **pelo servidor**: sem chamadas de rede, sem telemetria, dependências travadas. **Ressalva importante:** a IA do dono (cliente) provavelmente é um serviço em nuvem; **tudo que a tool devolver ao chat é enviado ao provedor da IA**. Portanto "dados nunca saem do PC" só vale se a tool devolver o mínimo (agregados, ids, valores mascarados) — decisão do dono (pergunta aberta 1).
- Logs: registrar nome da tool, duração, contagem e ids; **não** registrar descrição/valor/conta. Redação de dados sensíveis em logs não foi coberta por nenhuma fonte encontrada → [NC]; usar regra própria.
- Permissões por tool: leitura × escrita × destrutiva (apagar/ reimportar) separadas; destrutiva exige confirmação humana + backup automático (padrão visto no gnucash-mcp: um backup por importação em lote).
- Banco local cifrado (SQLCipher ou disco cifrado), backup cifrado fora da pasta do projeto.
- Prompt injection: texto de extrato/PDF é **dado**, não instrução; descrições de transação podem conter texto malicioso. Tools não devem executar nada a partir de campos de texto.

### 2.8 Erros comuns (resumo das fontes + bom senso)
Confiar em annotations; expor tool de SQL livre; devolver extrato inteiro no contexto (vaza e estoura contexto); import não idempotente (duplica ao reenviar); sem preview; sem backup; PDF OCR sem conferência de soma/saldo (usar **conferência de saldo inicial + movimentos = saldo final** como validação da carga); datas/fuso e sinal de valor trocados entre bancos; log com dado sensível; HTTP sem validar Origin.

## 3. Exemplos reais de MCP financeiro/contábil (GitHub/diretórios) — não auditados
| Projeto | O que faz | Fonte |
|---|---|---|
| personal-finance-mcp (zrabin) | finanças pessoais, SQLite local, Teller (contas dos EUA) + CSV | https://github.com/zrabin/personal-finance-mcp |
| bankstatementparser-mcp | OFX/QFX, CSV, MT940, CAMT.053; tools detect_format/parse_statement/summarize_statement | https://glama.ai/mcp/servers/sebastienrousseau/bankstatementparser-mcp |
| gnucash-mcp (tillawy) | importa extratos no GnuCash com preview, backup por lote | https://glama.ai/mcp/servers/cvisltz26r (confirmar URL; o resultado indicava este servidor) |
| Statement Normalizer | CSV/OFX → linhas categorizadas determinísticas | https://glama.ai/mcp/servers/ocderyxgvo |
| open-banking-io/mcp-server | somente leitura, PSD2 (Europa) | https://raw.githubusercontent.com/open-banking-io/mcp-server/main/README.md |
| BankConv / MainBook | conversores hospedados de PDF/extratos — **evitar** (dados saem do PC) | mcpservers.org |
Nenhum cobre bancos brasileiros/Open Finance Brasil que eu tenha confirmado → [NC]. Status de manutenção/licença/estrelas não verificados.

## 4. "MCP de Lei": fontes brasileiras

### 4.1 O que existe
| Fonte | O que oferece | Natureza | Observações |
|---|---|---|---|
| **LexML Brasil** (Senado) | busca por **SRU** (XML via URL), identificador **URN LEX** (ex. `urn:lex:br:federal:decreto:1942-02-14;8777`), resolvedor de URN | oficial (interinstitucional, mantido pelo Senado) | https://www12.senado.leg.br/dados-abertos/legislativo/legislacao/acervo-do-portal-lexml ; https://www12.senado.leg.br/dados-abertos/legislativo/legislacao. Endpoints/limites atuais **[NC]**. Traz metadados/referências; texto consolidado nem sempre. |
| **Planalto** (Casa Civil) | texto compilado das leis/decretos, com notas "Redação dada…", "Revogado", "Vide" | oficial, mas é HTML (sem API) | ex.: https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp95.htm. Vigência está **nas notas**, não em campo estruturado. |
| **Câmara – dados abertos** | REST/OpenAPI de proposições, deputados, órgãos; seção Legislação no site (Coleção de leis; arquivos "norma atualizada") | oficial | https://www2.camara.leg.br/transparencia/dados-abertos/dados-abertos-legislativo ; normas atualizadas em `www2.camara.leg.br/legin/...-normaatualizada-...`. Não confirmei API de normas federais → **[NC]** |
| **Senado – dados abertos** | matérias, legislação (SICON), LexML | oficial | https://www12.senado.leg.br/dados-abertos |
| **DOU / Imprensa Nacional** | edições em XML/PDF via **INLABS** (gratuito, cadastro) | oficial | https://github.com/Imprensa-Nacional ; não achei API de consulta oficial → **[NC]**. Serve para monitorar mudanças (portarias, atos). |
| **Receita/CGSN/CONFAZ** | normas do Simples (Resolução CGSN 140/2018, alterada pela 199/2026, DOU 22/12/2026); convênios CONFAZ | oficial (sem API que eu tenha confirmado) | portal do Simples: receita.fazenda.gov.br; texto "multivigente" do GDF (não oficial): https://economia.df.gov.br/documents/d/seec/resol-cgsn-n-191-2026-pdf |
| MCPs independentes | brazil-legislation-mcp-server (cyanheads), LeXML-mcp (prof-ramos), brazil-law-mcp (Ansvar), brlaw_mcp_server (pdmtt), mcp-brasil, legisbr (felipeoes), dados-publicos-mcp | **blog/terceiros, não oficiais** | https://glama.ai/mcp/servers/prof-ramos/LeXML-mcp ; https://github.com/Mcp-Brasil/mcp-brasil ; https://www.tabnews.com.br/kivohub/um-mcp-gratuito-de-leis-brasileiras-com-o-texto-conferido-no-planalto . Um deles declara que **não raspa o Planalto** por não haver regra confiável URN→URL. O DOU permanece como texto autoritativo. Qualidade não verificada. |
| JusBrasil | não oficial; **[NC]** sobre API pública | terceiros | não recomendado como fonte |

### 4.2 Recomendação para o "MCP de Lei"
- Construir (ou adaptar após revisão de código) um MCP **local, só leitura**, com cache em disco, que: (a) busca no LexML (SRU), (b) baixa o texto compilado do Planalto/Câmara, (c) devolve **dispositivo + texto + URL + data de captura + hash**. Cada resposta deve conter a citação por **artigo/inciso/parágrafo**.
- **Regra de ouro:** a IA não "decora" lei; o motor só usa regras gravadas no banco, e cada regra aponta para uma citação capturada. Lei vem pelo MCP de Lei **para propor/atualizar regra, com conferência humana**.
- Limite: HTML do Planalto muda de layout e a numeração de dispositivos precisa de parser robusto; testar com leis-âncora (LC 123/2006, LC 214/2025, Lei 8.213/1991 etc.).
- Aviso à IA nas respostas: informação de apoio, não aconselhamento jurídico/contábil.

### 4.3 Vigência de norma — como pensar
- Três datas diferentes: **publicação**, **início de vigência** (pode vir de cláusula própria; LC 95/1998 exige indicação expressa) e **eficácia/aplicação** (ex.: anterioridade tributária; produção de efeitos em data distinta). Mais **revogação/alteração** por norma posterior.
- Planalto marca o estado em notas por dispositivo; "texto compilado" é a versão consolidada, mas **não substitui o texto oficial publicado** (DOU).
- Modelos internacionais: Akoma Ntoso/FRBR trata cada versão consolidada como **expressão** com data (`@AAAA-MM-DD`); sem data = versão mais recente (https://developers.laws.africa/content-api/works-and-expressions [blog/doc de terceiro]; limitações de versionamento por dispositivo: https://arxiv.org/html/2506.07853 [acadêmico]). Ideia a copiar: **consulta "point-in-time"** (a lei como estava na data X).
- legislation.gov.uk (referência de ponto-no-tempo): não consegui confirmar na busca → [NC].

## 5. Guardar "regra + fonte legal + vigência" (proposta de modelo)
Tabelas conceituais (sem código):
- **norma**: id, URN LexML, tipo/número/ano, ementa, URL oficial, data de publicação, órgão, status (vigente/revogada/parcialmente).
- **citacao**: norma_id, dispositivo (art./§/inc./alínea), texto capturado, **data de captura**, **hash do texto**, URL, `redacao_dada_por` (norma alteradora).
- **regra** (ex.: "DAS-MEI vence dia 20; se não for dia útil, prorroga para o seguinte"): id lógico, **versão**, tipo (prazo, alíquota, índice, benefício), parâmetros estruturados, `vigencia_inicio`, `vigencia_fim` (nulo = vigente), `aplica_se_a` (PF/MEI/ME/…), `citacao_id[]`, `confianca/status` (rascunho → conferida pelo dono → validada por contador), `proposta_por` (IA/humano), `substitui_regra_id`.
- **aplicação**: cada obrigação/evento do calendário referencia **regra_id + versão** usada e a data de cálculo → permite reexplicar e recalcular quando a regra mudar.
- Regras de cálculo: consulta sempre por `data_do_fato` dentro de `[vigencia_inicio, vigencia_fim)`; alteração de lei cria **nova versão** (nunca sobrescreve); reprocessamento opcional de eventos futuros.
- Monitoramento: rotina periódica compara o hash do dispositivo capturado com o texto atual e gera **alerta de revisão** (não altera regra sozinha).
- Duas dimensões de tempo (bitemporal simples): vigência da regra × data em que o sistema soube dela.

## 6. Padrões de "regra de negócio com fonte legal" para calendário de obrigações
- Obrigação = **gatilho (competência/evento) + prazo (fórmula) + regra de dia útil (antecipa/prorroga) + calendário de feriados + base legal**. Exemplo verificável: DAS-MEI vence dia 20 do mês seguinte e, se não houver expediente bancário, **prorroga** para o dia útil seguinte (manual PGMEI da Receita, citado pelos resultados; https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2025/setembro/cartao-de-credito-e-uma-nova-opcao-de-pagamento-do-das-para-o-mei/manual_pgmei_2018.pdf [oficial]). Outros tributos federais (DARF/INSS) **antecipam** em alguns casos segundo blogs [blog; NC no texto legal]. **Por isso "antecipa/prorroga" tem de ser parâmetro por regra, nunca fixo.**
- Número/artigo da Resolução CGSN que fixa o vencimento: **[NC]** — preencher só após abrir o texto oficial.
- Padrões do mercado (fontes genéricas, não fiscais brasileiras): regras como dados versionados, não código (https://products-by-klivvr.pages.dev/products/payroll/articles/tax-calculation-systems [blog]); tabelas com início/fim de vigência e data de referência como entrada (https://kislayverma.com/modelling-tax-rules-with-rulette-part-two/ [blog]); versão aplicável escolhida pela data do documento (https://docs.infor.com/igfc/2025.04/en-us/igfcag/ndf1666074157057.html [doc de produto]); mudança de calendário cancela/ajusta obrigações geradas depois da data de efeito (Oracle, https://docs.oracle.com/cd/E28126_01/ENG/T1/T1_04Custom_Effective_Filing_Calendar_Changes.html [doc de produto]). Nenhuma fonte tratou de **citação legal** acoplada à regra → modelo da seção 5 é proposta própria.
- Eventos de "direitos" (RPV/precatório/ação judicial) são **incertos**: guardar como evento com `tipo_certeza` (previsto por norma / estimado / confirmado por documento), data estimada + intervalo, e fonte (processo/documento) em vez de regra legal. Prazos de RPV/precatório (EC 62/2009 e posteriores, art. 100 da CF, EC 113/114) **não pesquisados nesta rodada** → [NC]; sugerir pesquisa dedicada.

## 7. Atualizações 2027 relevantes
- **Reforma tributária:** CBS passa a ser cobrada em 01/01/2027 (substitui PIS/Cofins); IBS em teste (0,05% estadual + 0,05% municipal na fase de transição); transição até 2033 (LC 214/2025; LC 227/2026 cria o Comitê Gestor do IBS). Alíquota de referência divergente entre fontes (10,5% × 11,3%) → **[NC], não usar** sem fonte oficial. Fontes: https://istoedinheiro.com.br/reforma-tributaria-2027-cobranca-cbs-ibs [blog]; https://www.cnnbrasil.com.br/economia/macroeconomia/reforma-tributaria-saiba-como-sera-o-cronograma-de-implementacao/ [blog]; texto da LC 214 atualizado: https://www2.camara.leg.br/legin/fed/leicom/2025/leicomplementar-214-16-janeiro-2025-796905-normaatualizada-pl.docx [oficial].
- **Simples/CGSN:** Resolução CGSN 199/2026 (DOU 22/12/2026; novas regras para CBS/IBS no Simples) alterando a 140/2018 — https://documentacao.senior.com.br/exigenciaslegais/noticias/federal/2026/2026-12-23-simples-nacional-resolucao-cgsn-no-199-2026-novas-regras-para-cbs-ibs-gov-br-e-anexos-i-e-v [blog/portal de fornecedor]; STJ: https://www.stj.jus.br/internet_docs/biblioteca/clippinglegislacao/Res_199_2026_CGSN.pdf. Conferir texto no DOU.
- **DAS-MEI 2027:** vence dia 20; valores de 2027 dependem do salário mínimo; fontes de blog divergem sobre valores → não fixar valores sem conferir. Dia 20 de 2027 cai em sábado/domingo em fev., mar., jun. e nov. segundo blogs (conferir calendário real).
- **Open Finance:** CMN/BC aprovaram em outubro/2026 regras de segurança e transparência; BC preparava regra sobre quem fora do sistema financeiro pode acessar dados. Não confirmei gratuidade para pessoa física nem acesso do próprio titular via API em 2027 → **[NC]** (tema da pesquisa de Open Finance, não desta).

## 8. Riscos
1. Vazamento via contexto da IA (a nuvem do provedor vê o que a tool devolve).
2. Regra legal errada/desatualizada produzindo prazo ou imposto incorreto → mitigar com status de conferência, alerta de hash, e aviso de que não substitui contador.
3. Dependência de HTML do Planalto (quebra de parser) e de MCPs de terceiros sem auditoria (supply chain).
4. Prompt injection via texto de extrato/PDF/lei.
5. Duplicação ou perda na carga inicial (extratos de muitos bancos, formatos diversos).
6. Confundir vigência com eficácia; aplicar norma nova a fato antigo.

## 9. Recomendação
- MCP próprio **stdio**, dois módulos (leitura × escrita), preview+token+commit, UNIQUE por hash de transação, backup automático, logs sem dado.
- MCP de Lei **local, só leitura, com cache e citações verificáveis**; construir sobre LexML + texto compilado Planalto/Câmara; avaliar (lendo o código) LeXML-mcp e brazil-legislation-mcp-server como base, sem instalar antes da revisão.
- Regras sempre em tabela versionada com fonte e vigência; "dia útil antecipa/prorroga" como parâmetro.
- Fase 1: modelo de regra + 5 obrigações-âncora (DAS-MEI, DARF, IRPF, etc.) com citação conferida manualmente.

## 10. Perguntas em aberto para o dono
1. O que a tool pode devolver à IA (a IA roda em nuvem)? Só agregados/mascarado, ou linhas completas?
2. Qual cliente de IA será usado (suporta elicitation, resources, prompts)? Define o fallback.
3. Aceita revisar/forkar um MCP de lei de terceiros ou prefere construir o próprio?
4. Quem valida as regras (você, contador)? Quer status "validada por contador" no modelo?
5. Quais obrigações entram na fase 1 (PF e CNPJ — qual regime do CNPJ: MEI, Simples, Presumido)?
6. Eventos judiciais (RPV/precatório): quer pesquisa dedicada sobre prazos legais?
7. Precisa de DOU monitorado (INLABS exige cadastro)?

## Limitações desta pesquisa
Baseada em resultados de busca (resumos), sem abrir cada página; spec do MCP tem várias revisões em circulação; documentação técnica atual do LexML, API de normas da Câmara e redação do dispositivo da CGSN sobre vencimento **não confirmadas**.
