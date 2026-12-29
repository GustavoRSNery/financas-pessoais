import React, { useEffect, useState } from "react";
import { api, fmt } from "../api.js";
import { idsDe, rotulo } from "./util.jsx";

export default function Contador({ hoje, entidades, ent }) {
  const ano = Number(hoje.slice(0, 4));
  const alvo = idsDe(entidades, ent)[0];
  const [a, setA] = useState(ano);
  const [mes, setMes] = useState(Number(hoje.slice(5, 7)));
  const [r, setR] = useState([]);
  const [msg, setMsg] = useState(null);
  useEffect(() => { api.resumoIR(alvo, a).then(setR); }, [alvo, a]);
  return (
    <>
      <h3 className="titulo">Contador e IR · {rotulo(entidades, alvo)}</h3>
      <div className="panel">
        <h4>📦 Pacote do mês para o contador</h4>
        <div className="linha">
          <input type="number" style={{ width: 90 }} value={a} onChange={(e) => setA(Number(e.target.value))} />
          <input type="number" style={{ width: 70 }} min="1" max="12" value={mes} onChange={(e) => setMes(Number(e.target.value))} />
          <a className="btn ok" href={`/api/contador/pacote?entidade=${alvo}&ano=${a}&mes=${mes}`}>Baixar .zip</a>
        </div>
        <p className="mut">Lançamentos, pendências sem categoria, obrigações e resumo por categoria. Não classifica nada para fins fiscais.</p>
      </div>
      <div className="panel">
        <h4>🗂️ Resumo {a} por categoria</h4>
        <table><thead><tr><th>Categoria</th><th>Tipo</th><th>Entradas</th><th>Saídas</th><th>Lanç.</th></tr></thead>
          <tbody>{r.map((x) => <tr key={x.categoria}><td>{x.categoria === "SEM CATEGORIA" ? <b className="down">{x.categoria}</b> : x.categoria}</td><td>{x.tipo}</td><td>{fmt(x.entradas)}</td><td>{fmt(x.saidas)}</td><td>{x.n}</td></tr>)}</tbody></table>
        <div className="linha"><button className="btn" onClick={() => api.backup().then((b) => setMsg(`Backup criado: ${b.arquivo}`))}>💾 Fazer backup agora</button></div>
        {msg && <div className="alert g">{msg}</div>}
      </div>
    </>
  );
}
