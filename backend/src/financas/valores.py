"""Motor de valores: contas pequenas, sempre em centavos inteiros (``int``).

Regra de ouro: nada de ``float`` para dinheiro. Taxas entram como ``Decimal``/``str``.
Arredondamento: ROUND_HALF_UP para centavos, aplicado uma vez no resultado final de cada operação.

Tabelas dependentes de lei ficam versionadas por vigência em ``TABELAS`` (dado, não código).
# EVOLUIR(valores, v2): carga automática de índices (SGS/BCB) e tabelas por vigência vindas do MCP de Lei.
"""
from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable

D = Decimal
CENT = D("1")


def dec(x) -> Decimal:
    if isinstance(x, float):
        raise TypeError("float não é aceito em cálculos de dinheiro; use str ou Decimal")
    return x if isinstance(x, Decimal) else D(str(x))


def reais(texto) -> int:
    """'1.234,56' | '1234.56' | Decimal -> centavos."""
    if isinstance(texto, int):
        return texto * 100
    s = str(texto).strip().replace("R$", "").replace(" ", "")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return int((D(s) * 100).to_integral_value(ROUND_HALF_UP))


def fmt_brl(centavos: int) -> str:
    sinal = "-" if centavos < 0 else ""
    c = abs(centavos)
    inteiro, frac = divmod(c, 100)
    return f"{sinal}R$ {inteiro:,}".replace(",", ".") + f",{frac:02d}"


def _arred(x: Decimal) -> int:
    return int(x.quantize(CENT, rounding=ROUND_HALF_UP))


def percentual(centavos: int, pct) -> int:
    """pct% de um valor (pct em percentual, ex.: '7.5' = 7,5%)."""
    return _arred(D(centavos) * dec(pct) / 100)


# --------------------------------------------------------------------------- juros
def juros_simples(principal: int, taxa_mensal_pct, meses) -> int:
    return _arred(D(principal) * dec(taxa_mensal_pct) / 100 * dec(meses))


def montante_composto(principal: int, taxa_mensal_pct, meses: int) -> int:
    fator = (1 + dec(taxa_mensal_pct) / 100) ** meses
    return _arred(D(principal) * fator)


def correcao_por_indices(principal: int, indices_mensais_pct: Iterable) -> int:
    """Corrige por índices mensais encadeados (composição): IPCA, INPC, TR…"""
    fator = D(1)
    for i in indices_mensais_pct:
        fator *= 1 + dec(i) / 100
    return _arred(D(principal) * fator)


# --------------------------------------------------------------------------- mora fiscal
def multa_mora_fiscal(principal: int, dias_atraso: int) -> int:
    """0,33% por dia de atraso, limitada a 20% (Lei 9.430/96, art. 61).

    # EVOLUIR(valores, v2): confirmar o texto literal do art. 61 via MCP de Lei (pesquisa 04: O-ind).
    """
    if dias_atraso <= 0:
        return 0
    taxa = min(D("0.33") * dias_atraso, D("20"))
    return percentual(principal, taxa)


def juros_mora_fiscal(principal: int, selic_mensal_pct: Iterable) -> int:
    """Selic acumulada do mês seguinte ao do vencimento até o mês anterior ao do pagamento, + 1% no mês do pagamento.

    ``selic_mensal_pct``: taxas mensais da Selic (em %) dos meses intermediários; pode ser vazio.
    Soma simples das taxas (prática da RFB/Sicalc). # EVOLUIR(valores, v2): soma × composição é [NC] no texto da lei.
    """
    total = sum((dec(t) for t in selic_mensal_pct), D(0)) + D(1)
    return percentual(principal, total)


# --------------------------------------------------------------------------- parcelas
def price_parcela(valor: int, taxa_mensal_pct, n: int) -> int:
    i = dec(taxa_mensal_pct) / 100
    if i == 0:
        return _arred(D(valor) / n)
    return _arred(D(valor) * i / (1 - (1 + i) ** -n))


