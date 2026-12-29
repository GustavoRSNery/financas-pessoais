# Pesquisa D — Normas e regras brasileiras para os motores de datas e valores (PF + CNPJ do dono)

Data da pesquisa: 28/12/2026. Só web; nenhum dado pessoal, credencial ou código. Todas as URLs foram acessadas em 28/12/2026.
Método: quatro frentes de pesquisa independentes, consolidadas aqui. Parte das páginas grandes do Planalto veio truncada e a ferramenta de leitura devolve resumos; por isso cada regra traz o grau de confiança.

**Legenda:** **O** = texto oficial lido (Planalto, gov.br, Receita, BCB, MTE, STF). **O-ind** = norma oficial confirmada por notícia ou resumo, sem ler o texto. **B** = blog/imprensa. **NC** = não confirmado. **CALC** = cálculo meu a partir da regra.

---

## 1. Resumo executivo

1. Não existe "dia útil" único: o motor precisa de três funções (bancário, trabalhista, tributário) e, por tributo, do sentido do ajuste (antecipa ou prorroga). INSS de contribuinte individual (dia 15) prorroga; INSS/DARF da empresa (dia 20) e FGTS antecipam; DAS (dia 20) prorroga.
2. Feriados nacionais 2027: 10, dos quais 3 caem no sábado (1/5, 20/11, 25/12). Páscoa 28/03/2027 (Sexta-feira Santa 26/03). Carnaval e Corpus Christi (27/05) não são feriado nacional, mas são feriados bancários. A portaria de pontos facultativos 2027 e o calendário FEBRABAN 2027 ainda não estavam publicados.
3. Isenção/redução do IRPF (Lei 15.270/2025, desde 01/01/2026): imposto zero até R$ 5.000/mês de rendimento tributável, redutor linear até R$ 7.350 (redução = 978,62 − 0,133145 × rendimento). A tabela progressiva em si não mudou.
4. Dividendos (desde 2026): retenção de 10% sobre o **total** pago no mês quando passar de R$ 50.000 por mesma PJ para mesma PF; lucros apurados até 2025 e aprovados até 31/12/2025 ficam de fora. IRPFM (mínimo para renda anual acima de R$ 600 mil) começa na declaração de 2027.
5. Salário mínimo 2027: R$ 1.743,00 (Decreto 13.219/2026 segundo a imprensa; falta o DOU). Teto do INSS 2027 e portaria de reajuste **ainda não publicados**; o teto 2026 é R$ 8.475,55.
6. MEI: limite sobe para R$ 110.000 em 2027 e R$ 140.000 em 2028 (LC 238/2026); DAS-MEI 2027 = 5% × 1.743 + ICMS/ISS = R$ 87,15 + R$ 1/R$ 5 (CBS/IBS no DAS-MEI: não confirmado).
7. Precatórios: com a EC 136/2025, o corte caiu de 2 de abril para **1º de fevereiro**; correção IPCA + 2% a.a. limitada pela Selic; União paga historicamente na 1ª quinzena de abril. O cronograma CJF de 2027 não está publicado — toda data de precatório/RPV deve ser "estimativa com intervalo".
8. Prazo vencendo agora: saque do abono salarial PIS/Pasep 2026 termina em **30/12/2026**. Abono 2027 começa em 15/02/2027.
9. Reforma tributária: 2027 extingue PIS/Cofins (CBS, referência 10,5% fixada pelo Senado), começa o Imposto Seletivo e o IBS de teste (0,1%); Simples escolhe regime de IBS/CBS em março/setembro de cada ano. Detalhes de vencimento da CBS e split payment: não confirmados.
10. Muita coisa de 2027 ainda não é norma (IRPF 2027 prazos, ITR 2027, INSS 2027, cronograma de precatórios 2027). O motor deve guardar **tabelas versionadas por vigência**, com rótulo "estimativa" e fonte, e buscar índices (Selic, IPCA, INPC, TR) pela API SGS do BCB.

---

## 2. Correções ao enunciado/premissas (importante)

| Premissa | Realidade encontrada |
|---|---|
| Limite MEI R$ 81.000 | R$ 110.000 em 2027; R$ 140.000 a partir de 2028 (LC 238/2026, art. 10; **O**) |
| Precatório inscrito até 2 de abril | Desde a EC 136/2025 o corte é **1º de fevereiro** (**O**) |
| Dividendos: 10% "sobre o que passar de 50 mil" | 10% sobre o **valor total** do mês se passar de 50 mil; não há desconto da base (**O**) |
| "Isenção até R$ 5 mil" | É **redução do IRPF** de rendimentos tributáveis (salário, pró-labore etc.), não isenção de dividendos (**O**) |
| FGTS dia 7 | Dia **20** (Lei 8.036 art. 15, FGTS Digital) (**O**) |
| DARF sempre dia 20 | Dia 20 só confirmado para DAS, INSS da empresa e FGTS; cada tributo tem a sua regra (Agenda Tributária) |
| Carnê-leão/ganho de capital: último dia útil do mês seguinte | Confirmado (carnê-leão **O**; GCAP via Agenda Tributária, **O parcial**) |
| Último lote da restituição 2026 | Divergência: 28/08 ou 31/08/2026 (NC) |

---

## 3. CALENDÁRIO

### 3.1 Dia útil

| Regra | Fonte | Vigência | Fórmula/exemplo | Conf. |
|---|---|---|---|---|
| Não há definição única de dia útil; cada norma define a sua | — | — | Funções separadas: `util_bancario`, `util_trabalhista` (sábado conta), `util_tributario` | conclusão da pesquisa |
| Dia útil bancário: exclui sábado, domingo, feriado nacional e também segunda/terça de Carnaval e Corpus Christi (Res. CMN 4.880/2020, art. 6). Quarta de Cinzas e 24/12 têm horário especial (mín. 2h). Última data útil do ano sem atendimento presencial | https://www.normaslegais.com.br/legislacao/resolucao-cmn-4880-2020.htm (texto original BCB não aberto) | desde 01/03/2021 | 31/12/2027 (sexta) é dia útil bancário sem atendimento presencial | B+ |
| Feriado estadual/municipal **não** desloca a guia do FGTS; só nacional/bancário | https://www.gov.br/trabalho-e-emprego/pt-br/servicos/empregador/fgtsdigital/perguntas-frequentes | vigente | — | O-ind |

### 3.2 Feriados nacionais 2027 (10)

