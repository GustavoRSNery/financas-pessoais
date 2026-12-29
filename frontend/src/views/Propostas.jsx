import React, { useEffect, useState } from "react";
import { api, fmt } from "../api.js";

export default function Propostas({ atualizaPend }) {
  const [lista, setLista] = useState([]);
  const [msg, setMsg] = useState(null);
  const carrega = () => api.propostas().then((l) => { setLista(l); atualizaPend(); });
  useEffect(() => { carrega(); }, []);
  const decidir = async (fn, id, ...a) => {
    try { await fn(id, ...a); setMsg(null); carrega(); } catch (e) { setMsg(e.message); }
  };
  return (
    <>
      <h3 className="titulo">Propostas da IA · nada vale sem a sua aprovação</h3>
      {msg && <div className="alert r">{msg}</div>}
      {lista.length === 0 && <div className="panel"><p className="mut">Nenhuma proposta pendente. Peça um plano à sua IA (ela usa o MCP) e a proposta aparece aqui.</p></div>}
      {lista.map((p) => {
        const pl = JSON.parse(p.payload);
        const g = pl.guardiao;
        return (
          <div className="panel" key={p.id}>
            <h4>{p.tipo === "plano" ? "🎯" : "📝"} {p.resumo} <span className="tag est">{p.tipo}</span>
              {g && <span className={`tag ${g.ok ? "ok" : "out"}`}>{g.ok ? "guardião: cabe no caixa" : "guardião reprovou"}</span>}</h4>
            {pl.objetivo && <p><b>Objetivo:</b> {pl.objetivo}</p>}
            {g && !g.ok && <div className="alert r">Reprovado: {g.motivo_reprovacao}. Primeira violação: {g.violacoes?.[0]?.data} (saldo {fmt(g.violacoes?.[0]?.saldo)}).</div>}
            {g?.avisos?.map((a) => <div className="alert y" key={a}>⚠️ {a}</div>)}
            {pl.acoes && (
              <table>
                <thead><tr><th>Data</th><th>Tipo</th><th>Ação</th><th>Valor</th><th>Por quê</th></tr></thead>
                <tbody>{pl.acoes.map((a, i) => <tr key={i}><td>{a.data}</td><td>{a.tipo}</td><td>{a.descricao}</td><td>{a.valor != null ? fmt(a.valor) : "—"}</td><td className="mut">{a.motivo}</td></tr>)}</tbody>
              </table>
            )}
            <div className="linha" style={{ marginTop: 10 }}>
              <button className="btn ok" onClick={() => decidir(api.aprovar, p.id)}>Aprovar</button>
              <button className="btn no" onClick={() => decidir(api.rejeitar, p.id)}>Rejeitar</button>
              {g && !g.ok && <button className="btn" onClick={() => window.confirm("O guardião reprovou este plano. Aprovar mesmo assim?") && decidir(api.aprovar, p.id, true)}>Aprovar mesmo assim</button>}
            </div>
          </div>
        );
      })}
    </>
  );
}
