from datetime import date

from financas import datas


def test_pascoa_2027():
    assert datas.pascoa(2027) == date(2027, 3, 28)
    assert datas.pascoa(2026) == date(2026, 4, 5)


def test_feriados_2027_dez_nacionais_tres_no_sabado():
    f = datas.feriados_nacionais(2027)
    assert len(f) == 10
    sabados = [d for d in f if d.weekday() == 5]
    assert sorted(sabados) == [date(2027, 5, 1), date(2027, 11, 20), date(2027, 12, 25)]


def test_carnaval_e_corpus_christi_sao_bancarios_nao_nacionais():
    assert date(2027, 2, 8) not in datas.feriados_nacionais(2027)
    assert not datas.e_dia_util(date(2027, 2, 8), "bancario")
    assert datas.e_dia_util(date(2027, 2, 8), "civil")
    assert not datas.e_dia_util(date(2027, 5, 27), "bancario")  # Corpus Christi


# ---- testes âncora da pesquisa 04
def test_ancora_fgts_fev_2027_antecipa():
    assert datas.ajustar(date(2027, 2, 20), "anterior") == date(2027, 2, 19)


def test_ancora_das_fev_2027_prorroga():
    assert datas.ajustar(date(2027, 2, 20), "posterior") == date(2027, 2, 22)
    assert datas.ajustar(date(2027, 3, 20), "posterior") == date(2027, 3, 22)
    assert datas.ajustar(date(2027, 6, 20), "posterior") == date(2027, 6, 21)
    assert datas.ajustar(date(2027, 11, 20), "posterior") == date(2027, 11, 22)  # sábado e feriado


def test_ancora_inss_contribuinte_individual():
    assert datas.ajustar(date(2027, 5, 15), "posterior") == date(2027, 5, 17)
    assert datas.ajustar(date(2027, 8, 15), "posterior") == date(2027, 8, 16)
    assert datas.ajustar(date(2027, 11, 15), "posterior") == date(2027, 11, 16)  # feriado na segunda


def test_ancora_inss_empresa_antecipa():
    assert datas.ajustar(date(2027, 3, 20), "anterior") == date(2027, 3, 19)
    assert datas.ajustar(date(2027, 6, 20), "anterior") == date(2027, 6, 18)
    assert datas.ajustar(date(2027, 11, 20), "anterior") == date(2027, 11, 19)


def test_ancora_salario_quinto_dia_util_sabado_conta():
    assert datas.nesimo_dia_util(2027, 1, 5, "trabalhista") == date(2027, 1, 7)


def test_ancora_carne_leao_ultimo_dia_util():
    assert datas.ultimo_dia_util(2027, 10) == date(2027, 10, 29)


def test_ajuste_nenhum_nao_mexe():
    assert datas.ajustar(date(2027, 2, 20), "nenhum") == date(2027, 2, 20)


def test_dia_fixo_em_mes_curto():
    assert datas.dia_do_mes(2027, 2, 31) == date(2027, 2, 28)


def test_feriado_local_cadastrado_vira_nao_util():
    extra = {date(2027, 3, 10)}
    assert not datas.e_dia_util(date(2027, 3, 10), "bancario", extra)
    assert datas.ajustar(date(2027, 3, 10), "posterior", "bancario", extra) == date(2027, 3, 11)
