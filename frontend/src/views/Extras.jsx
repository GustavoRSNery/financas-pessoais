import React, { useEffect, useState } from "react";
import { api, fmt, dm, iso, dt, somarDias, paraCentavos } from "../api.js";
import { idsDe, rotulo, Estimativa } from "./util.jsx";

const Barra = ({ pct, cor = "#0f766e" }) => <div style={{ background: "#e2e8f0", borderRadius: 4, height: 8, width: 120, display: "inline-block" }}><div style={{ width: `${Math.min(pct, 100)}%`, height: 8, borderRadius: 4, background: cor }} /></div>;

export function Analise({ hoje, entidades, ent }) {
  const alvo = idsDe(entidades, ent)[0];
  const [d, setD] = useState(null);
  const [cats, setCats] = useState([]);
  const [padrao, setPadrao] = useState("");
  const [cat, setCat] = useState("");
  const [msg, setMsg] = useState(null);
  const ate = hoje, de = somarDias(hoje, -180);
  const carrega = () => api.analise(alvo, de, ate).then(setD);
  useEffect(() => { carrega(); api.categorias().then((c) => { setCats(c); if (c[0]) setCat(c[0].nome); }); }, [alvo, hoje]);
  if (!d) return <p>Calculando…</p>;
  const criar = async () => { try { const r = await api.novaRegraCat({ padrao, categoria: cat, entidade: alvo }); setMsg({ t: "g", m: `Regra criada; ${r.aplicadas} lançamento(s) categorizado(s).` }); setPadrao(""); carrega(); } catch (e) { setMsg({ t: "r", m: e.message }); } };
  return (
    <>
      <h3 className="titulo">Análise · últimos 180 dias · {rotulo(entidades, alvo)}</h3>
      <div className="kpis">
        <div className="kpi"><small>Recebido</small><b className="up">{fmt(d.recebimentos.total)}</b></div>
        <div className="kpi"><small>Gasto</small><b className="down">{fmt(d.gastos.total)}</b></div>
        <div className="kpi"><small>Sem categoria</small><b className={d.sem_categoria ? "down" : "up"}>{d.sem_categoria}</b><em>lançamentos</em></div>
      </div>
      <div className="two">
        <div className="panel"><h4>Gasto por categoria</h4>
          <table><tbody>{d.gastos.categorias.map((c) => <tr key={c.categoria}><td>{c.categoria}</td><td>{fmt(c.total)}</td><td><Barra pct={c.pct} /> {c.pct}%</td></tr>)}</tbody></table></div>
        <div className="panel"><h4>Mês a mês</h4>
          <table><thead><tr><th>Mês</th><th>Entrou</th><th>Saiu</th><th>Poupança</th></tr></thead>
            <tbody>{d.mensal.map((m) => <tr key={m.mes}><td>{m.mes}</td><td>{fmt(m.entradas)}</td><td>{fmt(m.saidas)}</td><td className={m.saldo >= 0 ? "up" : "down"}>{m.poupanca_pct == null ? "—" : `${m.poupanca_pct}%`}</td></tr>)}</tbody></table></div>
      </div>
      <div className="two">
        <div className="panel"><h4>Maiores gastos (por estabelecimento)</h4>
          <table><tbody>{d.top.map((t) => <tr key={t.estabelecimento}><td>{t.estabelecimento}</td><td>{fmt(t.total)}</td><td className="mut">{t.ocorrencias}x</td></tr>)}</tbody></table></div>
        <div className="panel"><h4>🔁 Recorrências detectadas <span className="tag est">sugestão</span></h4>
          {d.recorrencias.length === 0 && <p className="mut">Nenhuma.</p>}
          {d.recorrencias.map((r) => <div className="it" key={r.estabelecimento}><div className="n">{r.estabelecimento}<small>dia ~{r.dia_tipico} · {r.ocorrencias} ocorrências</small></div><div className="v">{fmt(r.valor_medio)}</div></div>)}
          <h4 style={{ marginTop: 10 }}>⚠️ Valores fora do padrão <span className="tag est">sinal</span></h4>
          {d.anomalias.length === 0 && <p className="mut">Nenhum.</p>}
          {d.anomalias.map((a) => <div className="alert y" key={a.transacao_id}>{dm(a.data)} · {a.estabelecimento}: {fmt(a.valor)} (habitual ~{fmt(a.media)})</div>)}
        </div>
      </div>
      <div className="panel"><h4>🏷️ Categorização assistida</h4>
        {d.sugestoes.length > 0 && <div className="alert y">{d.sugestoes.length} estabelecimento(s) com categoria sugerida pelo seu histórico. <button className="btn ok" onClick={() => api.aplicarSugestoes().then((r) => { setMsg({ t: "g", m: `${r.aplicadas} categorizado(s).` }); carrega(); })}>Aplicar sugestões</button></div>}
        <div className="linha"><input placeholder="texto contido na descrição (ex.: MERCADO)" value={padrao} onChange={(e) => setPadrao(e.target.value)} style={{ minWidth: 260 }} />
          <select value={cat} onChange={(e) => setCat(e.target.value)}>{cats.map((c) => <option key={c.id}>{c.nome}</option>)}</select>
          <button className="btn ok" disabled={!padrao} onClick={criar}>Criar regra e aplicar</button></div>
        {msg && <div className={`alert ${msg.t}`}>{msg.m}</div>}
      </div>
    </>
  );
}

