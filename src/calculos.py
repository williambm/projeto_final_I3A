"""Somas, meta, pendências e orçamento de IA. Sem rede e sem interface."""

from collections import defaultdict
from datetime import date, datetime, timedelta

from modelos import Atividade, Lancamento, Orcamento, Preco, Uso

SEM_TASK = "(sem task)"
OUTRAS = "Outras"
AVISO_ORCAMENTO = 0.8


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


def dolares(valor: float) -> str:
    texto = f"{abs(valor):,.2f}".translate(str.maketrans(",.", ".,"))
    return f"{'-' if valor < 0 else ''}US$ {texto}"


def inicio_do_ciclo(renova_em: datetime, duracao_ciclo: str) -> datetime | None:
    """Estimativa: o LiteLLM informa quando renova, mas não quando o ciclo começou."""
    unidades = {"s": "seconds", "m": "minutes", "h": "hours", "d": "days"}
    numero, unidade = duracao_ciclo[:-1], duracao_ciclo[-1:]
    meia_noite_dia_1 = renova_em.day == 1 and renova_em.time() == datetime.min.time()
    # ciclos mensais renovam no dia 1, mesmo quando o mês não tem 30 dias
    if duracao_ciclo in ("30d", "1mo") and meia_noite_dia_1:
        return (renova_em - timedelta(days=1)).replace(day=1)
    if not numero.isdigit() or unidade not in unidades or not int(numero):
        return None
    return renova_em - timedelta(**{unidades[unidade]: int(numero)})


def situacao_orcamento(orcamento: Orcamento, agora: datetime) -> dict:
    """Saldo, ritmo e previsão. O que não dá para calcular fica None."""
    limite, gasto, renova = orcamento.limite, orcamento.gasto, orcamento.renova_em
    dados = dict.fromkeys(
        (
            "saldo", "fracao", "nivel", "media_diaria", "esgota_em", "gasto_previsto", "por_dia_ate_renovar",
            "inicio_ciclo", "dias_decorridos", "dias_restantes",
        )
    )
    if limite is not None:
        dados["saldo"] = limite - gasto
        dados["fracao"] = gasto / limite if limite > 0 else 1.0
        if gasto >= limite:
            dados["nivel"] = "esgotado"
        elif dados["fracao"] >= AVISO_ORCAMENTO:
            dados["nivel"] = "aviso"
        else:
            dados["nivel"] = "ok"

    if renova is None or renova <= agora:
        return dados
    dados["dias_restantes"] = dias_restantes = (renova - agora) / timedelta(days=1)
    if limite is not None:
        dados["por_dia_ate_renovar"] = max(limite - gasto, 0) / max(dias_restantes, 1)

    inicio = inicio_do_ciclo(renova, orcamento.duracao or "")
    if inicio is None or inicio >= agora:
        return dados
    # no primeiro dia do ciclo, poucas horas de uso não são projetadas para o dia todo
    dados["inicio_ciclo"] = inicio
    dados["dias_decorridos"] = max((agora - inicio) / timedelta(days=1), 1)
    media = gasto / dados["dias_decorridos"]
    dados["media_diaria"] = media
    if dados["nivel"] == "esgotado":  # bloqueado: não há gasto a prever
        return dados
    dados["gasto_previsto"] = gasto + media * dias_restantes
    if limite is not None and media > 0 and limite < dados["gasto_previsto"]:
        dados["esgota_em"] = agora + timedelta(days=(limite - gasto) / media)
    return dados


def custo(uso: Uso, precos: dict[str, Preco]) -> float | None:
    """Estimativa em dólar. None quando o modelo não tem preço."""
    preco = precos.get(uso.modelo)
    if preco is None:
        return None
    nova = max(uso.entrada - uso.cache - uso.cache_escrita, 0)
    return (
        nova * preco.entrada
        + uso.cache * preco.cache
        + uso.cache_escrita * preco.cache_escrita
        + uso.saida * preco.saida
    )


