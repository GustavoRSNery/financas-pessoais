-- v3: regras de categorização, parâmetros fiscais versionados, cache de leis, Open Finance, direitos.
CREATE TABLE regra_categoria (
  id INTEGER PRIMARY KEY,
  padrao TEXT NOT NULL,                     -- texto (sem acento, maiúsculo) ou regex
  modo TEXT NOT NULL DEFAULT 'contem' CHECK (modo IN ('contem','regex')),
  categoria_id INTEGER NOT NULL REFERENCES categoria(id),
  entidade_id INTEGER REFERENCES entidade(id),   -- nulo = todas
  sinal TEXT CHECK (sinal IN ('entrada','saida')),
  prioridade INTEGER NOT NULL DEFAULT 100,
  ativa INTEGER NOT NULL DEFAULT 1,
  origem TEXT NOT NULL DEFAULT 'dono'       -- dono|ia (aprovada)
);
CREATE TABLE parametro_fiscal (
  id INTEGER PRIMARY KEY,
  chave TEXT NOT NULL,                      -- ex.: cbs_aliquota_referencia, teto_inss
  valor TEXT NOT NULL,
  vigencia_inicio TEXT NOT NULL,
  vigencia_fim TEXT,
  fonte TEXT,
  estimativa INTEGER NOT NULL DEFAULT 1,    -- 1 = ainda não é norma/confirmado
  atualizado_em TEXT NOT NULL,
  UNIQUE (chave, vigencia_inicio)
);
CREATE TABLE lei_cache (
  id INTEGER PRIMARY KEY,
  referencia TEXT NOT NULL,                 -- ex.: 'LC 123/2006 art. 18'
  dispositivo TEXT,
  texto TEXT NOT NULL,
  url TEXT NOT NULL,
  capturado_em TEXT NOT NULL,
  hash TEXT NOT NULL,
  UNIQUE (referencia, hash)
);
CREATE TABLE conexao_of (
  id INTEGER PRIMARY KEY,
  provedor TEXT NOT NULL DEFAULT 'pluggy',
  item_id TEXT NOT NULL,                    -- identificador da conexão no provedor (não é credencial)
  conta_externa TEXT NOT NULL,              -- id da conta no provedor
  conta_id INTEGER NOT NULL REFERENCES conta(id),
  ultima_sync TEXT,
  UNIQUE (provedor, conta_externa)
);
