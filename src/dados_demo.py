"""Dados fictícios do modo demonstração. Não usa rede nem token."""

import random
from datetime import date

from calculos import dias_do_periodo
from modelos import Atividade, Item, Lancamento

TASKS = [
    Item("demo/portal-exemplo", "#", "12", "Ajustar tela de cadastro"),
    Item("demo/portal-exemplo", "#", "15", "Corrigir relatório mensal"),
    Item("demo/api-ficticia", "#", "7", "Criar rota de consulta"),
    Item("demo/api-ficticia", "!", "3", "Revisão da rota de consulta"),
    Item("demo/infra-teste", "#", "4", "Atualizar dependências"),
]


def gerar(inicio: date, fim: date) -> tuple[list[Lancamento], list[Atividade]]:
    """O mesmo dia gera sempre os mesmos dados."""
    lancamentos, atividades = [], []
    for dia in dias_do_periodo(inicio, fim):
        if dia.weekday() >= 5:
            continue
        sorteio = random.Random(dia.toordinal())
        escolhidas = sorteio.sample(TASKS, 4)
        for task in escolhidas[:3]:
            segundos = sorteio.choice([3600, 5400, 7200, 9000, 10800])
            lancamentos.append(Lancamento(dia, segundos, task.projeto, task, "Lançamento fictício"))
        atividades.append(Atividade(dia, escolhidas[0]))
        atividades.append(Atividade(dia, escolhidas[3]))  # teve atividade e ficou sem hora
    return lancamentos, atividades
