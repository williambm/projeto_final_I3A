"""Somas, meta e pendências. Sem rede e sem interface."""

from collections import defaultdict
from datetime import date, timedelta

from modelos import Atividade, Lancamento

SEM_TASK = "(sem task)"
OUTRAS = "Outras"


def duracao(segundos: int) -> str:
    sinal = "-" if segundos < 0 else ""
    horas, resto = divmod(abs(int(segundos)), 3600)
    return f"{sinal}{horas}h {resto // 60:02d}min"


def dias_do_periodo(inicio: date, fim: date) -> list[date]:
    return [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]


def meta_do_dia(dia: date, meta_segundos: int) -> int:
    return 0 if dia.weekday() >= 5 else meta_segundos


def total_por_dia(lancamentos: list[Lancamento], inicio: date, fim: date) -> dict[date, int]:
    totais = {dia: 0 for dia in dias_do_periodo(inicio, fim)}
    for item in lancamentos:
        if item.dia in totais:
            totais[item.dia] += item.segundos
    return totais


def resumo(lancamentos: list[Lancamento], inicio: date, fim: date, meta_segundos: int) -> dict:
    totais = total_por_dia(lancamentos, inicio, fim)
    lancado = sum(totais.values())
    meta = sum(meta_do_dia(dia, meta_segundos) for dia in totais)
    abaixo = sum(1 for dia, total in totais.items() if total < meta_do_dia(dia, meta_segundos))
    return {"lancado": lancado, "meta": meta, "saldo": lancado - meta, "dias_abaixo": abaixo}


def _chave(lancamento: Lancamento) -> tuple:
    return lancamento.item.chave if lancamento.item else (lancamento.projeto, "", "")


def rotulo(lancamento: Lancamento) -> str:
    item = lancamento.item
    if item is None:
        return f"{lancamento.projeto.split('/')[-1]} {SEM_TASK}"
    titulo = item.titulo if len(item.titulo) <= 40 else item.titulo[:39] + "…"
    return f"{item.projeto.split('/')[-1]}{item.marca}{item.iid} {titulo}".strip()


def barras_por_task(lancamentos: list[Lancamento], maximo: int = 10) -> list[tuple[date, str, int]]:
    """Retorna (dia, task, segundos). As menores além de `maximo` viram "Outras"."""
    nomes: dict[tuple, str] = {}
    por_task: dict[tuple, int] = defaultdict(int)
    for item in lancamentos:
        chave = _chave(item)
        if chave not in nomes:
            nome = rotulo(item)
            # nomes iguais em projetos diferentes não podem se misturar
            if nome in nomes.values():
                nome = f"{nome} [{item.projeto}]"
            nomes[chave] = nome
        por_task[chave] += item.segundos

    maiores = set(sorted(por_task, key=lambda k: (-por_task[k], k))[:maximo])
    somas: dict[tuple[date, str], int] = defaultdict(int)
    for item in lancamentos:
        chave = _chave(item)
        somas[(item.dia, nomes[chave] if chave in maiores else OUTRAS)] += item.segundos
    return [(dia, nome, segundos) for (dia, nome), segundos in sorted(somas.items())]


def total_por_projeto(lancamentos: list[Lancamento]) -> dict[str, int]:
    """Somente projetos com saldo positivo, do maior para o menor."""
    totais: dict[str, int] = defaultdict(int)
    for item in lancamentos:
        totais[item.projeto] += item.segundos
    return dict(sorted(((p, t) for p, t in totais.items() if t > 0), key=lambda par: -par[1]))


def pendencias(atividades: list[Atividade], lancamentos: list[Lancamento]) -> list[Atividade]:
    """Atividades sem hora lançada na mesma task no mesmo dia, sem repetição."""
    segundos: dict[tuple, int] = defaultdict(int)
    for item in lancamentos:
        if item.item:
            segundos[(item.dia, item.item.chave)] += item.segundos

    vistas: dict[tuple, Atividade] = {}
    for atividade in atividades:
        chave = (atividade.dia, atividade.item.chave)
        if segundos.get(chave, 0) > 0:
            continue
        if chave not in vistas or (atividade.item.titulo and not vistas[chave].item.titulo):
            vistas[chave] = atividade
    return [vistas[chave] for chave in sorted(vistas)]
