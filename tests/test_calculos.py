from datetime import date

import calculos
from modelos import Atividade, Item, Lancamento

QUI, SEX, SAB = date(2026, 12, 10), date(2026, 12, 11), date(2026, 12, 12)
H = 3600
TASK = Item("demo/a", "#", "1", "Tarefa um")
OUTRA = Item("demo/b", "#", "1", "Tarefa um")


def lanc(dia, segundos, item=TASK):
    return Lancamento(dia, segundos, item.projeto, item)


def test_duracao():
    assert calculos.duracao(5400) == "1h 30min"
    assert calculos.duracao(-3600) == "-1h 00min"


def test_total_do_dia_com_lancamento_negativo():
    totais = calculos.total_por_dia([lanc(QUI, 2 * H), lanc(QUI, -H)], QUI, SEX)
    assert totais == {QUI: H, SEX: 0}


def test_fim_de_semana_tem_meta_zero():
    r = calculos.resumo([lanc(SEX, 6 * H)], SEX, SAB, 8 * H)
    assert r == {"lancado": 6 * H, "meta": 8 * H, "saldo": -2 * H, "dias_abaixo": 1}


def test_projetos_com_mesmo_nome_de_task_nao_se_misturam():
    barras = calculos.barras_por_task([lanc(QUI, H), lanc(QUI, H, Item("x/a", "#", "1", "Tarefa um"))])
    assert len({nome for _, nome, _ in barras}) == 2


def test_agrupa_as_menores_em_outras():
    itens = [lanc(QUI, (20 - n) * 60, Item("demo/a", "#", str(n), "t")) for n in range(12)]
    barras = calculos.barras_por_task(itens)
    assert len(barras) == 11
    assert sum(s for _, _, s in barras) == sum(i.segundos for i in itens)
    assert [s for _, nome, s in barras if nome == calculos.OUTRAS] == [(10 + 9) * 60]


def test_pizza_soma_todas_as_horas_por_projeto():
    totais = calculos.total_por_projeto([lanc(QUI, H), lanc(SEX, 3 * H, OUTRA)])
    assert totais == {"demo/b": 3 * H, "demo/a": H}


def test_pendencia_somente_sem_hora_no_dia_e_sem_repetir():
    atividades = [Atividade(QUI, TASK), Atividade(SEX, TASK), Atividade(SEX, TASK)]
    assert calculos.pendencias(atividades, [lanc(QUI, H)]) == [Atividade(SEX, TASK)]


def test_lancamento_anulado_continua_pendente():
    atividades = [Atividade(QUI, TASK)]
    assert calculos.pendencias(atividades, [lanc(QUI, H), lanc(QUI, -H)]) == atividades
