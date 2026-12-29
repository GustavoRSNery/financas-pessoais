import React, { useEffect, useMemo, useState } from "react";
import { api, fmt, iso, dt } from "../api.js";
import { useCaixa, idsDe, rotulo } from "./util.jsx";

const MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];

export default function Calendario({ hoje, entidades, ent }) {
  const h = dt(hoje);
  const [ano, setAno] = useState(h.getFullYear());
  const [mes, setMes] = useState(h.getMonth());
  const [dados, setDados] = useState({ eventos: [], feriados: [] });
  const [sel, setSel] = useState(null);
  const de = iso(new Date(ano, mes, 1)), ate = iso(new Date(ano, mes + 1, 0));
  const caixa = useCaixa(entidades, ent, hoje, 365);

  useEffect(() => {
    Promise.all(idsDe(entidades, ent).map((id) => api.calendario(de, ate, id))).then((r) => {
      setDados({ eventos: r.flatMap((x) => x.eventos), feriados: r[0]?.feriados || [] });
    });
  }, [entidades, ent, de, ate]);

  const saldoDia = useMemo(() => {
    const m = {};
    (caixa || []).forEach((c) => c.serie.forEach((p) => {
      if (!m[p.data] || p.saldo < m[p.data].saldo) m[p.data] = { saldo: p.saldo, ent: c.id, critico: p.critico, apertado: p.apertado };
    }));
    return m;
  }, [caixa]);

  const primeiro = new Date(ano, mes, 1).getDay();
  const nd = new Date(ano, mes + 1, 0).getDate();
  const navega = (k) => { const d = new Date(ano, mes + k, 1); setAno(d.getFullYear()); setMes(d.getMonth()); setSel(null); };
  const celulas = [];
  for (let i = 0; i < primeiro; i++) celulas.push(<div className="c mut" key={`v${i}`} />);
  for (let d = 1; d <= nd; d++) {
    const s = iso(new Date(ano, mes, d));
    const evs = dados.eventos.filter((e) => e.data_prevista === s);
    const fer = dados.feriados.find((f) => f.data === s);
    const sd = saldoDia[s];
    const cls = sd?.critico ? "crit" : sd?.apertado ? "low" : "";
    celulas.push(
      <div className={`c ${fer ? "fer" : ""} ${cls}`} key={s} onClick={() => setSel(s)}>
        <span className="num">{d}</span>
        {sd?.critico && <span className="bt">{fmt(sd.saldo)}</span>}
        {fer && <span className="ev f">{fer.nome}</span>}
        {evs.map((e) => (
          <span key={e.id} className={`ev ${e.incerteza !== "prevista_por_norma" ? "e" : e.direcao === "receber" ? "i" : "o"}`}>{e.titulo}</span>
        ))}
      </div>
    );
  }
  const evsSel = sel ? dados.eventos.filter((e) => e.data_prevista === sel) : [];

  return (
    <>
      <h3 className="titulo">Calendário · {MESES[mes]} {ano}</h3>
      <div className="seg" style={{ marginBottom: 10 }}>
        <button onClick={() => navega(-1)}>◀</button><button className="on">{MESES[mes]}</button><button onClick={() => navega(1)}>▶</button>
      </div>
      <div className="legend">
        <span><i style={{ background: "#fee2e2" }} />a pagar</span><span><i style={{ background: "#dcfce7" }} />a receber</span>
        <span><i style={{ background: "#fde68a" }} />estimativa</span><span><i style={{ background: "#e0e7ff" }} />feriado</span>
        <span><i style={{ background: "#fef2f2", border: "1px solid #fca5a5" }} />dia no vermelho</span><span><i style={{ background: "#fffbeb", border: "1px solid #fde68a" }} />caixa apertado</span>
      </div>
      <div className="cal">
        {["dom", "seg", "ter", "qua", "qui", "sex", "sáb"].map((d) => <div className="h" key={d}>{d}</div>)}
        {celulas}
      </div>
      <div className="detail">
        {!sel && "Clique em um dia para ver saldo previsto e movimentos."}
        {sel && (
          <>
            📆 <b>{dt(sel).toLocaleDateString("pt-BR")}</b>
            {saldoDia[sel] && <> · saldo previsto: <b>{fmt(saldoDia[sel].saldo)}</b> ({rotulo(entidades, saldoDia[sel].ent)}) <span className="tag est">estimativa</span></>}
            <br />
            {evsSel.length === 0 ? "Sem vencimentos ou recebimentos." : evsSel.map((e) => (
              <div key={e.id}>{e.direcao === "receber" ? "＋" : "−"} <b>{e.titulo}</b> {fmt(e.valor)} · {e.regra_codigo ? `regra ${e.regra_codigo} v${e.regra_versao}` : e.origem} · status {e.status}</div>
            ))}
          </>
        )}
      </div>
    </>
  );
}
