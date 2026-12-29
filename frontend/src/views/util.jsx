import React, { useEffect, useState } from "react";
import { api } from "../api.js";

// ids de entidade a consultar conforme o filtro
export const idsDe = (entidades, ent) => (ent === "tudo" ? entidades.map((e) => e.id) : [Number(ent)]);
export const rotulo = (entidades, id) => (entidades.find((e) => e.id === id)?.tipo === "pf" ? "PF" : "CNPJ");

// caixa de várias entidades (um item por entidade)
export function useCaixa(entidades, ent, inicio, dias) {
  const [dados, setDados] = useState(null);
  useEffect(() => {
    let vivo = true;
    Promise.all(idsDe(entidades, ent).map((id) => api.caixa(id, inicio, dias).then((c) => ({ id, ...c }))))
      .then((r) => vivo && setDados(r)).catch(() => vivo && setDados([]));
    return () => { vivo = false; };
  }, [entidades, ent, inicio, dias]);
  return dados;
}

export const Estimativa = () => <span className="tag est">estimativa</span>;