export function Previsao({ hoje, entidades, ent }) {
  const alvo = idsDe(entidades, ent)[0];
  const [m, setM] = useState(null);
  const [c, setC] = useState(null);
  useEffect(() => { api.modelos(alvo).then(setM); api.cenariosCaixa(alvo, hoje).then(setC); }, [alvo, hoje]);
  const fim = (k) => c?.[k]?.[c[k].length - 1]?.saldo;
  return (
    <>
      <h3 className="titulo">Previsão · {rotulo(entidades, alvo)} <Estimativa /></h3>
      <div className="panel"><h4>Saldo em 180 dias por cenário</h4>
        {c && <div className="res"><div>Otimista<b className="up">{fmt(fim("otimista"))}</b></div><div>Provável<b>{fmt(fim("provavel"))}</b></div><div>Pessimista<b className="down">{fmt(fim("pessimista"))}</b></div></div>}
        <p className="mut">Direitos a receber com faixa de data e valor mudam os cenários; sem eles os três coincidem.</p></div>
      <div className="panel"><h4>Modelos de despesa mensal (backtest)</h4>
        {m && !m.disponivel && <p className="mut">{m.motivo} ({m.meses} mês(es)). Com mais histórico os modelos aparecem aqui.</p>}
        {m?.disponivel && <table><thead><tr><th>Modelo</th><th>Tipo</th><th>Erro médio</th><th>MASE</th><th>Cobertura</th><th>Situação</th></tr></thead>
          <tbody>{m.modelos.map((x) => <tr key={x.modelo}><td>{x.modelo}</td><td>{x.tipo}</td><td>{fmt(Math.round(x.mae))}</td><td>{x.mase == null ? "—" : x.mase.toFixed(2)}</td><td>{Math.round(x.cobertura * 100)}%</td>
            <td>{x.tipo === "baseline" ? <span className="tag">referência</span> : x.ativavel ? <span className="tag ok">passou na porta do baseline</span> : <span className="tag out">não supera o baseline</span>}</td></tr>)}</tbody></table>}
      </div>
      {m?.monte_carlo && <div className="panel"><h4>Monte Carlo do saldo (6 meses) <span className="tag est">ilustrativo</span></h4>
        <table><thead><tr><th>Mês</th><th>Pessimista (10%)</th><th>Mediano</th><th>Otimista (90%)</th><th>Chance de negativo</th></tr></thead>
          <tbody>{m.monte_carlo.meses.map((x) => <tr key={x.mes_a_frente}><td>+{x.mes_a_frente}</td><td>{fmt(x.p10)}</td><td>{fmt(x.p50)}</td><td>{fmt(x.p90)}</td><td className={x.prob_negativo > 0.2 ? "down" : ""}>{Math.round(x.prob_negativo * 100)}%</td></tr>)}</tbody></table>
        <p className="mut">{m.monte_carlo.aviso}</p></div>}
    </>
  );
}

