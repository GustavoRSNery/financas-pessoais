import React, { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Regras() {
  const [r, setR] = useState([]);
  useEffect(() => { api.regras().then(setR); }, []);
  return (
    <>
      <h3 className="titulo">Regras e leis · cada regra com fonte e vigência</h3>
      <div className="panel">
        <table>
          <thead><tr><th>Regra</th><th>Parâmetros</th><th>Vigência</th><th>Fonte</th><th>Status</th></tr></thead>
          <tbody>
            {r.map((x) => (
              <tr key={`${x.codigo}${x.versao}`}>
                <td><b>{x.titulo}</b><br /><span className="mono">{x.codigo} v{x.versao}</span></td>
                <td className="mono">{x.parametros}</td>
                <td>{x.vigencia_inicio} → {x.vigencia_fim || "vigente"}</td>
                <td>{x.fonte}</td>
                <td><span className={`tag ${x.status === "rascunho" ? "est" : "ok"}`}>{x.status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mut">Regras novas nascem como <b>rascunho</b>: confira o texto literal da lei antes de marcá-las como conferidas.</p>
      </div>
    </>
  );
}
