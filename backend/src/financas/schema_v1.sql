-- Esquema v1. Dinheiro em CENTAVOS (INTEGER). Datas em ISO (TEXT, AAAA-MM-DD).
CREATE TABLE entidade (
  id INTEGER PRIMARY KEY,
  tipo TEXT NOT NULL CHECK (tipo IN ('pf','pj')),
  nome TEXT NOT NULL,
  regime TEXT            -- PJ: mei|simples|presumido|real (pergunta P17; pode ficar nulo)
);

CREATE TABLE conta (
  id INTEGER PRIMARY KEY,
  entidade_id INTEGER NOT NULL REFERENCES entidade(id),
  nome TEXT NOT NULL,
  tipo TEXT NOT NULL DEFAULT 'corrente' CHECK (tipo IN ('corrente','cartao','poupanca','investimento')),
  ident_externa TEXT,                       -- ex.: banco/agência/conta do OFX, só para casar arquivos
  saldo_inicial INTEGER NOT NULL DEFAULT 0, -- saldo ANTES da primeira transação importada
  saldo_inicial_data TEXT,
  ativa INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE categoria (
  id INTEGER PRIMARY KEY,
  nome TEXT NOT NULL UNIQUE,
  tipo TEXT NOT NULL DEFAULT 'variavel' CHECK (tipo IN ('fixa','variavel','receita','transferencia','imposto'))
);

CREATE TABLE lote_importacao (
  id INTEGER PRIMARY KEY,
  conta_id INTEGER NOT NULL REFERENCES conta(id),
  origem TEXT NOT NULL,                     -- ofx|csv|mcp
  arquivo TEXT,
  periodo_ini TEXT, periodo_fim TEXT,
  linhas INTEGER NOT NULL DEFAULT 0,
  duplicadas INTEGER NOT NULL DEFAULT 0,
  saldo_final_arquivo INTEGER,              -- saldo informado no arquivo (se houver)
  diferenca INTEGER,                        -- esperado - arquivo; 0 = confere
  status TEXT NOT NULL DEFAULT 'preview' CHECK (status IN ('preview','aprovado','desfeito','expirado','divergente')),
  token TEXT UNIQUE,
  token_expira TEXT,
  estado_hash TEXT,
  backup_path TEXT,
  criado_em TEXT NOT NULL,
  aprovado_em TEXT
);

CREATE TABLE lote_linha (
  id INTEGER PRIMARY KEY,
  lote_id INTEGER NOT NULL REFERENCES lote_importacao(id) ON DELETE CASCADE,
  data TEXT NOT NULL,
  valor INTEGER NOT NULL,
  descricao TEXT NOT NULL,
  descricao_norm TEXT NOT NULL,
  fitid TEXT,
  hash TEXT NOT NULL,
  duplicada INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE transacao (
  id INTEGER PRIMARY KEY,
  conta_id INTEGER NOT NULL REFERENCES conta(id),
  data TEXT NOT NULL,
  valor INTEGER NOT NULL,                   -- positivo = entrada, negativo = saída
  descricao TEXT NOT NULL,
  descricao_norm TEXT NOT NULL,
  fitid TEXT,
  hash TEXT NOT NULL UNIQUE,                -- chave de idempotência
  categoria_id INTEGER REFERENCES categoria(id),
  lote_id INTEGER REFERENCES lote_importacao(id),
  transferencia_propria INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_transacao_conta_data ON transacao(conta_id, data);

CREATE TABLE regra (
  id INTEGER PRIMARY KEY,
  codigo TEXT NOT NULL,
  versao INTEGER NOT NULL DEFAULT 1,
  titulo TEXT NOT NULL,
  tipo TEXT NOT NULL,                       -- dia_fixo|nesimo_dia_util|ultimo_dia_util
  parametros TEXT NOT NULL,                 -- JSON: dia, n, tipo_dia_util, ajuste
  vigencia_inicio TEXT NOT NULL,
  vigencia_fim TEXT,
  aplica_se_a TEXT,                         -- pf|mei|simples|presumido|...
  fonte TEXT,                               -- URL/ato (citação)
  fonte_trecho TEXT,                        -- trecho curto capturado
  fonte_hash TEXT,
  fonte_capturada_em TEXT,
  status TEXT NOT NULL DEFAULT 'rascunho' CHECK (status IN ('rascunho','conferida','validada_contador')),
  UNIQUE (codigo, versao)
);

CREATE TABLE recorrencia (
  id INTEGER PRIMARY KEY,
  entidade_id INTEGER NOT NULL REFERENCES entidade(id),
  titulo TEXT NOT NULL,
  direcao TEXT NOT NULL CHECK (direcao IN ('pagar','receber')),
  valor INTEGER,                            -- nulo = valor a definir
  regra_codigo TEXT NOT NULL,
  inicio TEXT NOT NULL,
  fim TEXT,
  incerteza TEXT NOT NULL DEFAULT 'prevista_por_norma' CHECK (incerteza IN ('prevista_por_norma','estimada','confirmada_por_documento')),
  ativa INTEGER NOT NULL DEFAULT 1,
  categoria_id INTEGER REFERENCES categoria(id),
  observacao TEXT
);

CREATE TABLE evento_esperado (
  id INTEGER PRIMARY KEY,
  entidade_id INTEGER NOT NULL REFERENCES entidade(id),
  titulo TEXT NOT NULL,
  direcao TEXT NOT NULL CHECK (direcao IN ('pagar','receber')),
  data_prevista TEXT NOT NULL,
  data_min TEXT, data_max TEXT,             -- faixa (precatório/RPV etc.)
  valor INTEGER,                            -- nulo = a definir
  valor_min INTEGER, valor_max INTEGER,
  status TEXT NOT NULL DEFAULT 'prevista' CHECK (status IN ('prevista','confirmada','baixada','pulada')),
  incerteza TEXT NOT NULL DEFAULT 'prevista_por_norma',
  recorrencia_id INTEGER REFERENCES recorrencia(id),
  competencia TEXT,                         -- AAAA-MM da recorrência (idempotência)
  regra_codigo TEXT, regra_versao INTEGER,
  origem TEXT NOT NULL DEFAULT 'sistema',   -- sistema|manual|plano|ia
  plano_id INTEGER, acao_id INTEGER,
  transacao_id INTEGER REFERENCES transacao(id),
  fonte TEXT,
  UNIQUE (recorrencia_id, competencia)
);
CREATE INDEX ix_evento_data ON evento_esperado(data_prevista);

CREATE TABLE plano (
  id INTEGER PRIMARY KEY,
  entidade_id INTEGER REFERENCES entidade(id),
  nome TEXT NOT NULL,
  objetivo TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'proposta' CHECK (status IN ('proposta','aprovado','em_acompanhamento','concluido','cancelado')),
  versao INTEGER NOT NULL DEFAULT 1,
  premissas TEXT,
  criado_em TEXT NOT NULL
);

CREATE TABLE acao_planejada (
  id INTEGER PRIMARY KEY,
  plano_id INTEGER NOT NULL REFERENCES plano(id) ON DELETE CASCADE,
  tipo TEXT NOT NULL,                       -- economizar|guardar|comprar|gastar|pagar|receber|revisar
  descricao TEXT NOT NULL,
  data TEXT NOT NULL,
  data_fim TEXT,                            -- janela (teto de período)
  valor INTEGER,
  economia_esperada INTEGER,
  motivo TEXT,
  ativa INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'planejada' CHECK (status IN ('planejada','cumprida','desviada'))
);

CREATE TABLE proposta (
  id INTEGER PRIMARY KEY,
  tipo TEXT NOT NULL,                       -- categoria|evento|recorrencia|plano|regra|importacao
  payload TEXT NOT NULL,                    -- JSON
  resumo TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pendente' CHECK (status IN ('pendente','aprovada','rejeitada')),
  criado_por TEXT NOT NULL DEFAULT 'ia',
  criado_em TEXT NOT NULL,
  decidido_em TEXT
);

CREATE TABLE feriado_extra (
  data TEXT PRIMARY KEY,
  nome TEXT NOT NULL,
  escopo TEXT NOT NULL DEFAULT 'local'
);

CREATE TABLE config (
  chave TEXT PRIMARY KEY,
  valor TEXT NOT NULL
);

-- Auditoria só-acrescenta. NUNCA grava valores, descrições ou números de conta.
CREATE TABLE auditoria (
  id INTEGER PRIMARY KEY,
  ts TEXT NOT NULL,
  ator TEXT NOT NULL,
  acao TEXT NOT NULL,
  detalhe TEXT
);
CREATE TRIGGER auditoria_sem_update BEFORE UPDATE ON auditoria BEGIN SELECT RAISE(ABORT, 'auditoria é somente-acrescenta'); END;
CREATE TRIGGER auditoria_sem_delete BEFORE DELETE ON auditoria BEGIN SELECT RAISE(ABORT, 'auditoria é somente-acrescenta'); END;