export function Planos() {
  const [l, setL] = useState([]);
  useEffect(() => { api.planos().then(setL); }, []);
  const rot = { economizar: "💰", guardar: "🏦", comprar: "🛒", gastar: "🎯", pagar: "💸", receber: "📥", revisar: "🔎" };
  return (
    <>
      <h3 className="titulo">Planos aprovados · as ações aparecem datadas no calendário</h3>
      {l.length === 0 && <div className="panel"><p className="mut">Nenhum plano aprovado. Peça um plano à sua IA e aprove em "Propostas da IA".</p></div>}
      {l.map((p) => (
        <div className="panel" key={p.id}><h4>{p.nome} <span className="tag ok">{p.status}</span></h4><p>{p.objetivo}</p>
          <table><tbody>{p.acoes.map((a) => <tr key={a.id}><td>{dm(a.data)}{a.data_fim ? ` a ${dm(a.data_fim)}` : ""}</td><td>{rot[a.tipo]} {a.tipo}</td><td>{a.descricao}</td><td>{a.valor != null ? fmt(a.valor) : a.economia_esperada ? `economia ${fmt(a.economia_esperada)}` : ""}</td><td className="mut">{a.motivo}</td></tr>)}</tbody></table></div>
      ))}
    </>
  );
}

export function Direitos({ hoje, entidades, ent }) {
  const alvo = idsDe(entidades, ent)[0];
  const [l, setL] = useState([]);
  const [f, setF] = useState({ titulo: "", dp: hoje, dmin: hoje, dmax: hoje, vp: "", vmin: "", vmax: "" });
  const [erro, setErro] = useState(null);
  const carrega = () => api.direitos().then(setL);
  useEffect(() => { carrega(); }, []);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const salvar = async () => {
    try { await api.novoDireito({ entidade: alvo, titulo: f.titulo, data_provavel: f.dp, data_min: f.dmin, data_max: f.dmax, valor_provavel: paraCentavos(f.vp), valor_min: paraCentavos(f.vmin), valor_max: paraCentavos(f.vmax) }); setErro(null); setF({ ...f, titulo: "" }); carrega(); }
    catch (e) { setErro(e.message); }
  };
  return (
    <>
      <h3 className="titulo">Direitos a receber · sempre em faixa, nunca valor único</h3>
      <div className="panel"><h4>Novo (precatório/RPV, restituição, ação judicial…)</h4>
        <div className="linha"><input placeholder="descrição" value={f.titulo} onChange={set("titulo")} />
          <label>provável <input type="date" value={f.dp} onChange={set("dp")} /></label><label>mais cedo <input type="date" value={f.dmin} onChange={set("dmin")} /></label><label>mais tarde <input type="date" value={f.dmax} onChange={set("dmax")} /></label></div>
        <div className="linha"><input placeholder="valor provável R$" value={f.vp} onChange={set("vp")} /><input placeholder="mínimo R$" value={f.vmin} onChange={set("vmin")} /><input placeholder="máximo R$" value={f.vmax} onChange={set("vmax")} /><button className="btn ok" disabled={!f.titulo} onClick={salvar}>Cadastrar</button></div>
        {erro && <div className="alert r">{erro}</div>}
        <p className="mut">Precatório: requisitório apresentado até 1º/fev (EC 136/2025) entra no orçamento do ano seguinte; depois, no seguinte a este. Confirme data e valor no tribunal.</p></div>
      <div className="panel"><h4>Cadastrados</h4>
        <table><thead><tr><th>Descrição</th><th>Otimista</th><th>Provável</th><th>Pessimista</th></tr></thead>
          <tbody>{l.map((x) => <tr key={x.id}><td>{x.titulo}</td>{["otimista", "provavel", "pessimista"].map((k) => <td key={k}>{dm(x.cenarios[k][0])} · {fmt(x.cenarios[k][1])}</td>)}</tr>)}
            {l.length === 0 && <tr><td colSpan="4" className="mut">Nenhum.</td></tr>}</tbody></table></div>
    </>
  );
}

