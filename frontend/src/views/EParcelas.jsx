import React, { useEffect, useState } from "react";
import { api, fmt, dm, paraCentavos } from "../api.js";
import { idsDe, rotulo } from "./util.jsx";

const MODELOS = [
  { k: "gasto_diario", t: "Gastar por dia" },
  { k: "mensal", t: "Valor todo mês" },
  { k: "avulso", t: "Valor avulso" },
];

export function EQue({ hoje, entidades, ent }) {
  const alvo = idsDe(entidades, ent)[0];
  const [lista, setLista] = useState([]);
  const [tipo, setTipo] = useState("gasto_diario");
  const [v, setV] = useState("");
  const [dia, setDia] = useState("10");
  const [dataAv, setDataAv] = useState(hoje);
  const [sinal, setSinal] = useState("-");
  const [res, setRes] = useState(null);
  const [erro, setErro] = useState(null);

  const add = () => {
    const cent = paraCentavos(v) * (tipo === "gasto_diario" ? 1 : sinal === "-" ? -1 : 1);
    if (!cent) return;
    const m = tipo === "gasto_diario" ? { tipo, delta: cent } : tipo === "mensal" ? { tipo, dia: Number(dia), valor: cent, meses: 12 } : { tipo, data: dataAv, valor: cent };
    setLista([...lista, m]); setV("");
  };
  useEffect(() => {
    if (!lista.length) { setRes(null); return; }
    api.cenario({ entidade: alvo, inicio: hoje, dias: 120, mudancas: lista }).then((r) => { setRes(r); setErro(null); }).catch((e) => setErro(e.message));
  }, [lista, alvo, hoje]);

  const txt = (m) => m.tipo === "gasto_diario" ? `Gastar ${fmt(m.delta)} a mais por dia` : m.tipo === "mensal" ? `${m.valor < 0 ? "Pagar" : "Receber"} ${fmt(Math.abs(m.valor))} todo dia ${m.dia}` : `${m.valor < 0 ? "Gasto" : "Entrada"} de ${fmt(Math.abs(m.valor))} em ${dm(m.data)}`;
  return (
    <>
      <h3 className="titulo">E se? · simule sem gravar nada ({rotulo(entidades, alvo)})</h3>
      <div className="panel">
        <div className="linha">
          <select value={tipo} onChange={(e) => setTipo(e.target.value)}>{MODELOS.map((m) => <option key={m.k} value={m.k}>{m.t}</option>)}</select>
          {tipo !== "gasto_diario" && <select value={sinal} onChange={(e) => setSinal(e.target.value)}><option value="-">sai (−)</option><option value="+">entra (+)</option></select>}
          <input placeholder="valor em R$" value={v} onChange={(e) => setV(e.target.value)} />
          {tipo === "mensal" && <input style={{ width: 70 }} type="number" min="1" max="28" value={dia} onChange={(e) => setDia(e.target.value)} title="dia do mês" />}
          {tipo === "avulso" && <input type="date" value={dataAv} onChange={(e) => setDataAv(e.target.value)} />}
          <button className="btn ok" onClick={add}>Adicionar</button>
          {lista.length > 0 && <button className="btn no" onClick={() => setLista([])}>Limpar</button>}
        </div>
        {lista.map((m, i) => <div className="alert y" key={i}>➕ {txt(m)}</div>)}
        {erro && <div className="alert r">{erro}</div>}
      </div>
      {res && (
        <div className="panel">
          <h4>Resultado em 120 dias <span className="tag est">estimativa</span></h4>
          <div className="res">
            <div>Saldo final<b>{fmt(res.saldo_final_antes)} → <span className={res.saldo_final_depois < res.saldo_final_antes ? "down" : "up"}>{fmt(res.saldo_final_depois)}</span></b></div>
            <div>Dias no vermelho<b>{res.dias_vermelho_antes} → <span className={res.dias_vermelho_depois > res.dias_vermelho_antes ? "down" : "up"}>{res.dias_vermelho_depois}</span></b></div>
            <div>Pior trecho{res.dias_criticos_depois[0] ? <b className="down">{dm(res.dias_criticos_depois[0].inicio)} · {fmt(res.dias_criticos_depois[0].pior)}</b> : <b className="up">nenhum</b>}</div>
          </div>
        </div>
      )}
    </>
  );
}

export function Cartao({ hoje, entidades, ent }) {
  const [cartoes, setCartoes] = useState([]);
  const [sim, setSim] = useState(null);
  const [val, setVal] = useState("");
  const [par, setPar] = useState("6");
  const carrega = () => api.cartoes(hoje).then(setCartoes);
  useEffect(() => { carrega(); }, [hoje]);
  const simular = (id) => api.simularCompra(id, hoje, paraCentavos(val), Number(par)).then((r) => setSim({ id, r }));
  const vis = cartoes.filter((c) => ent === "tudo" || String(c.entidade_id) === ent);
  return (
    <>
      <h3 className="titulo">Cartão e parcelas · quanto já está comprometido</h3>
      {vis.length === 0 && <div className="panel"><p className="mut">Nenhum cartão cadastrado. Peça à sua IA (MCP) ou cadastre pela API.</p></div>}
      {vis.map((c) => (
        <div className="panel" key={c.id}>
          <h4>💳 {c.nome} <span className="tag">fecha dia {c.dia_fechamento} · vence dia {c.dia_vencimento}</span></h4>
          <table><thead><tr><th>Fatura (mês do vencimento)</th><th>Parcelas já lançadas</th></tr></thead>
            <tbody>{c.faturas.map((f) => <tr key={f.mes}><td>{f.mes}</td><td>{fmt(f.valor)}</td></tr>)}{c.faturas.length === 0 && <tr><td colSpan="2" className="mut">Sem parcelas futuras.</td></tr>}</tbody></table>
          <div className="linha"><b>Simular compra parcelada:</b>
            <input placeholder="valor em R$" value={val} onChange={(e) => setVal(e.target.value)} />
            <input style={{ width: 60 }} type="number" min="1" max="60" value={par} onChange={(e) => setPar(e.target.value)} /> x
            <button className="btn ok" onClick={() => simular(c.id)}>Ver impacto</button></div>
          {sim?.id === c.id && <div className="res">{sim.r.map((p) => <div key={p.fatura}>Fatura {p.fatura}<b>{fmt(p.valor)}</b>vence {dm(p.vencimento)}</div>)}</div>}
        </div>
      ))}
    </>
  );
}
export default { EQue, Cartao };
