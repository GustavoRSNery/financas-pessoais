from datetime import date

import pytest

from financas import valores as v


def test_reais_e_formatacao():
    assert v.reais("1.234,56") == 123456
    assert v.reais("1234.56") == 123456
    assert v.fmt_brl(-123456) == "-R$ 1.234,56"
    assert v.fmt_brl(5) == "R$ 0,05"


def test_float_e_proibido():
    with pytest.raises(TypeError):
        v.percentual(1000, 0.33)


def test_ancora_mora_fiscal_pesquisa_04():
    # principal R$ 1.000, 96 dias de atraso; Selic ilustrativa 1,10% + 1,05% + 1% do mês de pagamento
    p = 100000
    multa = v.multa_mora_fiscal(p, 96)
    juros = v.juros_mora_fiscal(p, ["1.10", "1.05"])
    assert multa == 20000  # limitada a 20%
    assert juros == 3150
    assert p + multa + juros == 123150  # R$ 1.231,50


def test_multa_abaixo_do_teto():
    assert v.multa_mora_fiscal(100000, 10) == 3300
    assert v.multa_mora_fiscal(100000, 0) == 0


def test_ancora_irrf_6000_reais():
    r = v.irrf_mensal(600000, date(2027, 1, 20))
    assert r["imposto_bruto"] == 57429  # 574,29
    assert r["reducao"] == 17975  # 179,75
    assert r["imposto"] == 39454  # 394,54


def test_irrf_zera_ate_5000():
    assert v.irrf_mensal(500000, date(2027, 1, 20))["imposto"] == 0


def test_irrf_sem_reducao_acima_de_7350():
    r = v.irrf_mensal(800000, date(2027, 1, 20))
    assert r["reducao"] == 0 and r["imposto"] == r["imposto_bruto"]


def test_tabela_fora_da_vigencia_falha_explicitamente():
    with pytest.raises(LookupError):
        v.irrf_mensal(600000, date(2025, 1, 1))


def test_ancora_dividendos():
    assert v.retencao_dividendos(6000000, date(2027, 3, 1)) == 600000  # 60.000 -> retém 6.000
    assert v.retencao_dividendos(5000000, date(2027, 3, 1)) == 0  # 50.000 -> 0


def test_price_fecha_o_saldo():
    t = v.tabela_price(1000000, "1.5", 12)
    assert t[-1]["saldo"] == 0
    assert sum(l["amortizacao"] for l in t) == 1000000


def test_sac_amortizacao_constante_e_fecha():
    t = v.tabela_sac(1200000, "1", 12)
    assert t[0]["amortizacao"] == 100000 and t[-1]["saldo"] == 0
    assert t[0]["juros"] == 12000 and t[1]["juros"] == 11000


def test_correcao_composta():
    assert v.correcao_por_indices(100000, ["1", "1"]) == 102010
