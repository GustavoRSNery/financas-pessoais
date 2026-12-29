-- v2: cartão e parcelas, registro de previsões da IA (placar) e alertas já emitidos.
CREATE TABLE cartao (
  id INTEGER PRIMARY KEY,
  entidade_id INTEGER NOT NULL REFERENCES entidade(id),
  nome TEXT NOT NULL,
  conta_id INTEGER REFERENCES conta(id),    -- conta tipo 'cartao' (lançamentos importados), opcional
  dia_fechamento INTEGER NOT NULL CHECK (dia_fechamento BETWEEN 1 AND 28),
  dia_vencimento INTEGER NOT NULL CHECK (dia_vencimento BETWEEN 1 AND 28),
  limite INTEGER,
  ativo INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE compra_parcelada (
  id INTEGER PRIMARY KEY,
  cartao_id INTEGER NOT NULL REFERENCES cartao(id),
  descricao TEXT NOT NULL,
  data_compra TEXT NOT NULL,
  valor_total INTEGER NOT NULL CHECK (valor_total > 0),
  parcelas INTEGER NOT NULL CHECK (parcelas BETWEEN 1 AND 60),
  criado_em TEXT NOT NULL
);
CREATE TABLE previsao_registro (
  id INTEGER PRIMARY KEY,
  escopo TEXT NOT NULL,                     -- ex.: 'despesa_mensal:1' (métrica:entidade)
  mes TEXT NOT NULL,                        -- AAAA-MM previsto
  valor INTEGER NOT NULL,                   -- centavos
  origem TEXT NOT NULL,                     -- 'ia' ou nome do baseline
  criado_em TEXT NOT NULL,
  UNIQUE (escopo, mes, origem)
);
CREATE TABLE alerta_emitido (
  id INTEGER PRIMARY KEY,
  chave TEXT NOT NULL UNIQUE,               -- evita repetir o mesmo alerta
  canal TEXT NOT NULL,
  criado_em TEXT NOT NULL
);