def compacto(numero: float) -> str:
    for limite, sufixo in ((1e9, " bi"), (1e6, " mi"), (1e3, " mil")):
        if abs(numero) >= limite:
            return f"{numero / limite:.1f}".replace(".", ",") + sufixo
    return f"{numero:.0f}"


def agrupar(usos: list[Uso], chave, medida) -> dict:
    """Soma `medida` por `chave`, do maior para o menor."""
    totais: dict = defaultdict(float)
    for uso in usos:
        totais[chave(uso)] += medida(uso)
    return dict(sorted(totais.items(), key=lambda par: -par[1]))


def sessoes(usos: list[Uso], medida) -> list[dict]:
    """Uma linha por sessão, da que mais consumiu para a que menos consumiu."""
    grupos: dict[str, list[Uso]] = defaultdict(list)
    for uso in usos:
        grupos[uso.sessao].append(uso)
    linhas = [
        {
            "dia": min(u.dia for u in grupo),
            "projeto": grupo[0].projeto,
            "modelo": next(iter(agrupar(grupo, lambda u: u.modelo, medida))),
            "respostas": len(grupo),
            "tokens": sum(u.tokens for u in grupo),
            "total": sum(medida(u) for u in grupo),
        }
        for grupo in grupos.values()
    ]
    return sorted(linhas, key=lambda linha: -linha["total"])


def ideias(usos: list[Uso], precos: dict[str, Preco]) -> list[str]:
    """Observações sobre o uso. Usa o custo quando todos os modelos têm preço; senão, tokens."""
    if not usos:
        return []
    em_dolar = all(u.modelo in precos for u in usos)

    def medida(uso):
        return custo(uso, precos) if em_dolar else uso.tokens

    def texto(numero):
        return dolares(numero) if em_dolar else f"{compacto(numero)} tokens"

    total = sum(medida(u) for u in usos)
    if total <= 0:
        return []
    frases = []

    por_dia = agrupar(usos, lambda u: u.dia, medida)
    dia, valor = next(iter(por_dia.items()))
    frases.append(f"Dia de maior uso: {dia:%d/%m}, com {texto(valor)} ({valor / total:.0%} do período).")

    por_modelo = agrupar(usos, lambda u: u.modelo, medida)
    modelo, valor = next(iter(por_modelo.items()))
    frases.append(f"O modelo {modelo} concentra {valor / total:.0%} do consumo.")

    if em_dolar and len(por_modelo) > 1:
        usados = {m: precos[m] for m in por_modelo}
        barato = min(usados, key=lambda m: usados[m].entrada + usados[m].saida)
        do_principal = [u for u in usos if u.modelo == modelo]
        outro = sum(custo(u, {modelo: precos[barato]}) for u in do_principal)
        if barato != modelo and outro < valor:
            frases.append(
                f"Os tokens gastos no {modelo} custariam {dolares(outro)} no {barato}, em vez de "
                f"{dolares(valor)}. Vale testar o mais barato em tarefas simples, sabendo que a qualidade muda."
            )

    entrada = sum(u.entrada for u in usos)
    if entrada:
        frases.append(
            f"Cada resposta recebe em média {compacto(entrada / len(usos))} tokens de entrada, "
            f"{sum(u.cache for u in usos) / entrada:.0%} vindos do cache. Conversas longas reenviam o "
            "histórico a cada resposta: comece uma sessão nova ao mudar de assunto."
        )

    lista = sessoes(usos, medida)
    if len(lista) > 3:
        maiores = sum(linha["total"] for linha in lista[:3])
        frases.append(f"As 3 sessões mais pesadas, de {len(lista)}, somam {maiores / total:.0%} do consumo.")

    saida = sum(u.saida for u in usos)
    if saida:
        frases.append(f"{sum(u.raciocinio for u in usos) / saida:.0%} dos tokens de saída são de raciocínio. "
                      "Um esforço de raciocínio menor reduz essa parte.")

    revisao = sum(medida(u) for u in usos if "review" in u.modelo)
    if revisao:
        frases.append(f"A revisão automática do Codex responde por {revisao / total:.0%} do consumo.")
    return frases
