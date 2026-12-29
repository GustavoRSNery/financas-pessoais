"""Motor de datas: feriados, dia útil (3 tipos) e ajuste de vencimento.

Três noções de "dia útil" (pesquisa 04):
- ``bancario``: seg–sex, exclui feriados nacionais + Carnaval (seg/ter) + Corpus Christi (ANBIMA/FEBRABAN).
  Usado para vencimento de tributos e boletos.
- ``trabalhista``: seg–sáb (o sábado conta), exclui domingos e feriados nacionais. Usado no 5º dia útil do salário.
- ``civil``: seg–sex, exclui só feriados nacionais.

Cada obrigação escolhe o sentido do ajuste (``anterior``/``posterior``/``nenhum``): isso é parâmetro da regra,
nunca fixo (ex.: DAS prorroga; FGTS antecipa).
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

TIPOS_DIA_UTIL = ("bancario", "trabalhista", "civil")
AJUSTES = ("anterior", "posterior", "nenhum")


def pascoa(ano: int) -> date:
    """Domingo de Páscoa (algoritmo anônimo gregoriano / Meeus-Jones-Butcher)."""
    a = ano % 19
    b, c = divmod(ano, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return date(ano, mes, dia + 1)


@lru_cache(maxsize=64)
def feriados_nacionais(ano: int) -> dict[date, str]:
    """Feriados nacionais do ano. 9 fixos + Sexta-feira Santa.

    # EVOLUIR(datas, v2): base legal da Sexta-feira Santa como feriado nacional é [NC] na pesquisa 04; confirmar via MCP de Lei.
    """
    p = pascoa(ano)
    fixos = {
        date(ano, 1, 1): "Confraternização Universal",
        date(ano, 4, 21): "Tiradentes",
        date(ano, 5, 1): "Dia do Trabalho",
        date(ano, 9, 7): "Independência",
        date(ano, 10, 12): "Nossa Senhora Aparecida",
        date(ano, 11, 2): "Finados",
        date(ano, 11, 15): "Proclamação da República",
        date(ano, 11, 20): "Consciência Negra",
        date(ano, 12, 25): "Natal",
    }
    fixos[p - timedelta(days=2)] = "Sexta-feira Santa"
    return fixos


@lru_cache(maxsize=64)
def feriados_bancarios_extra(ano: int) -> dict[date, str]:
    """Dias sem expediente bancário que não são feriado nacional."""
    p = pascoa(ano)
    return {
        p - timedelta(days=48): "Carnaval (segunda)",
        p - timedelta(days=47): "Carnaval (terça)",
        p + timedelta(days=60): "Corpus Christi",
    }


def feriado(d: date, tipo: str = "bancario", extras: frozenset[date] | set[date] | None = None) -> str | None:
    """Nome do feriado em ``d`` para o tipo informado, ou None.

    ``extras``: datas de feriado estadual/municipal cadastradas pelo dono.
    # EVOLUIR(datas, v2): feriado municipal/estadual por cadastro com UF/município e importação automática.
    """
    if extras and d in extras:
        return "Feriado local"
    nome = feriados_nacionais(d.year).get(d)
    if nome:
        return nome
    if tipo == "bancario":
        return feriados_bancarios_extra(d.year).get(d)
    return None


def e_dia_util(d: date, tipo: str = "bancario", extras=None) -> bool:
    if tipo not in TIPOS_DIA_UTIL:
        raise ValueError(f"tipo de dia útil inválido: {tipo}")
    wd = d.weekday()  # 0 = segunda
    if wd == 6:
        return False
    if wd == 5 and tipo != "trabalhista":
        return False
    return feriado(d, tipo, extras) is None


def ajustar(d: date, ajuste: str = "posterior", tipo: str = "bancario", extras=None) -> date:
    """Move ``d`` para o dia útil anterior/posterior se não houver expediente."""
    if ajuste not in AJUSTES:
        raise ValueError(f"ajuste inválido: {ajuste}")
    if ajuste == "nenhum" or e_dia_util(d, tipo, extras):
        return d
    passo = timedelta(days=-1 if ajuste == "anterior" else 1)
    while not e_dia_util(d, tipo, extras):
        d += passo
    return d


def ultimo_dia_do_mes(ano: int, mes: int) -> date:
    if mes == 12:
        return date(ano, 12, 31)
    return date(ano, mes + 1, 1) - timedelta(days=1)


def dia_do_mes(ano: int, mes: int, dia: int) -> date:
    """Dia fixo no mês; se o mês não tem esse dia (ex.: 31 em abril), usa o último dia."""
    return date(ano, mes, min(dia, ultimo_dia_do_mes(ano, mes).day))


def nesimo_dia_util(ano: int, mes: int, n: int, tipo: str = "trabalhista", extras=None) -> date:
    """N-ésimo dia útil do mês (n>=1). No tipo ``trabalhista`` o sábado conta."""
    if n < 1:
        raise ValueError("n deve ser >= 1")
    d = date(ano, mes, 1)
    cont = 0
    while True:
        if e_dia_util(d, tipo, extras):
            cont += 1
            if cont == n:
                return d
        d += timedelta(days=1)
        if d.month != mes:
            raise ValueError(f"o mês {mes}/{ano} não tem {n} dias úteis")


def ultimo_dia_util(ano: int, mes: int, tipo: str = "bancario", extras=None) -> date:
    d = ultimo_dia_do_mes(ano, mes)
    while not e_dia_util(d, tipo, extras):
        d -= timedelta(days=1)
    return d


def somar_meses(ano: int, mes: int, k: int) -> tuple[int, int]:
    idx = ano * 12 + (mes - 1) + k
    return idx // 12, idx % 12 + 1