export function Config({ hoje }) {
  const [c, setC] = useState({});
  const [par, setPar] = useState({ parametros: [], pendentes: [] });
  const [msg, setMsg] = useState(null);
  useEffect(() => { api.config().then(setC); api.parametros(hoje).then(setPar); }, [hoje]);
  const salva = async (k, v) => { try { await api.setConfig(k, v); setC({ ...c, [k]: v }); setMsg({ t: "g", m: "Salvo." }); } catch (e) { setMsg({ t: "r", m: e.message }); } };
  const campo = (k, rot, tipo = "text") => <div className="linha"><label style={{ width: 220 }}>{rot}</label><input type={tipo} defaultValue={c[k] || ""} key={c[k]} onBlur={(e) => e.target.value !== (c[k] || "") && salva(k, e.target.value)} /></div>;
  return (
    <>
      <h3 className="titulo">Configurações</h3>
      {msg && <div className={`alert ${msg.t}`}>{msg.m}</div>}
      <div className="panel"><h4>Privacidade da IA</h4>
        <div className="linha"><label style={{ width: 220 }}>O que a IA enxerga</label>
          <select value={c.nivel_ia || "N1"} onChange={(e) => salva("nivel_ia", e.target.value)}>
            <option value="N0">N0 — só totais por categoria</option><option value="N1">N1 — + estabelecimentos mascarados</option><option value="N2">N2 — linhas completas (descrições reais)</option></select></div></div>
      <div className="panel"><h4>Caixa</h4>{campo("saldo_minimo", "Saldo mínimo (centavos)")}{campo("limiar_caixa_apertado", "Limiar de caixa apertado (centavos)")}</div>
      <div className="panel"><h4>E-mail de alertas <span className="tag off">desligado por padrão</span></h4>
        <div className="linha"><label style={{ width: 220 }}>Enviar alertas por e-mail</label>
          <select value={c.email_ativo || "0"} onChange={(e) => salva("email_ativo", e.target.value)}><option value="0">Não</option><option value="1">Sim</option></select></div>
        {campo("email_destino", "E-mail de destino")}{campo("email_remetente", "Remetente (Gmail)")}
        <p className="mut">A senha de app do Gmail nunca é digitada aqui: guarde no cofre do SO (<span className="mono">keyring.set_password('financas-local','smtp', ...)</span>).</p></div>
      <div className="panel"><h4>Parâmetros fiscais pendentes (2027) <Estimativa /></h4>
        {par.pendentes.length === 0 ? <p className="mut">Nenhum pendente.</p> : <p>{par.pendentes.map((p) => <span className="tag est" key={p}>{p}</span>)}</p>}
        <p className="mut">Parâmetros sem norma publicada ficam vazios até você informar valor e fonte; nada é inventado.</p></div>
      <div className="panel"><h4>Rotina</h4><div className="linha"><button className="btn" onClick={() => api.rotina(hoje).then((r) => setMsg({ t: "g", m: `Rotina executada: ${Object.entries(r).filter(([k]) => k !== "alertas_lista").map(([k, v]) => `${k}=${typeof v === "object" ? (v.erro ? "ERRO" : "ok") : v}`).join(", ")}` }))}>▶ Rodar rotina agora</button></div></div>
    </>
  );
}
export default { Analise, Previsao, Planos, Direitos, Config };
