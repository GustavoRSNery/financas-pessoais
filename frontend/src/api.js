// Cliente da API local. Mesma origem (127.0.0.1): nada sai do computador.
async function chamar(url, opcoes) {
  const r = await fetch(url, opcoes);
  const corpo = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = corpo.detail;
    throw new Error(typeof d === "string" ? d : corpo.erro || r.statusText);
  }
  return corpo;
}

export const api = {
  saude: () => chamar("/api/saude"),
  contas: () => chamar("/api/contas"),
  calendario: (de, ate, entidade) =>
    chamar(`/api/calendario?de=${de}&ate=${ate}${entidade ? `&entidade=${entidade}` : ""}`),
  caixa: (entidade, inicio, dias = 90) => chamar(`/api/caixa?entidade=${entidade}&inicio=${inicio}&dias=${dias}`),
  lotes: () => chamar("/api/lotes"),
  preview: (contaId, arquivo) => {
    const f = new FormData();
    f.append("conta_id", contaId);
    f.append("arquivo", arquivo);
    return chamar("/api/importacao/preview", { method: "POST", body: f });
  },
  confirmar: (token, forcar = false) =>
    chamar("/api/importacao/confirmar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, forcar_divergencia: forcar }),
    }),
  desfazer: (id) => chamar(`/api/importacao/${id}/desfazer`, { method: "POST" }),
  propostas: (status = "pendente") => chamar(`/api/propostas?status=${status}`),
  aprovar: (id, forcar = false) => chamar(`/api/propostas/${id}/aprovar?forcar=${forcar}`, { method: "POST" }),
  rejeitar: (id) => chamar(`/api/propostas/${id}/rejeitar`, { method: "POST" }),
  regras: () => chamar("/api/regras"),
  json: (url, corpo) => chamar(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) }),
  cenario: (corpo) => api.json("/api/cenario", corpo),
  cartoes: (hoje) => chamar(`/api/cartoes?hoje=${hoje}`),
  simularCompra: (id, d, v, n) => chamar(`/api/cartoes/${id}/simular-compra?data_compra=${d}&valor_total=${v}&parcelas=${n}`),
  resumoIR: (ent, ano) => chamar(`/api/contador/resumo?entidade=${ent}&ano=${ano}`),
  alertas: (hoje) => chamar(`/api/alertas?hoje=${hoje}`),
  previsao: (ent, hoje) => chamar(`/api/previsao?entidade=${ent}&hoje=${hoje}`),
  analise: (ent, de, ate) => chamar(`/api/analise?entidade=${ent}&de=${de}&ate=${ate}`),
  categorias: () => chamar("/api/categorias"),
  novaRegraCat: (c) => api.json("/api/categorizacao/regras", c),
  aplicarSugestoes: () => chamar("/api/categorizacao/aplicar-sugestoes", { method: "POST" }),
  modelos: (ent) => chamar(`/api/previsao/modelos?entidade=${ent}`),
  cenariosCaixa: (ent, ini, dias = 180) => chamar(`/api/caixa/cenarios?entidade=${ent}&inicio=${ini}&dias=${dias}`),
  direitos: () => chamar("/api/direitos"),
  novoDireito: (d) => api.json("/api/direitos", d),
  planos: () => chamar("/api/planos"),
  config: () => chamar("/api/config"),
  setConfig: (chave, valor) => api.json("/api/config", { chave, valor }),
  parametros: (hoje) => chamar(`/api/parametros?hoje=${hoje}`),
  rotina: (hoje) => chamar(`/api/rotina?hoje=${hoje}`, { method: "POST" }),
  backup: () => chamar("/api/backup", { method: "POST" }),
};

// ---- utilidades (dinheiro em centavos; nunca float no backend, aqui só para exibir)
const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
export const fmt = (centavos) => (centavos == null ? "a definir" : brl.format(centavos / 100));
export const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
export const dt = (s) => new Date(`${s}T12:00:00`);
export const dm = (s) => dt(s).toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });
export const somarDias = (s, n) => { const d = dt(s); d.setDate(d.getDate() + n); return iso(d); };

// reais ("1.234,56" ou "1234.56") -> centavos inteiros
export const paraCentavos = (txt) => {
  const n = String(txt).trim().replace(/\./g, "").replace(",", ".");
  const v = Math.round(parseFloat(n) * 100);
  return Number.isFinite(v) ? v : 0;
};
