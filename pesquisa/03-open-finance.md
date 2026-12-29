# 03 — Open Finance Brasil para uso pessoal e de um CNPJ (grátis e local)

Pesquisa C. Feita em 28/12/2026, só na web (buscas e resumos de páginas), sem código, sem cadastro em nada, sem dados reais do dono.
Legenda de confiança: **[oficial]** = BCB/Open Finance Brasil/gov.br; **[fornecedor]** = blog/doc de empresa que vende o serviço; **[comunidade]** = GitHub/fórum/blog pessoal; **[NÃO CONFIRMADO]** = não consegui verificar.
Limite honesto desta pesquisa: li os resumos devolvidos pela busca e não abri cada norma do BCB inteira. Onde a conclusão depende do texto da norma, está marcado.

## 1. Resumo executivo (10 linhas)
1. Pessoa física **não consegue** ser "receptora" direta de dados do Open Finance: ser receptora exige entrar no Diretório de Participantes, certificado ICP-Brasil, registro dinâmico (DCR), perfil de segurança FAPI e certificação. Isso é para empresas, não para um dev individual. [oficial: área do desenvolvedor]
2. O caminho viável para um indivíduo é **agregador**. O único grátis para pessoa física é o **Meu Pluggy**: grátis, uso pessoal, **até 5 conexões** ativas, somente leitura. [fornecedor + comunidade; termos oficiais NÃO CONFIRMADOS]
3. Belvo, Klavi, TecnoSpeed e a API comercial da Pluggy são B2B: a Pluggy parte de ~R$ 2.500/mês; não servem para uso pessoal. [fornecedor/comunidade]
4. O consentimento **não tem mais teto fixo de 12 meses** desde a Resolução Conjunta nº 7/2023 (prazo compatível com a finalidade). Muito texto de blog ainda diz "12 meses": está desatualizado. Os "12 meses" que sobram são a **profundidade mínima do histórico de transações**. [oficial/jurídico]
5. Escopo: contas, cartão de crédito, operações de crédito, investimentos (renda fixa, renda variável, Tesouro, fundos), câmbio e PJ existem no padrão. Cobertura real varia por banco. [oficial + fornecedor]
6. PJ funciona, mas é o ponto fraco: menos de 2% dos consentimentos; a jornada de consentimento PJ está sendo melhorada em 2026. Se o Meu Pluggy cobre CNPJ **não está confirmado**.
7. 2026–2027: Jornada Sem Redirecionamento (JSR) no ar desde 22/04/2026 (inclui PJ, desktop, Pix Automático); Resolução Conjunta nº 21 (out/2026) mexe em governança e parcerias; Pix tem agenda própria para 2027 (fev, mar, jul). Nada que quebre o uso pessoal.
8. Sem Open Finance dá para fazer a 1ª carga com **OFX/CSV/PDF dos bancos**, extrato CNIS (Meu INSS), extrato FGTS (app) e, para PJ/PF, relatórios do e-CAC (**e-CAC/B3/eSocial: não consegui confirmar nesta rodada**).
9. Riscos principais: dado bancário passa por terceiro (Pluggy), credenciais/chaves da API, termos do plano gratuito mudando, limite mensal de consultas por CPF/CNPJ/instituição.
10. **Recomendação:** 1ª carga = OFX/CSV/PDF (+ CNIS e FGTS em PDF), por MCP. Fase autônoma = Meu Pluggy (PF, até 5 conexões) lendo localmente; CNPJ via OFX/CSV até confirmar se o Meu Pluggy cobre PJ.

## 2. Como uma PESSOA pode consumir seus próprios dados