def tabela_price(valor: int, taxa_mensal_pct, n: int) -> list[dict]:
    i = dec(taxa_mensal_pct) / 100
    p = price_parcela(valor, taxa_mensal_pct, n)
    saldo, linhas = valor, []
    for k in range(1, n + 1):
        juros = _arred(D(saldo) * i)
        amort = p - juros
        if k == n:  # ajuste final dos centavos de arredondamento
            amort = saldo
            parcela = amort + juros
        else:
            parcela = p
        saldo -= amort
        linhas.append({"n": k, "parcela": parcela, "juros": juros, "amortizacao": amort, "saldo": saldo})
    return linhas


def tabela_sac(valor: int, taxa_mensal_pct, n: int) -> list[dict]:
    i = dec(taxa_mensal_pct) / 100
    base = valor // n
    saldo, linhas = valor, []
    for k in range(1, n + 1):
        amort = saldo if k == n else base
        juros = _arred(D(saldo) * i)
        saldo -= amort
        linhas.append({"n": k, "parcela": amort + juros, "juros": juros, "amortizacao": amort, "saldo": saldo})
    return linhas


# --------------------------------------------------------------------------- tabelas por vigência
TABELAS = {
    # IRRF mensal (Lei 15.270/2025 + tabela progressiva vigente). Fonte: pesquisa 04 (oficial lido; conferir antes de usar em produção).
    "irrf_mensal": [
        {
            "vigencia_inicio": date(2026, 1, 1),
            "vigencia_fim": None,
            "desconto_simplificado": "607.20",
            "faixas": [  # (limite superior da base, alíquota %, parcela a deduzir)
                ("2428.80", "0", "0"),
                ("2826.65", "7.5", "182.16"),
                ("3751.05", "15", "394.16"),
                ("4664.68", "22.5", "675.49"),
                (None, "27.5", "908.73"),
            ],
            # Redução da Lei 15.270: zera até 5.000; linear até 7.350: a - b * rendimento
            "reducao": {"zera_ate": "5000", "ate": "7350", "a": "978.62", "b": "0.133145"},
        }
    ],
    # Dividendos: retenção de 10% sobre o TOTAL pago no mês por mesma PJ a mesma PF se passar de R$ 50.000.
    "dividendos": [
        {"vigencia_inicio": date(2026, 1, 1), "vigencia_fim": None, "limite_mensal": "50000", "aliquota": "10"}
    ],
}


def tabela_vigente(nome: str, em: date) -> dict:
    for t in TABELAS[nome]:
        if t["vigencia_inicio"] <= em and (t["vigencia_fim"] is None or em <= t["vigencia_fim"]):
            return t
    raise LookupError(f"não há tabela '{nome}' vigente em {em} (marcar como estimativa e carregar a norma)")


def irrf_mensal(rendimento_tributavel: int, em: date, usar_desconto_simplificado: bool = True) -> dict:
    """IRRF sobre rendimento tributável mensal (salário/pró-labore), com a redução da Lei 15.270.

    Retorna imposto bruto, redução e imposto final (centavos).
    # EVOLUIR(valores, v2): deduções legais (dependentes, INSS, pensão) além do desconto simplificado.
    """
    t = tabela_vigente("irrf_mensal", em)
    r = D(rendimento_tributavel) / 100
    base = r - (D(t["desconto_simplificado"]) if usar_desconto_simplificado else 0)
    base = max(base, D(0))
    bruto = D(0)
    for limite, aliq, ded in t["faixas"]:
        if limite is None or base <= D(limite):
            bruto = max(base * D(aliq) / 100 - D(ded), D(0))
            break
    red = t["reducao"]
    if r <= D(red["zera_ate"]):
        reducao = bruto
    elif r <= D(red["ate"]):
        reducao = min(D(red["a"]) - D(red["b"]) * r, bruto)
    else:
        reducao = D(0)
    bruto_c = _arred(bruto * 100)
    red_c = _arred(reducao * 100)
    return {"imposto_bruto": bruto_c, "reducao": red_c, "imposto": max(bruto_c - red_c, 0)}


def retencao_dividendos(total_pago_no_mes: int, em: date) -> int:
    """10% sobre o total do mês se ultrapassar R$ 50.000 (não desconta a base)."""
    t = tabela_vigente("dividendos", em)
    if total_pago_no_mes > _arred(D(t["limite_mensal"]) * 100):
        return percentual(total_pago_no_mes, t["aliquota"])
    return 0
