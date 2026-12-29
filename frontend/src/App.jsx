import React, { useEffect, useState } from "react";
import { api } from "./api.js";
import Painel from "./views/Painel.jsx";
import Calendario from "./views/Calendario.jsx";
import Importar from "./views/Importar.jsx";
import Propostas from "./views/Propostas.jsx";
import Regras from "./views/Regras.jsx";
import EParcelas from "./views/EParcelas.jsx";
import Contador from "./views/Contador.jsx";
import Extras from "./views/Extras.jsx";

const ABAS = [
  ["painel", "🏠 Painel"],
  ["calendario", "📅 Calendário"],
  ["analise", "📊 Análise"],
  ["previsao", "📈 Previsão"],
  ["planos", "🎯 Planos"],
  ["ewhat", "🔮 E se?"],
  ["cartao", "💳 Cartão e parcelas"],
  ["importar", "📥 1ª carga"],
  ["propostas", "🤖 Propostas da IA"],
  ["direitos", "⚖️ Direitos a receber"],
  ["contador", "🧾 Contador e IR"],
  ["regras", "📜 Regras e leis"],
  ["config", "⚙️ Configurações"],
];

export default function App() {
  const [info, setInfo] = useState(null);
  const [erro, setErro] = useState(null);
  const [aba, setAba] = useState("painel");
  const [ent, setEnt] = useState("tudo");
  const [pend, setPend] = useState(0);

  useEffect(() => { api.saude().then(setInfo).catch((e) => setErro(e.message)); }, []);
  const atualizaPend = () => api.propostas().then((p) => setPend(p.length)).catch(() => {});
  useEffect(() => { if (info) atualizaPend(); }, [info, aba]);

  if (erro) return <div className="erro-tela">Não consegui falar com o sistema local: {erro}</div>;
  if (!info) return <div className="erro-tela">Carregando…</div>;

  const ctx = { hoje: info.hoje, entidades: info.entidades, ent, atualizaPend };
  const Tela = { painel: Painel, calendario: Calendario, ewhat: EParcelas.EQue, cartao: EParcelas.Cartao, contador: Contador, analise: Extras.Analise, previsao: Extras.Previsao, planos: Extras.Planos, direitos: Extras.Direitos, config: Extras.Config, importar: Importar, propostas: Propostas, regras: Regras }[aba];

  return (
    <div className="app">
      <aside className="side">
        <div className="logo">💠 Finanças<span>.local</span></div>
        {ABAS.map(([k, t]) => (
          <button key={k} className={aba === k ? "on" : ""} onClick={() => setAba(k)}>
            {t}{k === "propostas" && pend > 0 && <span className="badge">{pend}</span>}
          </button>
        ))}
        <div className="foot">🔒 Dados só neste PC<br />IA vê nível <b>{info.nivel_ia}</b><br />Hoje: {info.hoje}</div>
      </aside>
      <main className="main">
        <div className="top-row">
          <div className="seg">
            {[["tudo", "Tudo"], ...info.entidades.map((e) => [String(e.id), e.tipo === "pf" ? "PF" : "CNPJ"])].map(([k, t]) => (
              <button key={k} className={ent === k ? "on" : ""} onClick={() => setEnt(k)}>{t}</button>
            ))}
          </div>
        </div>
        <Tela {...ctx} />
      </main>
    </div>
  );
}
