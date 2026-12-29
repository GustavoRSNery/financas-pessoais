import React, { useEffect, useState } from "react";
import { api, fmt, dm, somarDias } from "../api.js";
import { useCaixa, rotulo, idsDe, Estimativa } from "./util.jsx";

function Grafico({ series }) {
  const W = 640, H = 200, pad = 30;
  const todos = series.flatMap((s) => s.pontos.map((p) => p.saldo));
  const mx = Math.max(...todos, 1), mn = Math.min(...todos, 0);
  const n = series[0].pontos.length;
  const X = (i) => pad + (i * (W - 2 * pad)) / Math.max(n - 1, 1);
  const Y = (v) => 10 + ((mx - v) * (H - 40)) / (mx - mn || 1);
  const cores = ["#0f766e", "#7c3aed"];
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="grafico">
      <rect x={pad} y={Y(0)} width={W - 2 * pad} height={Math.max(Y(mn) - Y(0), 0)} fill="#fee2e2" opacity=".7" />
      <line x1={pad} x2={W - pad} y1={Y(0)} y2={Y(0)} stroke="#dc2626" strokeDasharray="3 3" />
      {series.map((s, k) => (
        <polyline key={s.nome} fill="none" stroke={cores[k % 2]} strokeWidth="2.2"
          points={s.pontos.map((p, i) => `${X(i).toFixed(1)},${Y(p.saldo).toFixed(1)}`).join(" ")} />
      ))}
    </svg>
  );
}

export default function Painel({ hoje, entidades, ent }) {
  const caixa = useCaixa(entidades, ent, hoje, 60);
  const [proximos, setProximos] = useState([]);
  const [prev, setPrev] = useState([]);
  const [alertas, setAlertas] = useState({ alertas: [], email_ativo: false });
  useEffect(() => { api.alertas(hoje).then(setAlertas).catch(() => {}); Promise.all(idsDe(entidades, ent).map((id) => api.previsao(id, hoje).then((p) => ({ id, ...p })))).then(setPrev).catch(() => {}); }, [entidades, ent, hoje]);
  useEffect(() => {
    Promise.all(idsDe(entidades, ent).map((id) => api.calendario(hoje, somarDias(hoje, 30), id)))
      .then((r) => setProximos(r.flatMap((x) => x.eventos).sort((a, b) => a.data_prevista.localeCompare(b.data_prevista)).slice(0, 8)));
  }, [entidades, ent, hoje]);
  if (!caixa) return <p>Calculando…</p>;

  return (
    <>
      <h3 className="titulo">Painel · próximos 30 dias</h3>
      <div className="kpis">
        {caixa.map((c) => (
          <div className="kpi" key={c.id}>
            <small>Quanto posso gastar hoje · {rotulo(entidades, c.id)}</small>
            <b className={c.livre_hoje.livre > 0 ? "up" : "down"}>{fmt(c.livre_hoje.livre)}</b>
            <em>{c.livre_hoje.bloqueado ? "Segure os gastos: o caixa fica no vermelho antes da próxima entrada." : `até ${dm(c.livre_hoje.ate)}`}</em>
          </div>
        ))}
        <div className="kpi">
          <small>Dias críticos (60 dias)</small>
          <b className={caixa.some((c) => c.dias_criticos.length) ? "down" : "up"}>{caixa.reduce((n, c) => n + c.dias_criticos.length, 0)}</b>
          <em>trechos com saldo negativo</em>
        </div>
      </div>
      <div className="two">
        <div className="panel">
          <h4>📈 Caixa previsto <Estimativa /></h4>
          <Grafico series={caixa.map((c) => ({ nome: rotulo(entidades, c.id), pontos: c.serie }))} />
          <div className="legend">{caixa.map((c, k) => <span key={c.id}><i style={{ background: ["#0f766e", "#7c3aed"][k % 2] }} />{rotulo(entidades, c.id)}</span>)}</div>
        </div>
        <div>
          <div className="panel">
            <h4>🔔 Alertas</h4>
            {caixa.flatMap((c) => c.dias_criticos.map((d) => (
              <div className="alert r" key={`${c.id}${d.inicio}`}>🔻 <span><b>{dm(d.inicio)}{d.fim !== d.inicio ? ` a ${dm(d.fim)}` : ""}</b> ({rotulo(entidades, c.id)}): saldo previsto até <b>{fmt(d.pior)}</b>{d.volta_em ? `; volta ao positivo em ${dm(d.volta_em)}` : ""}.</span></div>
            )))}
            {alertas.alertas.filter((a) => a.nivel === "medio").slice(0, 4).map((a) => <div className="alert y" key={a.chave}>⏰ {a.texto}</div>)}
            <p className="mut">E-mail: {alertas.email_ativo ? "ligado" : "desligado (configure o Gmail quando quiser)"}</p>
            {!caixa.some((c) => c.dias_criticos.length) && <div className="alert g">✓ Nenhum dia no vermelho nos próximos 60 dias (estimativa).</div>}
          </div>
          <div className="panel">
            <h4>📊 Despesa do próximo mês (baseline) <Estimativa /></h4>
            {prev.map((p) => (
              <div key={p.id}>{rotulo(entidades, p.id)}: {p.baseline.disponivel ? <b>{fmt(p.baseline.valor)} <span className="mut">({fmt(p.baseline.min)} a {fmt(p.baseline.max)})</span></b> : <span className="mut">{p.baseline.motivo}</span>}
                {p.placar.ia && <div className="mut">Placar da IA: erro médio {fmt(Math.round(p.placar.ia.mae))} em {p.placar.ia.n} mês(es) — {p.placar.ia_vence_baseline === true ? "vence" : p.placar.ia_vence_baseline === false ? "perde para" : "sem comparação com"} o baseline.</div>}</div>
            ))}
          </div>
          <div className="panel">
            <h4>📌 Próximos vencimentos e recebimentos</h4>
            {proximos.length === 0 && <p className="mut">Nada nos próximos 30 dias.</p>}
            {proximos.map((e) => (
              <div className="it" key={e.id}>
                <div className="d"><b>{dm(e.data_prevista).slice(0, 2)}</b>{dm(e.data_prevista).slice(3)}</div>
                <div className="n">{e.titulo}<small>{e.incerteza !== "prevista_por_norma" ? "estimativa · " : ""}{e.regra_codigo || e.origem}</small></div>
                <div className={`v ${e.direcao === "receber" ? "up" : "down"}`}>{e.direcao === "receber" ? "+" : "−"} {fmt(e.valor)}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}