### 2.1 Modelo oficial
- O Open Finance Brasil é regulado pelo BCB/CMN (Resolução Conjunta nº 1/2020 e alterações). Quem **autoriza** o compartilhamento é o titular; instituição **transmissora** guarda os dados, **receptora** consome com consentimento. [oficial: normativos.bcb.gov.br]
- Para uma instituição ser receptora (ou iniciadora de pagamento): cadastro no **Diretório de Participantes**, **certificado ICP-Brasil** (transporte/BRCAC) para acessar as APIs, **DCR** (registro dinâmico do software, com *software statement* assinado pelo diretório), perfil de segurança **FAPI** (mTLS, PKCE) e **certificação** antes de produção. Fonte oficial: [Guia do usuário para receptoras e iniciadoras](https://openfinancebrasil.atlassian.net/wiki/spaces/OF/pages/240648607) e [organizações consumidoras (rascunho)](https://openfinancebrasil.atlassian.net/wiki/spaces/DraftOF/pages/939327505/Organiza+es+consumidoras+de+dados+e+servi+os+receptoras+iniciadoras). Atenção: parte dessas páginas é rascunho/antiga; a versão exata do FAPI diverge entre fontes (FAPI-BR v2 x 2.2.1).
- Uma fonte de fornecedor resume: startup sem licença própria opera **via agregador certificado** ([Jota](https://jota.ai/blog/arquivo/banco-digital-integracao-open-banking-banco-digital/)).
- **Conclusão:** um indivíduo/dev **não** tem acesso direto prático (custo de certificado, certificação, estrutura de empresa). Eu **não encontrei** nenhuma fonte descrevendo um caminho oficial para "pessoa física dev ser receptora". [NÃO CONFIRMADO que seja impossível por norma; é inviável na prática]

### 2.2 O que a pessoa pode fazer sem agregador
- Dentro do **app do próprio banco** ela vê, revoga e gerencia consentimentos já dados (Open Finance → compartilhamento). Isso não entrega os dados para o seu computador.
- Cada banco continua tendo extratos/exportações próprios (ver seção 6).

## 3. Agregadores e intermediários

| Opção | Serve a pessoa física? | Custo | Observações | Confiança |
|---|---|---|---|---|
| **Meu Pluggy** | Sim, é o foco | Grátis | Uso pessoal, **até 5 conexões** ativas, mesma titularidade, somente leitura; atualização ~24 h; cria conta em meu.pluggy.ai e consome via API/MCP de terceiros | [fornecedor+comunidade]; [Pluggy blog](https://www.pluggy.ai/blog/como-conectar-banco-claude-chatgpt-ia), [repo comunitário](https://github.com/fellipefbarros/open-finance-pessoal) |
| API Pluggy (comercial) | Não | a partir de ~R$ 2.500/mês (500 conexões); sandbox grátis; teste de 15 dias | uso com dados de terceiros/comercial exige plano | [comunidade] [Securo](https://blog.usesecuro.com/pluggy-quanto-custa-usar-api-open-banking) — conferir em [pluggy.ai/pricing](https://www.pluggy.ai/en/pricing) |
| Belvo | Não | Launch ~R$ 1.500/mês (segundo um blog); sandbox grátis | B2B | [comunidade], divergente |
| Klavi | Não | sob consulta | B2B | [comunidade] |
| TecnoSpeed (PlugBank) | Não | entrada ~R$ 1.500 (relato) | B2B | [comunidade] |
| Quanto, Ailos, outros | **NÃO CONFIRMADO** | — | Não achei fonte sobre o Quanto; Ailos não apareceu | — |
| "Banco MCP" (serviço de terceiro) | Sim | ~R$ 19,90/mês por conta (relato de 6 meses atrás) | roda Pluggy por baixo; **não verificado**; terceiro a mais no caminho | [comunidade] — não recomendo |
| Apps de finanças (Mobills etc.) | Sim | pago/grátis | não dão a você os dados em formato local | — |

Pontos de atenção:
- **Localhost:** um projeto comunitário roda app self-hosted em 127.0.0.1 com o conector Meu Pluggy ([sis-financas](https://github.com/paulotks/sis-financas)); indica que funciona, mas **não vi regra oficial** sobre localhost. [NÃO CONFIRMADO oficialmente]
- **Limite do ecossistema:** o Open Finance limita quantas vezes por mês cada produto pode ser consultado por combinação **CPF/CNPJ + instituição + produto**; criar vários itens para o mesmo par gasta o limite mais rápido ([doc Pluggy](https://docs.pluggy.ai/docs/open-finance-regulated)). Para uso pessoal isso significa: nada de polling agressivo.
- **Termos e privacidade da Pluggy:** existem os PDFs [termos](https://www.pluggy.ai/docs/termos-e-condicoes-de-uso.pdf) e [privacidade](https://www.pluggy.ai/docs/politica-de-privacidade.pdf) (LGPD, DPO dpo@pluggy.ai). Não consegui ler o conteúdo detalhado; **o dono deve ler antes de conectar**.
- **MCP:** a Pluggy tem MCP oficial, mas é de **documentação**; para os dados da conta existem servidores MCP comunitários somente-leitura (ex.: pluggy-mcp-server). Como o dono já tem a própria IA por MCP, o ideal é um conector local escrito por ele (fora desta pesquisa), lendo a API da Pluggy.

Alternativas oficiais grátis:
- **Apps/internet banking de cada banco** (extrato, OFX/PDF, comprovantes) — sempre disponível, manual.
- **Painel do Open Finance no app do banco** só gerencia consentimentos.
- Não encontrei serviço oficial público do BCB que entregue seus dados agregados de graça. [NÃO CONFIRMADO]

## 4. Escopo dos dados
- **Categorias** (padrão Open Finance): cadastro, contas (saldo, extrato, limites), **cartão de crédito** (faturas, transações, limites), **operações de crédito** (empréstimos, financiamentos, adiantamento, desconto de títulos), **investimentos** (renda fixa bancária, renda fixa crédito privado, renda variável, Tesouro Direto, fundos) e **câmbio**. Para investimentos: APIs renda fixa/fundos com atraso de até ~1 h; renda variável com posição D-1 (às vezes D-2). [oficial: [Investimentos](https://openfinancebrasil.atlassian.net/wiki/spaces/OF/pages/102957060)] A Área do Investidor da B3 cobre renda variável/Tesouro; renda fixa privada e fundos dependem do Open Finance ou lançamento manual [fornecedor: Genial]. CEI **não confirmado**.
- **PJ:** o padrão cobre empresas; consentimento PJ é a parte menos madura. Menos de 2% dos consentimentos únicos são PJ [painel do ecossistema, não série oficial]. Em 2026 o BCB melhorou telas de consentimento PJ e a JSR passou a cobrir PJ [Pluggy blog, fornecedor]. Pode exigir **quem tem poder de representar a empresa** autorizando no internet banking PJ.
- **Histórico:** no mínimo os **últimos 12 meses** de transações; profundidade real depende de cada banco. Não encontrei número oficial de histórico máximo por banco [NÃO CONFIRMADO]. Para anos anteriores: só extratos oficiais do banco.
- **Frequência:** atualização do agregador ~24 h no Meu Pluggy [comunidade]; dados do ecossistema têm limites mensais por produto.
- **Expiração e renovação:** desde a Resolução Conjunta nº 7/2023 não há teto de 12 meses; o prazo deve ser compatível com a finalidade. A renovação ficou simplificada: o cliente confirma no ambiente da **receptora**, sem voltar ao banco, e a receptora pode avisar antes de vencer. Inicialmente só PF; PJ prevista depois ([Mayer Brown](https://www.mayerbrown.com/pt/insights/publications/2023/12/facilitating-data-sharing-in-open-finance-new-central-bank-resolution), [Agência Gov](https://agenciagov.ebc.com.br/noticias/202310/bc-simplifica-renovacao-de-consentimentos-no-open-finance-e-amplia-prazo-de-validade-do-compartilhamento), [Finsiders](https://finsidersbrasil.com.br/regulamentacao/bc-acaba-com-limite-de-12-meses-para-compartilhamento-de-dados-no-open-finance)). **Na prática o prazo é o que o agregador/banco oferecer:** conferir na tela de consentimento; planejar renovar **pelo menos 1 vez por ano** por segurança. [NÃO CONFIRMADO o prazo exato que a Pluggy pede]

## 5. Cronograma e mudanças 2026–2027
- **Jornada Sem Redirecionamento (JSR):** piloto 2.2.0 de 06/02 a ~21/04/2026 (PJ, desktop, Pix Automático); liberada ao público geral em **22/04/2026** (Resolução BCB nº 541/2025, segundo blogs). Datas divergem entre fontes (02/01 e 06/02 aparecem como início). [fornecedor; oficial: [piloto JSR 2.2.0](https://openfinancebrasil.atlassian.net/wiki/spaces/OF/pages/1449754670)] Impacto para o dono: pagamentos mais simples; **não afeta leitura de extrato**.
- **Resolução Conjunta nº 21 (out/2026):** reforça governança (diretor responsável, relatório de desempenho), redefine parcerias; prazo de 01/12/2026 para inventário de parceiros. Data exata de publicação diverge (22 ou 26/10). [fornecedor/jurídico: [Belvo](https://belvo.com/pt-br/blog/rc-21-open-finance/), [Capital Aberto](https://capitalaberto.com.br/canais/bacen-e-cmn-alteram-as-normas-de-funcionamento-do-open-finance/)]. Para o uso pessoal: indiretamente pode mudar quem pode ser "parceiro" de agregadores.
- **Estrutura de governança:** a estrutura definitiva vem da Resolução BCB nº 400/2024 (órgão de governança, direção superior, diretoria) [jurídico]; a "Estrutura Inicial" provisória já foi substituída.
- **Pix (BCB, Fórum Pix nov/2026):** vigência de **cobrança híbrida em 01/02/2027**, **autoatendimento do MED em 01/03/2027**, **Pix Automático a partir de conta-salário em 01/07/2027**; a versão de março/2026 do material previa QR estático em abr/27 e QR dinâmico/Pix Automático em jun/27 (a de novembro deve prevalecer) ([Fórum Pix nov/2026](https://bcb.gov.br/content/estabilidadefinanceira/pix/Forum_Pix_Plenaria/20261126-Forum_Pix.pdf), [mar/2026](https://www.bcb.gov.br/content/estabilidadefinanceira/pix/Forum_Pix_Plenaria/20260326-Forum_Pix.pdf)) [oficial]. **Pix por aproximação:** não encontrei fonte; [NÃO CONFIRMADO].
- **Outros 2026:** portabilidade de crédito via Open Finance (fev/2026) e de consignado (nov/2026, previsto) [fornecedor]. Em 2026 a Pluggy ampliou o tempo de consentimento para 20 min (set/2026).
- **"O que muda no ano que vem":** nada que o dono precise reagir para ler extratos. Observe: (a) mudanças de parcerias após a RC 21; (b) consentimento PJ mais claro; (c) Pix Automático ampliando o que aparece como "recorrente" nos extratos (útil para o calendário de obrigações). Não encontrei cronograma oficial consolidado de novas **fases** do Open Finance para 2027 [NÃO CONFIRMADO].

## 6. Alternativas SEM Open Finance (1ª carga e contingência)

| Fonte | O que traz | Formato | Como automatizar | Confiança |
|---|---|---|---|---|
| Internet banking de cada banco | extrato de conta e fatura | **OFX** (Itaú, Bradesco, Caixa, Santander citados; Nubank/Inter não confirmados), CSV, PDF | manual por banco; OFX/CSV é fácil de ler por código/IA | [fornecedor: Conta Azul, Facilite] |
| Banco do Brasil – fatura de cartão | fatura | TXT (conversor comunitário p/ OFX) | converter | [comunidade] |
| Extrato PDF por e-mail | extrato | PDF | IA lê o PDF via MCP; sem automação | — |
| Pix | comprovantes e extrato Pix | PDF/OFX do banco | via extrato | — |
| CNAB (cobrança/retorno) | PJ com boletos | CNAB 240/400 | depende do banco PJ | NÃO pesquisado a fundo |
| **Meu INSS / CNIS** | contribuições e benefício | PDF (gov.br nível bronze+, grátis) [oficial: [gov.br](https://www.gov.br/pt-br/servicos/emitir-extrato-de-contribuicao-cnis)] | manual, anual | oficial |
| **FGTS** | extrato por empregador | PDF no app FGTS/Caixa [oficial: [Caixa](https://www.caixa.gov.br/beneficios-trabalhador/fgts/extrato-fgts/paginas/default.aspx)] | manual | oficial |
| **B3 – Área do Investidor / CEI** | posição e movimentação de renda variável e Tesouro | consulta/relatório no portal | **NÃO CONFIRMADO** (não achei fonte) | — |
| **e-CAC (Receita)** PF/PJ | declarações, DCTFWeb, PGDAS-D, situação fiscal, procuração | PDF/recibos | **NÃO CONFIRMADO** nesta rodada | — |
| **eSocial / CNIS vínculos** | vínculos e remuneração | PDF | **NÃO CONFIRMADO** | — |

Observação para o calendário financeiro: para datas de **precatório/RPV** o extrato do banco não ajuda; vale acompanhar o tribunal (fora do escopo desta pesquisa).

## 7. Riscos
- **Privacidade:** o Meu Pluggy intermedia seus dados bancários (LGPD, DPO existe). Não há como ser 100% offline se usar agregador. Mitigação: usar só leitura, revogar quando não precisar, guardar chaves apenas em arquivo local fora de qualquer repositório.
- **Credenciais/chaves da API:** o client id/secret da Pluggy dão acesso aos dados; **não** colocar em repositório, nem em mensagens ao agente.
- **Consentimento:** conecta de verdade as contas; revisar no app do banco; revogar sai do ar a conexão. Renovação periódica.
- **Termos/ToS:** o plano grátis é "pessoal"; **usar o Meu Pluggy para as contas do CNPJ pode ferir o termo "uso pessoal/não comercial"** — NÃO CONFIRMADO; ler os termos. Para CNPJ, preferir OFX/CSV.
- **Limites:** 5 conexões; consultas mensais por produto; um item por banco.
- **Estabilidade:** serviço grátis pode mudar ou encerrar sem aviso; manter OFX/PDF como contingência.
- **Vazamento:** extrato em PDF/OFX é sensível; guardar criptografado no PC; não enviar a serviços online de conversão (muitos "converter OFX/PDF" são sites de terceiros — evitar).
- **Custo:** zero no caminho recomendado; qualquer plano pago de agregador (R$ 1.500–2.500+/mês) está fora de cogitação.

## 8. Recomendação final
**1ª carga (agora):**
1. Para cada banco/conta (PF e CNPJ): baixar **OFX ou CSV** do máximo de meses disponível; se não houver, **PDF**. Fatura de cartão idem.
2. Somar documentos oficiais em PDF: **CNIS** (Meu INSS), **extrato FGTS**, recibos/declarações do e-CAC conforme necessidade.
3. A IA do dono lê tudo via MCP e alimenta o banco local. OFX/CSV são preferíveis a PDF (menos erro de leitura).

**Fase autônoma (2027):**
1. **PF:** Meu Pluggy (até 5 conexões: priorizar as contas mais usadas e o cartão) → conector MCP local somente-leitura; renovar consentimento ao menos 1×/ano; polling baixo (1×/dia).
2. **CNPJ:** manter OFX/CSV mensal até confirmar, nos termos do Meu Pluggy, se contas PJ são permitidas; não conectar o CNPJ por causa de ToS e do consentimento PJ ainda frágil.
3. Contingência: sempre guardar o último OFX/PDF mensal; ao mudar o plano/regra da Pluggy, voltar para importação manual sem perder o histórico.
4. **Não** montar receptora própria (ICP-Brasil, DCR, FAPI, certificação): fora de proporção para uso pessoal.

## 9. Perguntas em aberto para o dono
1. Quais bancos/contas (PF e PJ) existem? Quantos passam de 5? (define o que cabe no Meu Pluggy.)
2. Aceita que um terceiro (Pluggy) veja seus extratos para ter a fase autônoma? Se não, só OFX/PDF manual mensal.
3. As contas do CNPJ são conta PJ de banco comum, MEI ou conta PF usada pela empresa? (muda a regra de consentimento PJ e a elegibilidade.)
4. Quer que eu confirme, em uma próxima rodada: termos do Meu Pluggy (PJ/uso comercial), e-CAC/eSocial/B3 Área do Investidor, e quais bancos exportam OFX (Nubank, Inter)?

## 10. Fontes principais
- [Open Finance Brasil – guia para receptoras/iniciadoras](https://openfinancebrasil.atlassian.net/wiki/spaces/OF/pages/240648607) (oficial)
- [Piloto JSR 2.2.0](https://openfinancebrasil.atlassian.net/wiki/spaces/OF/pages/1449754670) (oficial)
- [Investimentos no Open Finance](https://openfinancebrasil.atlassian.net/wiki/spaces/OF/pages/102957060) (oficial)
- [Resolução Conjunta nº 1 consolidada](https://normativos.bcb.gov.br/Lists/Normativos/Attachments/51028/Res_Conj_0001_v10_L.pdf) (oficial BCB)
- [Fórum Pix nov/2026](https://bcb.gov.br/content/estabilidadefinanceira/pix/Forum_Pix_Plenaria/20261126-Forum_Pix.pdf) (oficial BCB)
- [CNIS gov.br](https://www.gov.br/pt-br/servicos/emitir-extrato-de-contribuicao-cnis), [FGTS Caixa](https://www.caixa.gov.br/beneficios-trabalhador/fgts/extrato-fgts/paginas/default.aspx) (oficial)
- [Agência Gov – renovação](https://agenciagov.ebc.com.br/noticias/202310/bc-simplifica-renovacao-de-consentimentos-no-open-finance-e-amplia-prazo-de-validade-do-compartilhamento), [Mayer Brown](https://www.mayerbrown.com/pt/insights/publications/2023/12/facilitating-data-sharing-in-open-finance-new-central-bank-resolution), [Finsiders](https://finsidersbrasil.com.br/regulamentacao/bc-acaba-com-limite-de-12-meses-para-compartilhamento-de-dados-no-open-finance) (imprensa/jurídico)
- [Pluggy – novidades 2026](https://www.pluggy.ai/blog/open-finance-2026-novidades), [Pluggy – regulado](https://docs.pluggy.ai/docs/open-finance-regulated), [Pluggy – MCP](https://v2.docs.pluggy.ai/docs/developer-tools/mcp) (fornecedor)
- [open-finance-pessoal (Meu Pluggy)](https://github.com/fellipefbarros/open-finance-pessoal), [sis-financas](https://github.com/paulotks/sis-financas), [Securo – preços](https://blog.usesecuro.com/pluggy-quanto-custa-usar-api-open-banking) (comunidade)
- [Belvo – RC 21](https://belvo.com/pt-br/blog/rc-21-open-finance/), [Capital Aberto – RC 21](https://capitalaberto.com.br/canais/bacen-e-cmn-alteram-as-normas-de-funcionamento-do-open-finance/) (fornecedor/imprensa)