Base: Lei 662/1949 (https://www.planalto.gov.br/ccivil_03/leis/l0662.htm), Lei 6.802/1980 (12/10), Lei 14.759/2023 (20/11, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/l14759.htm). **O**.

| Data | Dia | Feriado |
|---|---|---|
| 01/01 | sex | Confraternização Universal |
| 26/03 | sex | Sexta-feira Santa (móvel: Páscoa 28/03 − 2) — base legal como "nacional" **NC**; tratada como feriado nacional na prática e no calendário bancário |
| 21/04 | qua | Tiradentes |
| 01/05 | sáb | Dia do Trabalho |
| 07/09 | ter | Independência |
| 12/10 | ter | N. Sra. Aparecida |
| 02/11 | ter | Finados |
| 15/11 | seg | Proclamação da República |
| 20/11 | sáb | Consciência Negra |
| 25/12 | sáb | Natal |

Fórmulas móveis (algoritmo de Páscoa de Meeus/Gauss; Páscoa 2027 = 28/03, B): Carnaval (terça) = Páscoa − 47 dias = 09/02/2027 (segunda 08/02); Sexta-feira Santa = Páscoa − 2; Corpus Christi = Páscoa + 60 = 27/05/2027 (quinta).
Contagem confere com imprensa (B): 10 feriados, 7 em dia útil, 3 no sábado.

### 3.3 Feriados bancários e pontos facultativos

| Regra | Fonte | Vigência | Detalhe | Conf. |
|---|---|---|---|---|
| Feriado bancário = nacionais + segunda e terça de Carnaval + Corpus Christi | Res. CMN 4.880 (acima); FEBRABAN diz seguir | desde 2021 | **Derivado 2027** (dias úteis afetados): 01/01, 08/02, 09/02, 26/03, 21/04, 27/05, 07/09, 12/10, 02/11, 15/11. Sem efeito: 01/05, 20/11, 25/12 (sábados) | derivação B+; lista FEBRABAN 2027 **NC** |
| Pontos facultativos federais 2027 | Portaria MGI de 2027 **não publicada** em 28/12/2026 (a de 2026 foi a Portaria MGI 11.460/2025, DOU 30/12/2025: https://agenciagov.ebc.com.br/noticias/202512/confira-o-calendario-oficial-de-feriados-nacionais-e-pontos-facultativos-em-2026) | — | Ponto facultativo vale só para servidor federal; **não** altera dia útil bancário nem tributário. Previsões de imprensa (Carnaval 8–9/02, Cinzas 10/02 até 14h, Corpus 27/05, 28/10): não usar como regra | NC |

### 3.4 Trabalhista

| Regra | Fonte | Vigência | Fórmula/exemplo | Conf. |
|---|---|---|---|---|
| Salário até o **5º dia útil** do mês seguinte (CLT art. 459 §1º). Prática majoritária: sábado conta | https://www.jornalcontabil.com.br/noticia/pagamento-de-salario-sabado-conta-como-dia-util/ (texto da CLT não lido por truncamento) | vigente | Salário de dez/2026 pago em jan/2027: com sábado, 5º dia útil = **07/01**; sem sábado, 08/01. Parametrizar `sabado_conta=true` | B/NC (literal) |
| 13º: 1ª parcela entre fevereiro e novembro (prática 30/11); 2ª até **20/12**; pode vir com as férias se pedido em janeiro (Lei 4.749/1965). Valor = 1/12 por mês; fração ≥ 15 dias conta (Lei 4.090/1962) | https://www.planalto.gov.br/ccivil_03/leis/l4749.htm ; https://www.planalto.gov.br/ccivil_03/leis/l4090.htm | vigente | 30/11/2027 = terça; 20/12/2027 = segunda. A lei não diz o que fazer quando 20/12 não é útil; prática: antecipar | O (lei); antecipação NC |
| Férias: 30 dias após 12 meses (art. 130), gozo em até 12 meses (art. 134), dobra se fora do prazo (art. 137), pagamento até **2 dias antes** do início (art. 145), mais 1/3 constitucional | https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm | vigente | Início 18/01/2027 (seg): pagar até 16/01 (sáb); prática: sexta 15/01. férias = salário × 4/3 | O; recuo de data NC |

### 3.5 Tributos e encargos federais (sentido do ajuste por tributo)

| Regra | Fonte | Vigência | Fórmula/exemplo | Conf. |
|---|---|---|---|---|
| **INSS (Lei 8.212, art. 30 §2)**: sem expediente bancário, contribuinte individual/facultativo (dia 15) vai para o dia útil **seguinte**; empresa (dia 20) vai para o dia útil **anterior** | https://www.planalto.gov.br/ccivil_03/leis/l8212compilado.htm | vigente | CI 2027: 15/05 sáb → 17/05; 15/08 dom → 16/08; 15/11 (feriado seg) → 16/11. Empresa: 20/02 → 19/02; 20/03 → 19/03; 20/06 → 18/06; 20/11 → 19/11 | O (§2 lido; incisos por resumo) |
| **FGTS** (Lei 8.036 art. 15; FGTS Digital): dia **20**; sem expediente, **antecipa** para o dia útil anterior; Pix até 21:59:59 do dia | https://www.planalto.gov.br/ccivil_03/leis/l8036consol.htm ; manual FGTS Digital 1.50 (https://www.gov.br/trabalho-e-emprego/pt-br/servicos/empregador/fgtsdigital/manual-e-documentacao-tecnica/manual-do-orientacao-do-fgts-digital-versao-1-50-20-03-2026.pdf) | vigente | Competência 01/2027: 20/02/2027 é sábado → **19/02/2027** | O |
| **DAS (Simples e MEI)**: dia 20 do mês seguinte; sem expediente → dia útil **seguinte** | manual PGMEI https://www8.receita.fazenda.gov.br/simplesnacional/arquivos/manual/manual_pgmei_2018.pdf | vigente; há prorrogações extraordinárias por resolução do CGSN | 20/02/2027 sáb → **22/02**; 20/03 → 22/03; 20/06 → 21/06; 20/11 → 22/11 | O (manual 2018); resolução atual NC |
| DCTFWeb entregue até o dia 15; DARF do dia 20 | gov.br/receitafederal (instruções DARF-DCTFWeb) | vigente | — | O-ind/B; regra geral do dia 15/20 não confirmada em texto |
| IRPJ/CSLL trimestral e estimativa: último dia útil do mês seguinte (Lei 9.430 arts. 5 e 6; juros Selic + 1%) | https://www.planalto.gov.br/ccivil_03/leis/l9430.htm | vigente | Só se o CNPJ for Presumido/Real | O |
| Retenções de PIS/Cofins/CSLL e IRRF: regra "dia útil anterior" na Lei 11.933/2009 | https://www.planalto.gov.br/ccivil_03/_Ato2007-2010/2009/Lei/L11933.htm | vigente | Conferir a Agenda Tributária mensal para o código | O parcial |

Agenda Tributária oficial (consultar a cada mês): https://www.gov.br/receitafederal/pt-br/assuntos/agenda-tributaria

### 3.6 IRPF

| Regra | Fonte | Vigência | Fórmula/exemplo | Conf. |
|---|---|---|---|---|
| **Cotas do ajuste anual** (Lei 9.250 art. 14): até 8 cotas, nenhuma < R$ 50; imposto < R$ 100 em cota única; 1ª cota no mês da entrega; demais no último dia útil de cada mês com Selic acumulada + 1% | https://www.planalto.gov.br/ccivil_03/leis/l9250.htm | vigente | Imposto R$ 800 → 8 × R$ 100; R$ 350 → no máx. 7 cotas (350/7 = 50); R$ 90 → cota única | O (R$ 100 e 1% por resumo — conferir literal) |
| **Carnê-leão**: até o último dia útil do mês seguinte ao do recebimento; DARF 0190 | https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/carne-leao | vigente | Último dia útil de cada mês de 2027 (CALC, só feriados nacionais): jan 29, fev 26, mar 31, abr 30, mai 31, jun 30, jul 30, ago 31, set 30, out 29, nov 30, dez 31 (DARF até 29/12 na prática por falta de atendimento no último dia). Valor mínimo de R$ 10: NC | O (prazo) |
| **Ganho de capital**: mesmo prazo (código 4600 na Agenda); renda variável B3 código 6015 | https://www.gov.br/pt-br/servicos/apurar-imposto-sobre-ganhos-de-capital ; Agenda Tributária | vigente | — | O parcial |
| **Declaração 2026** (ano-base 2025): 23/03 a 29/05/2026; limite de obrigatoriedade R$ 35.584; lotes 29/05, 30/06, 31/07 e 31/08 (agenciagov; imprensa cita 28/08 para o último) | https://agenciagov.ebc.com.br/noticias/202603/receita-federal-anuncia-regras-para-declaracao-do-imposto-de-renda-da-pessoa-fisica-2026 | realizada | Ordem de restituição: entrega + prioridades legais | O; último lote divergente |
| **Declaração 2027** (ano-base 2026): a Receita não divulgou prazos/regras até 22/12/2026. Padrão: meados de março a 31/05, com restituição em lotes | https://www.mixvale.com.br/2026/12/22/imposto-de-renda-2027-ano-base-2026-quem-deve-declarar-e-prazos/amp/ | — | **Não parametrizar datas fixas** | NC (projeção) |

### 3.7 Tributos territoriais

| Regra | Fonte | Vigência | Detalhe | Conf. |
|---|---|---|---|---|
| **ITR 2026** (referência): DITR 10/08 a 30/09/2026; cota única/1ª cota até 30/09; até 4 cotas, mínimo R$ 50; imposto < R$ 100 cota única; DARF 1070 (IN RFB 2.330/2026) | https://www.normaslegais.com.br/legislacao/instrucao-normativa-rfb-2330-2026.htm | 2026 | ITR 2027: IN não publicada → NC | B+ |
| **IPVA** (estadual, varia por UF). Exemplo SP 2027 (Decreto 70.960/2026): cota única com 3% de desconto em janeiro; até 5 cotas conforme valor em UFESP; vencimento por final de placa (1→11 a 0→22 de janeiro) | https://www.cnnbrasil.com.br/auto/ipva-2027-confira-calendario-de-pagamento-e-descontos-em-sp/ | 2027 | Confirmar na Sefaz-SP | B |
| **IPTU** (municipal) | — | — | Não pesquisado; entrada manual por município | NC |

---

## 4. VALORES

### 4.1 Índices e séries do BCB (API SGS)

API: `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{N}/dados?formato=json` (parâmetros `dataInicial`/`dataFinal` dd/MM/aaaa, ou `/dados/ultimos/{n}`). Catálogo: https://www3.bcb.gov.br/sgspub/

| Índice | Série | Valores recentes lidos | Conf. |
|---|---|---|---|
| Selic meta | 432 | 13,75% a.a. desde 16/09/2026, mantida em 08–09/12/2026 (Copom). A consulta à série devolveu datas estranhas: reconferir | O-ind |
| Selic acumulada no mês / diária | 4390 / 11 (e 1178, 4189 a.a. base 252, a conferir) | valores não lidos | códigos O-ind; valores NC |
| IPCA | 433 | ago/26 −0,32; set 0,82; out 0,14; nov 0,36 (%) | O (API) |
| INPC | 188 | set/26 0,82; out 0,22; nov 0,41 (%) | O (API) |
| IGP-M | 189 | set/26 1,57; out 1,47; nov 1,24 (%) | O (API; reconferir) |
| TR | 226 (diária; cada ponto vale 30 dias) | 22/12/26 0,1688%; 23/12 0,1686%; 24/12 0,1392% | O (API); fórmula e resolução CMN B/NC |
| CDI | 12 / 4391 (códigos de conhecimento) | — | NC |

**Regra de acumulação:** fator = Π(1 + i_k/100); acumulado = fator − 1. Nunca somar percentuais, **exceto** onde a norma manda somar. Exemplo: IPCA out 0,14% e nov 0,36% → 1,0014 × 1,0036 = 1,005005 → **0,5005%**. Equivalência: i_mês = (1 + i_ano)^(1/12) − 1; taxa diária base 252 = (1 + i_ano)^(1/252) − 1.

### 4.2 Tributos federais em atraso

| Regra | Fonte | Vigência | Fórmula/exemplo | Conf. |
|---|---|---|---|---|
| **Multa de mora**: 0,33% por dia de atraso, limitada a 20% (Lei 9.430 art. 61) | https://www.planalto.gov.br/ccivil_03/leis/l9430.htm | vigente | 20% é atingido em ~61 dias | O-ind (texto truncado) |
| **Juros de mora**: Selic acumulada do mês seguinte ao do vencimento até o mês anterior ao do pagamento **+ 1% no mês do pagamento** (Lei 9.430 art. 5º §3º; Lei 9.065 art. 13) | https://www.planalto.gov.br/ccivil_03/leis/l9065.htm | vigente | Pago no mês seguinte ao vencimento: só o 1%. A RFB/Sicalc **soma** as taxas mensais (prática; NC no texto da lei) | O |
| **Exemplo**: principal R$ 1.000, vence 10/09/2026, pago 15/12/2026 (96 dias) | CALC | — | Multa 20% = 200,00; juros com Selic ilustrativa de out 1,10% + nov 1,05% + 1% = 3,15% → 31,50; **total 1.231,50**. Usar as taxas oficiais da tabela RFB ("Acréscimos legais"), não as ilustrativas | CALC |

### 4.3 IRRF / IRPF mensal (efeitos desde 01/01/2026)

Fontes: Lei 15.270/2025 (https://planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm) e tabela RFB (https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/tabelas/2026). **O**.

| Item | Regra |
|---|---|
| Tabela progressiva mensal (inalterada) | até 2.428,80 isento; 2.428,81–2.826,65: 7,5% (dedução 182,16); –3.751,05: 15% (394,16); –4.664,68: 22,5% (675,49); acima: 27,5% (908,73). imposto = base × alíquota − parcela a deduzir |
| Dependente | R$ 189,59/mês |
| Desconto simplificado | R$ 607,20/mês |
| **Redução mensal (art. 3º-A, Lei 9.250)** | rendimento tributável ≤ 5.000: imposto zerado (máx. R$ 312,89); 5.000,01 a 7.350: redução = 978,62 − 0,133145 × rendimento; > 7.350: sem redução; nunca excede o imposto da tabela; vale para o 13º. A variável é o rendimento tributável bruto (dedução minha do exemplo oficial; NC o texto literal) |
| Exemplo oficial | bruto 6.000; base 6.000 − 607,20 = 5.392,80 → 5.392,80 × 27,5% − 908,73 = **574,29**; redução 978,62 − 0,133145 × 6.000 = **179,75**; IRRF = **394,54** |
| Exemplo bruto 5.000 (CALC) | base 4.392,80 → 312,89; redução zera → IRRF **0** |
| **Redução anual** | ano-base 2026: renda ≤ 60.000 → R$ 2.694,15 (zera); 60.000,01 a 88.200: 8.429,73 − 0,095575 × renda anual |
| **IRPFM** (art. 16-A) | renda anual > R$ 600.000 (primeiro ano-base 2026, declaração 2027); alíquota % = REND/60.000 − 10 (0% em 600 mil, 10% a partir de 1,2 mi); abatem-se IRPF devido, IRRF exclusivo e o IRRF de 10% de dividendos. Ex.: renda 900.000 → 900.000/60.000 − 10 = 5% |
| 2027 | nenhuma tabela mensal nova encontrada; a de 2026 segue. NC |

### 4.4 INSS

| Regra | Fonte | Vigência | Valores | Conf. |
|---|---|---|---|---|
| Empregado/doméstico/avulso 2026 (Portaria Interministerial MPS/MF 13, de 09/01/2026) — **progressivo por faixas** | https://documentacao.senior.com.br/exigenciaslegais/noticias/trabalhista-previdenciaria/2026/2026-01-12-trabalhista-portaria-interministerial-mps-mf-n-13-nova-tabela-de-contribuicao-do-inss-para-2026/ | jan/2026 | até 1.621,00: 7,5%; –2.902,84: 9%; –4.354,27: 12%; –8.475,55: 14%. **Teto R$ 8.475,55**; contribuição máxima R$ 988,09. Salário-família R$ 67,54 (remuneração até 1.980,38) | O-ind |
| Contribuinte individual/facultativo | blogs; Lei 8.212 art. 21 não aberta | 2026 | 20% sobre base entre mínimo e teto; plano simplificado 11% sobre o mínimo; MEI/baixa renda 5% | B |
| **Salário mínimo 2027** | Decreto 13.219, de 23/12/2026 (número de **uma** fonte): https://jornalcontabil.com.br/noticia/salario-minimo-de-2027-sera-de-r-1-743-aumento-foi-de-751/amp/ | 01/01/2027 | **R$ 1.743,00** (+7,5%); diário 58,10; hora 8,30 | O-ind (DOU não lido) |
| **Teto INSS 2027** | portaria não publicada até 28/12/2026 | — | Estimativa **CALC** (não oficial): 8.475,55 × (1 + INPC 2026 ≈ 4,9%) ≈ R$ 8.890. Tratar como placeholder | NC |

### 4.5 Crédito, parcelas, CET e IOF

| Regra | Fonte | Fórmula/exemplo | Conf. |
|---|---|---|---|
| **Price**: PMT = PV·i / (1 − (1+i)^−n) | matemática financeira | PV 10.000, i 2% a.m., n 12 → PMT **945,60**; juros totais 1.347,20 | CALC |
| **SAC**: A = PV/n; parcela_k = A + i·saldo_{k−1} | idem | A = 833,33; parcela 1 = 1.033,33; parcela 12 = 850,00; juros totais = i·PV·(n+1)/2 = **1.300,00** | CALC |
| **CET** (Res. CMN 4.881/2020, que revogou a 3.517/2007) | https://normativos.bcb.gov.br | CET = TIR do fluxo: valor liberado líquido de tarifas à vista contra todas as parcelas e encargos. Quais itens entram (IOF, seguro): NC | O-ind |
| **IOF crédito PF** (Decreto 6.306/2007 art. 7º, compilado; Decreto 12.499/2025) | https://planalto.gov.br/ccivil_03/_Ato2007-2010/2007/Decreto/D6306compilado.htm | 0,0082% ao dia (máx. 365 dias) + adicional 0,38% sobre o principal; teto 3,373%. IOF = Σ(amort_k × 0,000082 × min(dias_k, 365)) + 0,0038 × PV. Exemplo SAC acima, parcelas a cada 30 dias: Σ dias = 2.340 → 159,90 + 38,00 = **R$ 197,90 (1,98%)** | O (fórmula é minha leitura) |
| Disputa do IOF no STF | https://noticias.stf.jus.br/postsnoticias/stf-restabelece-parcialmente-decreto-que-eleva-aliquotas-do-iof/ | O Decreto Legislativo 176/2025 sustou os decretos; Moraes restabeleceu os decretos (exceto "risco sacado"); mérito (ADC 96, ADIs 7827/7839) sem julgamento final encontrado. Tratar o decreto como vigente, com alerta | O (notícia STF) |
| IOF câmbio (art. 15-B): 3,5% cartões/espécie/disponibilidade no exterior; 1,10% remessa para investimento; 0,38% demais entradas; 0% exportação (idas e vindas pelos decretos 12.466/12.467/12.499) | idem | — | O (resumo) |
| IOF seguros (art. 22): 0,38% vida/acidentes; 2,38% saúde; 7,38% demais; VGBL isento até R$ 600.000/ano em 2026, 5% sobre o excedente | idem | — | O (resumo) |
| IOF resgate renda fixa < 30 dias: tabela regressiva de 96% do rendimento (dia 1) até 0% (dia 30); isentos LCI/LCA, poupança, renda variável | idem | Anexo dia a dia NC | O-ind |

### 4.6 Investimentos: rendimento e IR

| Regra | Fonte | Detalhe | Conf. |
|---|---|---|---|
| **Poupança** (Lei 8.177/91 art. 12, redação Lei 12.703/2012) | https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12703.htm | Selic meta > 8,5% a.a.: **0,5% a.m. + TR**; ≤ 8,5%: 70% da Selic meta + TR; vale a meta na data de início do período (aniversário). Hoje (13,75%): 0,5% + TR. R$ 10.000 com TR 0,17% (ilustrativa): 1,005 × 1,0017 − 1 = 0,6709% → R$ 67,09. Isenta de IR para PF | O |
| **CDB/LDB**: fator = (1 + CDI_aa)^(du/252); % do CDI: 1 + (fator_CDI − 1) × p | prática de mercado | 100% CDI ~13,65% a.a., 126 du → 1,0661 → R$ 661 sobre R$ 10.000; IR 22,5% → líquido ≈ R$ 512 (CDI aproximado, CALC) | B/CALC |
| **IR regressivo renda fixa** (Lei 11.033/2004 art. 1º) | https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/manuais/orientacao-tributaria/fundosdeinvestimento | até 180 dias 22,5%; 181–360 20%; 361–720 17,5%; > 720 15% (sobre o rendimento, na fonte) | O-ind |
| **LCI/LCA/CRI/CRA** isentas para PF (Lei 11.033 art. 3º) | idem | A **MP 1303/2025 caducou em 08/10/2025** (https://www.congressonacional.leg.br/materias/medidas-provisorias/-/mpv/169059) e não alterou isso; nenhum projeto substituto aprovado encontrado em 2026 (NC) | O |
| **Tesouro Direto** | https://b3.com.br/pt_br/produtos-e-servicos/tarifas/tarifas-de-tesouro-direto/ | IR regressivo + IOF < 30 dias; custódia B3 0,20% a.a. (semestral desde 31/12/2024; Tesouro Selic isento até R$ 10 mil); corretagem depende da corretora (NC) | O-ind |
| **Fundos: come-cotas** (Lei 14.754/2023) | blog + O-ind | últimas datas de maio e novembro; 15% (longo prazo) ou 20% (curto); complementa no resgate; fundos de ações sem come-cotas (15% no resgate) | B/O-ind |
| **Ações (swing)** | https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda/pagamento/ganhos-de-capital/operacoes-nao-sujeitas | 15% sobre o ganho; isento se vendas totais no mês ≤ R$ 20.000 (só ações à vista); prejuízo compensável; DARF no último dia útil do mês seguinte | O-ind |
| **Day trade** | Lei 11.033 | 20%, sem isenção de R$ 20 mil; IRRF 1% do ganho (IRRF swing 0,005%) | B; IRRF NC |
| **FIIs** | Lei 8.668/93 | rendimentos isentos p/ PF com ≥ 100 cotistas, cotas em bolsa e PF < 10%; ganho na venda 20% sem isenção de R$ 20 mil (fontes divergem) | B/NC |
| **ETFs** | — | 15% (uma fonte disse 17,5%, descartada) | NC |

---

## 5. DIREITOS E RECEBIMENTOS FUTUROS

### 5.1 Ação judicial → precatório/RPV

**Modelo de estados** (convenção do projeto, não da lei): `SENTENCA → TRANSITADO → CUMPRIMENTO → EXPEDIDO → PAGO`. Contra a Fazenda não há penhora: o pagamento só ocorre por requisitório (CF art. 100). **Só `EXPEDIDO` tem data estimável**; antes disso, só probabilidade, sem data.

| Regra | Fonte | Vigência | Fórmula/exemplo | Conf. |
|---|---|---|---|---|
| **Corte orçamentário**: requisitório apresentado até **1º de fevereiro** do ano N entra no orçamento de N+1 e deve ser pago até o fim de N+1 (EC 136/2025 antecipou o corte de 2 de abril) | https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc136.htm ; https://portal.trf6.jus.br/emenda-constitucional-no-136-2025-altera-criterios-de-atualizacao-e-antecipa-prazo-para-inclusao-de-precatorios-na-proposta-orcamentaria/ | desde 09–10/09/2025 | Expedido 15/01/2026 → orçamento 2027, pago até 31/12/2027 (União paga antes, ver abaixo). Expedido 10/02/2026 → orçamento 2028 | O |
| **Correção** (EC 113/2021 art. 3º; EC 136 reescreveu): IPCA + juros simples de 2% a.a., sem juros compensatórios; **limitada pela Selic acumulada** (aplica-se a menor); sem juros de mora se pago no prazo; crédito tributário segue o critério da Fazenda (Selic) | Planalto EC 136 | EC 113: 09/12/2021; EC 136: set/2025 | fator = min(IPCA_acum + 0,02 × anos ; Selic_acum). Ex. (blog): IPCA 5%, Selic 14% em 12 meses → ≈ R$ 107 mil por IPCA+2% contra ≈ R$ 114 mil pela Selic, vale o menor | O (texto); exemplo B |
| **Estados/DF/municípios**: IPCA + 2% a.a. simples, limitado pela Selic, desde 01/08/2025 (ADCT art. 97 §§16/16-A); TRF6 cita a promulgação como marco (divergência menor) | Planalto EC 136 | 01/08/2025 | — | O |
| **Teto anual por ente** (art. 100 §23): % da RCL do exercício anterior conforme estoque em mora em 1º/jan: ≤15% → 1%; –25% → 1,5%; –35% → 2%; –45% → 2,5%; –55% → 3%; –65% → 3,5%; –75% → 4%; –85% → 4,5%; >85% → 5%; acima de 2036 sobem 0,5 p.p. por década; acordo direto com deságio fora do teto (§29); sanções (§27) | Planalto EC 136 | desde 09/09/2025 | RCL R$ 1 bi, estoque 40% da RCL → 2,5% × 1 bi = R$ 25 mi/ano | O |
| **Limite de RPV — União**: 60 salários mínimos (Lei 10.259/2001) | https://www.gov.br/planejamento/pt-br/centrais-de-conteudo/publicacoes/outras-publicacoes-pasta/informe-precatorios-2027-1.pdf (texto não extraído) | vigente | 2026: 60 × 1.621 = **R$ 97.260,00**; 2027 (SM 1.743): 60 × 1.743 = R$ 104.580,00 (CALC; SM 2027 O-ind) | O-ind |
| **Limite de RPV — estados/municípios**: ADCT art. 87: 40 SM (estado/DF) e 30 SM (município) sem lei local; lei local pode fixar menos (não inferior ao maior benefício do RGPS) | https://www.tjmg.jus.br/portal-tjmg/processos/precatorios/qual-e-o-valor-da-rpv.htm | permanente | 2026 sem lei local: estado R$ 64.840; município R$ 48.630 (CALC). Ex.: RS e RO fixaram 10 SM. **Tabela por ente necessária** | ADCT O; valores por ente B/NC |
| **Prazo RPV federal**: 2 meses após o recebimento pelo tribunal (conhecimento prévio); CJF libera lotes mensais por TRF (nota de 18/09/2026: R$ 3,22 bi, 278.063 beneficiários) | https://www.cjf.jus.br/cjf/noticias/2026/setembro/cjf-libera-o-pagamento-de-rpvs-a-mais-de-278-mil-beneficiarios-as | 2026 | data_RPV ≈ autuação + 2 meses; saque por TRF | lotes O; 2 meses NC |
| **Cronograma precatórios União 2026**: Cronograma de Desembolso Anual no DOU de 10/02/2026; recursos aos TRFs em março; saque a partir de 13/04 (TRF2) e 15/04/2026 (TRF4) | https://www.trf4.jus.br/0ryDJ ; https://portal.trf6.jus.br/cjf-comunica-a-publicacao-do-cronograma-de-desembolso-anual-da-justica-federal-para-2026/ | 2026 | padrão: 1ª quinzena de abril | O |
| **Cronograma 2027**: **não encontrado** (nem relação de precatórios nem proposta CJF 2027). Estimativa da SOF: R$ 44,9 bi de precatórios da União em 2027 (https://www.infomoney.com.br/?p=3271188). Precatórios e RPV passam a entrar na meta de resultado primário (mín. 10%/ano), com risco de atraso | — | 2027 | **Hipótese de trabalho:** 1ª quinzena de abril/2027, marcada como estimativa | NC |
| **Ordem e preferências**: alimentares primeiro (CF art. 100 §1º); idosos/doentes graves/PCD com superpreferência até um múltiplo do RPV (§2º); cronológica dentro de cada grupo | Planalto EC 136 (§1º lido; §2º e limite exato **NC**); EC 114/2021 (parcelamento/superpreferência) NC | permanente | superpreferência → alimentar → comum | O parcial |
| **Tributação**: retenção de 3% de IR na fonte (Justiça Federal) sobre o montante, sem deduções; rendimentos acumulados na ficha **RRA** da declaração (calculadora: https://www.gov.br/pt-br/servicos/calcular-imposto-de-renda-sobre-rendimentos-recebidos-acumuladamente); honorários dedutíveis; cessão tem tratamento próprio (Receita reafirmou regras em nov/2025) | band.com.br (B); contadores.cnt.br (B) | 2026 | RRA: imposto = tabela_mensal(rendimento ÷ meses) × meses. Ex.: R$ 60.000 ÷ 24 = R$ 2.500/mês → aplica-se a tabela a 2.500 e multiplica por 24 | retenção 3% B; fórmula RRA NC |
| **Cessão de crédito** (art. 100 §13): permitida; o cessionário não herda a preferência de idoso/doente | — | — | — | NC |
| **Data-base de atualização 1º de julho** | — | — | histórica; se a EC 136 ou a Res. CJF 983/2026 mudaram: NC (PDF da resolução ficou ilegível na leitura) | NC |

### 5.2 Algoritmo para estimar a data provável de RPV/precatório

```
ENTRADA: ente (União|Estado|Município), data_expedição, valor_atualizado, flags (idoso/doente/PCD, alimentar)

1. Classificar
   União: RPV se valor ≤ 60 × SM vigente; senão precatório.
   Estado/Município: RPV se valor ≤ limite da lei local (tabela por ente); sem lei local, 40 SM (estado) ou 30 SM (município).
2. Se RPV
   data ≈ autuação_no_tribunal + 2 meses (a confirmar); União: ajustar ao lote mensal do TRF.
   Confiança média; entes locais atrasam com frequência.
3. Se precatório da União
   expedição ≤ 01/02/N → orçamento N+1; senão N+2.
   data provável = 1ª quinzena de abril do ano do orçamento (padrão CJF 2026); limite = 31/12 do mesmo ano.
   Se o cronograma do ano não foi publicado: marcar "estimado".
4. Se precatório de Estado/DF/Município
   ano do orçamento = mesma regra do corte de 01/02;
   ritmo limitado pelo teto do §23 (faixa% × RCL do ano anterior): estimar quantos anos o caixa anual leva para cobrir a fila à frente;
   confiança baixa.
5. Preferência: superpreferência → alimentar → comum (ordem cronológica dentro de cada grupo).
6. Correção do valor futuro: min(IPCA_acum + 2% a.a. simples ; Selic_acum); sem mora se pago no prazo. IPCA e Selic futuros = premissas explícitas.
7. Líquido: valor − 3% IR na fonte (União) − honorários contratuais − IR final via RRA na declaração.
8. Saída: {data_provável, intervalo (otimista = abril; conservador = 31/12), confiança, pendências}.
```

### 5.3 Restituição de IR

| Regra | Fonte | Vigência | Detalhe | Conf. |
|---|---|---|---|---|
| Lotes IRPF 2026: 29/05, 30/06, 31/07 e 28/08 ou 31/08 (divergência); ~80% nos dois primeiros lotes | agenciagov (31/08) e imprensa (28/08) | 2026 | Ordem: data de entrega + prioridades legais (idosos, PCD, doença grave, professores) | O/B |
| Consulta: "Meu Imposto de Renda → Consultar Restituição" | gov.br/receitafederal | — | — | O |
| Correção: Selic acumulada do mês seguinte ao prazo de entrega até o mês anterior ao pagamento + 1% no mês do pagamento | conhecimento prévio | — | NC | NC |
| Lote residual: Receita abre consulta (dez/2025) | https://www.opovo.com.br/noticias/economia/2025/12/22/receita-abre-consulta-a-lote-residual-do-imposto-de-renda.html | — | — | B |
| Restituição 2027 (ano-base 2026) | não há calendário oficial | 2027 | Suposição: entrega mar–mai, lotes mai–set | NC |

### 5.4 Abono PIS/Pasep

| Regra | Fonte | Vigência | Detalhe | Conf. |
|---|---|---|---|---|
| **Abono 2026** (ano-base 2024): remuneração média até R$ 2.766; ≥ 30 dias trabalhados; ≥ 5 anos de inscrição; pagamento escalonado por mês de nascimento de 16/02 a 17/08/2026; **saque até 30/12/2026**; Caixa (PIS) e BB (Pasep) | https://www.gov.br/pt-br/servicos/receber-o-abono-salarial | 2026 | valor = SM/12 × meses trabalhados; 12 meses = R$ 1.621; 7 meses ≈ R$ 945,58 (CALC) | O |
| **Abono 2027** (ano-base 2025): remuneração até R$ 2.874; pagamento a partir de **15/02/2027** (dia 15 de cada mês, ou 1º dia útil seguinte, fev–ago, por mês de nascimento); saque até 30/12/2027; Res. Codefat 1.032/2025 | https://www.legisweb.com.br/legislacao/?id=488864 ; https://www.gov.br/trabalho-e-emprego/pt-br/servicos/trabalhador/abono-salarial | 2027 | valor proporcional ao SM 2027 | resolução O-ind; teto e datas B |

**ALERTA:** o saque do abono 2026 vence em 30/12/2026, dois dias após esta pesquisa.

### 5.5 Seguro-desemprego

| Regra | Fonte | Vigência | Fórmula/exemplo | Conf. |
|---|---|---|---|---|
| Valores 2026 (reajuste INPC 3,90%): piso R$ 1.621,00; teto **R$ 2.518,65**. Faixa 1: média ≤ 2.222,17 → ×0,8; faixa 2: 2.222,18–3.703,99 → 1.777,74 + 0,5 × (média − 2.222,17); faixa 3: > 3.703,99 → 2.518,65 | https://agenciagov.ebc.com.br/noticias/202601/mte-reajusta-valores-do-beneficio-seguro-desemprego | desde 11/01/2026 | Média R$ 3.000 → 1.777,74 + 0,5 × 777,83 = **R$ 2.166,66** | O |
| Requerimento: do 7º ao 120º dia após a demissão (doméstico 7 a 90); 1ª parcela 30 dias após o pedido, demais a cada 30 dias | https://www.gov.br/trabalho-e-previdencia/pt-br/servicos/trabalhador/seguro-desemprego/perguntas-e-respostas-seguro-desemprego | permanente | janela = [dem+7d, dem+120d]; parcela_n = pedido + 30d × n | O |
| Carência: 1ª solicitação 12 salários nos últimos 18 meses; 2ª 9 nos últimos 12; 3ª em diante 6 nos últimos 6 (Res. Codefat 957/2022; Lei 7.998) | https://portalfat.mte.gov.br/wp-content/uploads/2022/09/Resolucao-no-957-de-21-de-setembro-de-2022.pdf ; https://www.planalto.gov.br/ccivil_03/leis/l7998.htm | vigente | — | O-ind |
| Nº de parcelas: 3 a 5 conforme meses trabalhados (a redação do art. 9º da Res. 957 tem ambiguidade — conferir texto integral) | idem | — | — | NC (detalhe) |

### 5.6 Acordos trabalhistas, FGTS, valores esquecidos, ressarcimentos

| Regra | Fonte | Detalhe | Conf. |
|---|---|---|---|
| **Correção (ADC 58, STF)**: fase pré-judicial IPCA-E; da citação em diante Selic (já inclui juros); não cumular | https://legis.senado.leg.br/norma/33230604 | valor = principal × IPCA-E até a citação, depois × Selic acumulada. Efeito da Lei 14.905/2024: não verificado | O (ADC 58) |
| Prazo de pagamento, INSS e IR sobre acordo | — | O prazo vem do termo homologado; incidência depende da natureza das verbas; IR pode ir por RRA — **sem fonte oficial** | NC |
| **Saque-aniversário FGTS**: disponível a partir do 1º dia útil do mês de aniversário por 3 meses; optante demitido mantém regras do saque-aniversário (só multa de 40%); voltar ao saque-rescisão após 24 meses; mudanças de antecipação desde 01/11/2025 (Res. CCFGTS 1.130/2025) | https://agenciabrasil.ebc.com.br/economia/noticia/2026-01/saque-aniversario-do-fgts-2026-comeca-ser-liberado ; https://www.caixa.gov.br/beneficios-trabalhador/fgts/saque-FGTS | tabela de alíquotas não confirmada | B/O-ind |
| FGTS não sacado/resíduos | — | tratar como "consultar no app FGTS" | NC |
| **Valores a Receber (BCB/SVR)**: consulta gratuita por CPF e pedido no próprio sistema: https://www.gov.br/pt-br/servicos/consultar-e-solicitar-a-devolucao-de-valores-a-receber ; o BC não envia links nem faz contato. Balanço: ≈ R$ 5,12 bi ainda disponíveis (imprensa, ago/2026) | https://istoedinheiro.com.br/valores-a-receber-5-bilhoes-esquecidos-bancos-brasil | — | consulta O; números B |
| **DPVAT/SPVAT**: LC 207/2024 criou o SPVAT; parecer da AGU e a Serasa dizem que o novo modelo foi revogado/não cobrado; outros sites tratam como vigente sem fonte oficial. **O app não deve calcular indenização de SPVAT em 2026** | https://legis.senado.leg.br/norma/38505601/publicacao/38507761 ; parecer AGU | — | LC/parecer O; situação atual NC (inferência: provavelmente não vigente) |
| Restituição de taxas, ressarcimento de seguro | — | sem fonte oficial pesquisada | NC |

---

## 6. CNPJ DO DONO

### 6.1 MEI

| Regra | Fonte | Vigência | Fórmula/exemplo | Conf. |
|---|---|---|---|---|
| **Limite de faturamento**: R$ 110.000 em 2027; R$ 140.000 a partir de 2028 (LC 238/2026, de 21/10/2026); início de atividade em 2027: R$ 9.166,67 por mês (art. 2º); efeitos em 01/01/2027 (art. 10, II); mudança dos §§1º/2º do art. 18-A só em 01/01/2028. Até **2 empregados** (art. 18-C) | https://www.planalto.gov.br/ccivil_03/Leis/LCP/Lcp238.htm | 2027+ | Limite proporcional = limite/12 × meses (2028: R$ 11.666,67/mês) | O |
| **DAS-MEI** = 5% do salário mínimo + ICMS R$ 1 + ISS R$ 5; caminhoneiro 12% | 2026 oficial: https://www8.receita.fazenda.gov.br/simplesnacional/Noticias/NoticiaCompleta.aspx%3Fid%3Dc3b2044c-ff97-432a-b33c-ecf2a3df6dc3 | 2026 O; 2027 B | 2026: 5% × 1.621 = **81,05**. 2027: 5% × 1.743 = **87,15**; serviços 92,15; comércio 88,15; comércio e serviços 93,15; caminhoneiro 209,16. Competência dez/2026 (paga em 20/01/2027) usa o valor de 2026 | 2026 O; 2027 B (CALC) |
| **CBS/IBS no DAS-MEI**: um blog fala em R$ 1,00 a mais (R$ 0,994 CBS + R$ 0,006 IBS) em 2027–2028 e cobrança adiada para 01/03/2027; sem orientação oficial sobre jan/fev | https://www.esimplesauditoria.com/das-mei-2027.md ; https://www.companyhero.com/blog/valor-do-das-mei | 2027 | Parâmetro opcional **desligado**; usar o valor que o PGMEI gerar | NC |
| **Vencimento**: dia 20 do mês seguinte; próximo dia útil se não houver expediente | ver §3.5 | — | jan/2027 → 20/02 sáb → 22/02/2027 | O/B |
| **DASN-SIMEI**: até 31/05 do ano seguinte | conhecimento geral | — | 31/05/2027 é segunda | NC nesta pesquisa |
| **Excesso do limite**: até 20% acima → DAS complementar e migração para ME no ano seguinte; acima de 20% → desenquadramento retroativo (regra antiga em https://www.gov.br/memp/pt-br/teto-do-mei) | — | — | para 2027 a tolerância seria 132.000 (CALC); a LC 238 lida não mostra a regra; Res. CGSN 198 com transição não verificada | NC |

### 6.2 Simples, Presumido, folha e acessórias

| Tema | O que se sabe | Conf. |
|---|---|---|
| DAS Simples | dia 20, PGDAS-D; limite R$ 4,8 mi segue em 2027 (um blog); anexos, Fator R (28%), sublimite: **não pesquisados** | NC |
| DEFIS (31/03), dispensa de ECD/ECF no Simples e obrigatoriedade no Presumido | conhecimento geral, sem fonte aberta | NC |
| **Pró-labore e INSS** | 11% sobre o pró-labore (mínimo 1 SM, teto do INSS); IRRF pela tabela mensal com a redução da Lei 15.270 (ver §4.3); teto INSS 2027 não publicado | tabela O; pró-labore 11% NC |
| **DIRF**: extinta para fatos geradores a partir de 01/01/2025; substituída por eSocial e EFD-Reinf (envio mensal, em regra até o dia 15 do mês seguinte) | https://www.contabeis.com.br/noticias/74493/dirf-extinta-saiba-como-corrigir-dados-no-esocial-e-efd-reinf/ | B |
| EFD-Reinf em 2027: continua; layout 1.4 (jun/2026) retirou o R-2070; novos eventos/prazos por publicar | https://netcpa.com.br/colunas/dctfweb-e-efd-reinf-mudancas-nas-obrigacoes-no-proximo-ano/28779 | B/NC |
| **ECD/ECF**: regra = último dia útil de maio (ECD) e de julho (ECF); 2026 foram 29/05 e 31/07. CALC 2027: ECD **31/05/2027** (seg), ECF **30/07/2027** (sex, pois 31/07 é sábado) | https://www.contabeis.com.br/tudo-sobre/calendario-tributario | B; 2027 NC |
| DCTFWeb: entrega até o dia 15 e DARF dia 20 (um calendário de 2026 listou 31/07 para fatos de junho: inconsistência) | — | NC |
| Certificado digital A1/A3, alvarás/taxa de funcionamento (municipal), CND, separação PF × PJ (art. 50 do Código Civil: confusão patrimonial) | **não pesquisados** | NC |

### 6.3 Dividendos e distribuição de lucros (Lei 15.270/2025; https://www.planalto.gov.br/CCivil_03/_Ato2023-2026/2025/Lei/L15270.htm — **O**)

| Regra | Detalhe |
|---|---|
| **Retenção de 10%** (art. 6º-A, Lei 9.250) | sobre o **total** pago no mês por uma mesma PJ a uma mesma PF residente, se passar de R$ 50.000 (pagamentos do mês são somados). Dividendo de R$ 60.000 → retém R$ 6.000; de R$ 50.000 → retém 0. Efeitos desde 01/01/2026 (art. 8º) |
| Exterior | 10% (art. 10 §4º, Lei 9.249) |
| **Transição** | lucros apurados até 2025 e **aprovados até 31/12/2025** pelo órgão societário ficam fora da retenção, se pagos nos termos do ato de aprovação (art. 6º-A §3º); também fora do IRPFM se pagos em 2026–2028 conforme o ato (art. 16-A §1º XII). Se o ato não fixa prazo de pagamento: NC. PL 5.473/2025 propõe mudanças (PwC): NC |
| **IRPFM** | ver §4.3 (renda anual > R$ 600.000; fórmula REND/60.000 − 10) |
| Efeito prático para pequeno CNPJ (renda < 600 mil/ano) | retenção mensal de 10% sobre o total quando dividendos > R$ 50 mil de uma mesma PJ; e a redução do IRPF sobre pró-labore |

### 6.4 Separação PF × PJ (recomendação de modelagem)

Conta e categoria separadas, três tipos de saída da PJ para a PF (pró-labore com INSS/IRRF; distribuição de lucros sujeita à retenção acima; reembolso/empréstimo documentado), e alertas quando houver mistura. A parte jurídica (art. 50 CC) ficou **NC**.

---

## 7. REFORMA TRIBUTÁRIA 2026–2027 e efeito no calendário

| Item | Regra | Vigência | Fonte | Conf. |
|---|---|---|---|---|
| LC 227/2026 (13/01/2026) | cria o Comitê Gestor do IBS (CGIBS), processo administrativo, altera LC 214/2025, LC 123 e CTN | 2026 | https://www2.camara.leg.br/legin/fed/leicom/2026/leicomplementar-227-13-janeiro-2026-798657-normaatualizada-pl.pdf | O-ind |
| Teste 2026 | CBS 0,9% e IBS 0,1%, compensáveis com PIS/Cofins | 2026 | https://www.contabeis.com.br/noticias/75079/aliquota-da-cbs-entenda-percentuais-transicao-e-impactos/ | B |
| **CBS 2027** | PIS/Cofins extintos; alíquota de referência **10,5%** fixada pelo Senado em 09/12/2026 (Resolução 61/2026, DOU 11/12/2026); uma fonte fala em "CBS padrão 10,4%" por causa do IBS de teste (NC) | 01/01/2027 | https://www.mattosfilho.com.br/unico/aliquota-cbs-2027-aprovada-senado/ ; https://documentacao.senior.com.br/exigenciaslegais/noticias/federal/2026/2026-12-10-congresso-nacional-reforma-tributaria-senado-fixa-em-105-a-aliquota-de-referencia-da-cbs-novo-tributo-para-2027 | B corroborado |
| IBS 2027–2028 | 0,1% (metade estado, metade município) | 2027–2028 | blogs | B |
| Imposto Seletivo | cobrança prevista a partir de 2027; IPI zerado exceto ZFM | 2027 | https://www.contabeis.com.br/noticias/78568/cgibs-estima-aliquota-de-referencia-de-27-91-para-ibs-e-cbs/ | B/NC |
| Transição IBS/ICMS/ISS | 2029–2032 transição; 2033 vigência plena; saldo credor de ICMS de 31/12/2032 em até 240 parcelas | 2029–2033 | https://www.taxgroup.com.br/intelligence/lc-227-reforma-tributaria/ | B |
| **Simples em 2027** | opção entre recolher IBS/CBS no DAS ou **fora do DAS** (regime regular, com crédito de insumos); janela de 2026: 01/09 a 30/09, prorrogada para 15/10 (adesão) e 30/10 (opção); cancelamento 03/11 a 20/12 (uma fonte); a partir de 2027 a opção se repete em **março e setembro**; datas de prorrogação divergem entre fontes | 2027 | https://agenciagov.ebc.com.br/noticias/202609/receita-federal-alerta-comeca-hoje-o-prazo-para-opcao-pelo-simples-nacional-e-para-a-escolha-do-modelo-de-recolhimento-do-ibs-e-da-cbs-em-2027-1 ; https://online.crcsp.org.br/portal/noticias/noticia.asp?c=11360 | O-ind; datas NC |
| Notas fiscais com IBS/CBS | Ato Conjunto RFB/CGIBS nº 4, de 30/07/2026: informação do IBS/CBS na NF-e em fases (08/2026 a 01/2027) | 2026–2027 | https://www.taxgroup.com.br/?p=23693 | B/NC (fases) |
| CNPJ obrigatório na CBS | adiado para 2027 | 2027 | https://mais.opovo.com.br/jornal/economia/2026/07/23/reforma-tributaria-governo-adia-obrigatoriedade-de-cnpj-na-cbs-para-2027.html | B |
| **Split payment; dia e periodicidade de vencimento da CBS** | nenhuma fonte encontrada | — | — | **NC** |
| Dividendos/IRPF | Lei 15.270/2025 (ver §4.3 e §6.3) | desde 2026 | Planalto | O |

**O que muda no calendário em 2027:** (a) PIS/Cofins dão lugar à CBS (vencimento a confirmar); (b) janelas de opção do Simples em março e setembro; (c) NF-e/NFS-e com campos IBS/CBS; (d) IRPF anual 2027 já com a redução da Lei 15.270 e o IRPFM; (e) INSS/mínimo reajustados em janeiro (portaria ainda por publicar).

---

## 8. Tabela comparativa: sentido do ajuste de vencimento por tributo

| Tributo/encargo | Vencimento padrão | Sem expediente bancário | Exemplo 2027 |
|---|---|---|---|
| INSS contribuinte individual (GPS) | dia 15 | dia útil **seguinte** | 15/05 sáb → 17/05 |
| INSS/DARF da empresa | dia 20 | dia útil **anterior** | 20/02 sáb → 19/02 |
| FGTS (Digital) | dia 20 | dia útil **anterior** | 20/02 → 19/02 |
| DAS Simples/MEI | dia 20 | dia útil **seguinte** | 20/02 → 22/02 |
| Carnê-leão, GCAP, renda variável | último dia útil do mês seguinte | já é dia útil | out/2027 → 29/10 |
| IRPJ/CSLL (Presumido) | último dia útil do mês seguinte ao trimestre | já é dia útil | — |
| Salário | 5º dia útil (sábado conta) | — | jan/2027 → 07/01 |

---

## 9. Riscos

1. **Muito do que importa para 2027 ainda não é norma**: prazos do IRPF 2027, INSS 2027, ITR 2027, cronograma de precatórios CJF 2027, portaria de pontos facultativos, calendário FEBRABAN. Dados dessa natureza precisam ser **parâmetros editáveis com fonte, data e rótulo "estimativa"**.
2. **Fontes secundárias**: salário mínimo 2027 (número do decreto de uma só fonte), DAS-MEI 2027, IPVA-SP e vários prazos vêm de imprensa. O motor deve ter teste de regressão contra os exemplos oficiais (574,29 / 179,75 / 394,54; Price 945,60; INSS máx. 988,09) e conferência na Agenda Tributária.
3. **Leitura por resumo**: a ferramenta de leitura devolveu resumos e truncou páginas grandes do Planalto (CLT, Lei 8.212, Lei 9.430 art. 61). Antes de implementar fórmula de lei, confirmar o texto literal (ou usar o "MCP de Lei").
4. **Divergências abertas**: último lote da restituição 2026 (28/08 × 31/08), base legal da Sexta-feira Santa como feriado nacional, soma × composição da Selic nos juros de mora, data de saída do dia 7 do FGTS.
5. **Risco jurídico/judicial**: IOF em discussão no STF; SPVAT sem vigência clara; MP 1303 caducou, mas pode voltar como projeto.
6. **Risco de dado vencido**: abono PIS/Pasep 2026 vence 30/12/2026.
7. **Regras locais** (IPVA, IPTU, alvará, RPV estadual/municipal) variam por ente; exigem tabela por UF/município preenchida pelo dono.

---

## 10. Recomendação para os motores

1. **Motor de datas**: tabela de feriados com tipo (`nacional`, `bancario`, `facultativo_federal`) e **estratégia por tributo** (`anterior` / `posterior` / `ultimo_dia_util_mes_seguinte`); feriados móveis por Páscoa (Meeus/Gauss, teste: Páscoa 2027 = 28/03); `sabado_conta` parametrizado para prazo trabalhista.
2. **Motor de valores**: tabelas versionadas por vigência (IRRF 2026, INSS 2026, SM 2027, IOF, redutores da Lei 15.270); índices via API SGS com cache e teste contra a API; fatores compostos, exceto soma onde a norma pede.
3. **Testes âncora**: FGTS 02/2027 → 19/02; DAS 02/2027 → 22/02; INSS CI 05/2027 → 17/05; salário jan/2027 → 07/01; carnê-leão 10/2027 → 29/10; cotas de IRPF de R$ 350 → máx. 7; Price 945,60; SAC juros totais 1.300,00; IOF 197,90; IRRF bruto 6.000 → 394,54; dividendos 60.000 → retém 6.000.
4. **Precatório/RPV**: sempre devolver **intervalo + confiança + premissas**; nunca data única.
5. **Reforma tributária**: manter CBS/IBS como módulo desligado até haver vencimento oficial; no Simples, guardar a opção semestral.
6. **Fonte da verdade da lei**: usar o "MCP de Lei" para textos literais antes de codificar cada regra marcada **NC** ou **O-ind**.

---

## 11. Perguntas em aberto para o dono

1. O CNPJ é **MEI, Simples ou Presumido**? (muda o conjunto de obrigações; ver §6)
2. O CNPJ tem **empregados ou paga pró-labore** (eSocial/DCTFWeb/FGTS)?
3. **Dividendos/lucros**: o dono retira lucros mensais acima de R$ 50 mil? Existe ata de **lucros apurados até 2025 e aprovados até 31/12/2025**?
4. Renda anual esperada do dono (a partir de R$ 600 mil entra o IRPFM)?
5. **UF e município** para IPVA/IPTU/alvará e para o limite de RPV estadual/municipal.
6. Quais **ações judiciais/precatórios/RPV**: ente devedor (União, estado, município), data de expedição, valor, preferências (idoso/doente/PCD, alimentar)? Há cessão de crédito?
7. O dono é **optante do saque-aniversário do FGTS**? Tem abono PIS/Pasep a sacar até 30/12/2026?
8. Quer que o app trate prazos trabalhistas com `sábado conta` (padrão) ou apenas seg–sex?
9. Qual a política para **estimativas** de 2027 (mostrar com selo "estimativa" ou só após publicação oficial)?

---

## 12. Lista consolidada do que NÃO foi confirmado

Portaria MGI de pontos facultativos 2027 · calendário FEBRABAN 2027 · base legal da Sexta-feira Santa como nacional · texto literal da CLT art. 459 §1º e Lei 8.212 art. 30 I–II · antecipação do 13º/férias quando a data cai em dia não útil · valor mínimo de R$ 10 do carnê-leão · calendário e prazos do IRPF 2027 e do ITR 2027 · IPVA-SP em fonte oficial e qualquer IPTU · Selic acumulada mensal (SGS 4390), CDI e consistência da série 432 · art. 61 da Lei 9.430 em texto oficial e soma × composição da Selic · tabela de acréscimos legais RFB de dez/2026 · anexo do IOF de resgate < 30 dias · mérito do IOF no STF · texto da Res. CMN 4.881 e itens do CET · alíquotas de FII/ETF e IRRF do day trade · teto INSS 2027 e número do decreto do SM 2027 em fonte oficial · DAS-MEI 2027 e CBS/IBS no DAS-MEI · DASN-SIMEI, DEFIS, Fator R, sublimite, ECD/ECF 2027, DCTFWeb dia 15/20, certificado digital, alvarás, art. 50 CC · tratamento de lucros 2025 sem prazo no ato · cronograma de precatórios/RPV 2027, data-base 1º de julho, texto da Res. CJF 983/2026, EC 114, superpreferência, cessão de crédito, prazo de 2 meses da RPV, fórmula RRA · lotes da restituição 2027 e fórmula de correção · prazo, INSS e IR de acordo trabalhista · FGTS não sacado, SPVAT 2026, restituição de taxas/ressarcimento de seguro · datas do abono 2026 de abr/jun/ago/out/dez · vencimento da CBS, split payment, fases das notas fiscais, datas de prorrogação do Simples (IBS/CBS) · EFD-Reinf 2027 (detalhes).
