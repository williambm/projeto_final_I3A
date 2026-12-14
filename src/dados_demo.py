"""Dados fictícios do modo demonstração. Não usa rede nem token."""

import random
from datetime import date, datetime, timedelta, timezone

from calculos import dias_do_periodo
from modelos import Atividade, Item, Lancamento, Orcamento, Preco, Uso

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


def orcamento(agora: datetime) -> Orcamento:
    """Ciclo mensal com gasto acima do ritmo, para mostrar a previsão de esgotamento."""
    agora = agora.astimezone(timezone.utc)
    inicio = agora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    renova = (inicio + timedelta(days=32)).replace(day=1)
    gasto = min(9.0 * agora.day, 200.0)
    return Orcamento(gasto=gasto, limite=200.0, duracao="30d", renova_em=renova)


PRECOS = {
    "modelo-grande": Preco(5e-6, 30e-6, 0.5e-6, 6e-6),
    "modelo-rapido": Preco(1e-6, 6e-6, 0.1e-6, 1.2e-6),
    "modelo-review": Preco(2e-6, 8e-6, 0.2e-6, 2e-6),
}


def usos(inicio: date, fim: date) -> list[Uso]:
    """Consumo fictício de tokens. O mesmo dia gera sempre os mesmos dados."""
    lista = []
    for dia in dias_do_periodo(inicio, fim):
        if dia.weekday() >= 5:
            continue
        sorteio = random.Random(dia.toordinal() * 7)
        for numero in range(sorteio.randint(1, 3)):
            modelo = sorteio.choice(["modelo-grande", "modelo-grande", "modelo-rapido", "modelo-review"])
            projeto = sorteio.choice(["portal-exemplo", "api-ficticia", "infra-teste"])
            for _ in range(sorteio.randint(3, 15)):
                entrada = sorteio.randint(20_000, 120_000)
                saida = sorteio.randint(300, 4_000)
                lista.append(Uso(dia, modelo, projeto, f"{dia}-{numero}", entrada,
                                 int(entrada * sorteio.uniform(0.6, 0.95)), 0, saida, saida // 3))
    return lista
