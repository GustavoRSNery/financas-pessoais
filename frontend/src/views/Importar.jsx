import React, { useEffect, useState } from "react";
import { api, fmt } from "../api.js";

export default function Importar({ entidades }) {
  const [contas, setContas] = useState([]);
  const [conta, setConta] = useState("");
  const [arquivo, setArquivo] = useState(null);
  const [prev, setPrev] = useState(null);
  const [msg, setMsg] = useState(null);
  const [lotes, setLotes] = useState([]);
  const recarrega = () => api.lotes().then(setLotes);
  useEffect(() => { api.contas().then((c) => { setContas(c); if (c[0]) setConta(String(c[0].id)); }); recarrega(); }, []);

  const rotuloConta = (id) => { const c = contas.find((x) => x.id === id); return c ? c.nome : `conta ${id}`; };
  const enviar = async () => {
    setMsg(null); setPrev(null);
    try { setPrev(await api.preview(conta, arquivo)); } catch (e) { setMsg({ t: "r", m: e.message }); }
  };
  const confirmar = async (forcar = false) => {
    try {
      const r = await api.confirmar(prev.token, forcar);
      setMsg({ t: "g", m: `Lote aprovado: ${r.gravadas} lançamentos gravados. Backup criado antes de gravar.` });
      setPrev(null); setArquivo(null); recarrega();
    } catch (e) { setMsg({ t: "r", m: e.message }); }
  };
  const desfazer = async (id) => {
    try { const r = await api.desfazer(id); setMsg({ t: "y", m: `Lote desfeito: ${r.removidas} lançamentos removidos.` }); recarrega(); }
    catch (e) { setMsg({ t: "r", m: e.message }); }
  };

  return (
    <>
      <h3 className="titulo">1ª carga guiada · conta por conta</h3>
      <div className="panel">
        <h4>📥 Importar extrato (OFX ou CSV)</h4>
        <p className="mut">PDF e extratos bagunçados passam pela sua IA (via MCP, como prévia). Nada é gravado sem a sua confirmação e sem o saldo conferir.</p>
        <div className="linha">
          <select value={conta} onChange={(e) => setConta(e.target.value)}>
            {contas.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
          </select>
          <input type="file" accept=".ofx,.qfx,.csv" onChange={(e) => setArquivo(e.target.files[0] || null)} />
          <button className="btn ok" disabled={!arquivo || !conta} onClick={enviar}>Gerar prévia</button>
        </div>
        {msg && <div className={`alert ${msg.t}`}>{msg.m}</div>}
        {prev && (
          <div className="res">
            <div>Linhas<b>{prev.linhas}</b>{prev.novas} novas · {prev.duplicadas} duplicadas</div>
            <div>Conferência<b className={prev.confere ? "up" : "down"}>{prev.diferenca == null ? "sem saldo no arquivo" : prev.confere ? "saldo confere ✓" : `diferença ${fmt(prev.diferenca)}`}</b>
              período {prev.periodo[0]} a {prev.periodo[1]}</div>
            <div>
              <button className="btn ok" disabled={!prev.confere && prev.diferenca != null} onClick={() => confirmar(false)}>Aprovar lote</button>{" "}
              <button className="btn no" onClick={() => setPrev(null)}>Descartar</button>
              {prev.diferenca != null && !prev.confere && <p className="mut">Aprovação bloqueada até a diferença ser explicada.</p>}
              <p className="mut">A prévia vale por 10 minutos.</p>
            </div>
          </div>
        )}
      </div>
      <div className="panel">
        <h4>🗂️ Lotes</h4>
        <table>
          <thead><tr><th>#</th><th>Conta</th><th>Arquivo</th><th>Período</th><th>Linhas</th><th>Situação</th><th /></tr></thead>
          <tbody>
            {lotes.map((l) => (
              <tr key={l.id}>
                <td>{l.id}</td><td>{rotuloConta(l.conta_id)}</td><td>{l.arquivo || l.origem}</td><td>{l.periodo_ini} a {l.periodo_fim}</td>
                <td>{l.linhas} ({l.duplicadas} dup.)</td><td><span className={`tag ${l.status === "aprovado" ? "ok" : l.status === "preview" ? "est" : "off"}`}>{l.status}</span></td>
                <td>{l.status === "aprovado" && <button className="btn no" onClick={() => desfazer(l.id)}>Desfazer lote</button>}</td>
              </tr>
            ))}
            {lotes.length === 0 && <tr><td colSpan="7" className="mut">Nenhum lote ainda.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}
