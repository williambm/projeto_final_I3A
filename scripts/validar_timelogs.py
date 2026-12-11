#!/usr/bin/env python3
"""Verifica se o GitLab devolve os apontamentos (/spend) pela consulta GraphQL `timelogs`.

Somente leitura. O token vem da variável de ambiente GITLAB_TOKEN (escopo read_api).
Por padrão a saída não mostra nomes de projetos nem títulos, e pode ser compartilhada.

    python scripts/validar_timelogs.py
    python scripts/validar_timelogs.py --inicio 2026-12-07 --fim 2026-12-11
    python scripts/validar_timelogs.py --detalhes     # mostra dados reais: só para você
"""

import argparse
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse

import requests

FUSO = timezone(timedelta(hours=-3))  # Brasília, sem horário de verão

CONSULTA_USUARIO = "query { currentUser { username } }"

CONSULTA_TIMELOGS = """
query($usuario: String!, $inicio: Time!, $fim: Time!, $depois: String) {
  timelogs(username: $usuario, startTime: $inicio, endTime: $fim, first: 100, after: $depois) {
    pageInfo { hasNextPage endCursor }
    nodes {
      timeSpent
      spentAt
      summary
      project { fullPath }
      issue { iid title }
      mergeRequest { iid title }
    }
  }
}
"""


class Falha(Exception):
    pass


def consultar(url: str, token: str, consulta: str, variaveis: dict | None = None) -> dict:
    try:
        resposta = requests.post(
            f"{url}/api/graphql",
            json={"query": consulta, "variables": variaveis or {}},
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
            allow_redirects=False,
        )
    except requests.RequestException as erro:
        raise Falha(f"Não foi possível acessar {url} ({type(erro).__name__}). Confira a rede ou a VPN.")

    if resposta.status_code == 401:
        raise Falha("401: token inválido ou expirado.")
    if resposta.status_code == 403:
        raise Falha("403: o token precisa do escopo read_api.")
    if resposta.status_code != 200:
        raise Falha(f"Resposta inesperada do GitLab: HTTP {resposta.status_code}.")

    try:
        corpo = resposta.json()
    except ValueError:
        raise Falha("A resposta não é JSON. Confira o valor de GITLAB_URL.")

    if corpo.get("errors"):
        mensagens = "; ".join(e.get("message", "?") for e in corpo["errors"])
        raise Falha(f"O GitLab recusou a consulta: {mensagens}")
    return corpo["data"]


def buscar_timelogs(url: str, token: str, usuario: str, inicio: date, fim: date) -> list:
    variaveis = {
        "usuario": usuario,
        "inicio": datetime.combine(inicio, datetime.min.time(), FUSO).isoformat(),
        "fim": datetime.combine(fim, datetime.max.time(), FUSO).isoformat(),
        "depois": None,
    }
    itens = []
    while True:
        pagina = consultar(url, token, CONSULTA_TIMELOGS, variaveis)["timelogs"]
        itens.extend(pagina["nodes"])
        if not pagina["pageInfo"]["hasNextPage"]:
            return itens
        variaveis["depois"] = pagina["pageInfo"]["endCursor"]


def duracao(segundos: int) -> str:
    sinal = "-" if segundos < 0 else ""
    horas, resto = divmod(abs(segundos), 3600)
    return f"{sinal}{horas}h {resto // 60:02d}min"


def dia_de(item: dict) -> date:
    return datetime.fromisoformat(item["spentAt"].replace("Z", "+00:00")).astimezone(FUSO).date()


def imprimir(itens: list, detalhes: bool) -> None:
    por_dia = defaultdict(list)
    for item in itens:
        por_dia[dia_de(item)].append(item)

    for dia in sorted(por_dia):
        do_dia = por_dia[dia]
        total = sum(i["timeSpent"] for i in do_dia)
        print(f"{dia:%d/%m/%Y}  {duracao(total):>10}  ({len(do_dia)} lançamento(s))")
        if detalhes:
            for i in do_dia:
                alvo, marca = (i["issue"], "#") if i.get("issue") else (i.get("mergeRequest"), "!")
                nome = f"{marca}{alvo['iid']} {alvo['title']}" if alvo else "(sem task)"
                projeto = (i.get("project") or {}).get("fullPath", "?")
                print(f"      {duracao(i['timeSpent']):>10}  {projeto}  {nome}")

    print(f"\nTotal: {duracao(sum(i['timeSpent'] for i in itens))} em {len(itens)} lançamento(s).")
    print(f"Em issues: {sum(1 for i in itens if i.get('issue'))} | "
          f"em merge requests: {sum(1 for i in itens if i.get('mergeRequest'))} | "
          f"com descrição: {sum(1 for i in itens if i.get('summary'))}")


def main() -> int:
    hoje = datetime.now(FUSO).date()
    leitor = argparse.ArgumentParser(description="Valida a consulta timelogs do GitLab (somente leitura).")
    leitor.add_argument("--inicio", type=date.fromisoformat, default=hoje - timedelta(days=6))
    leitor.add_argument("--fim", type=date.fromisoformat, default=hoje)
    leitor.add_argument("--detalhes", action="store_true", help="mostra projetos e títulos (dados reais)")
    args = leitor.parse_args()

    token = os.environ.get("GITLAB_TOKEN")
    url = os.environ.get("GITLAB_URL", "https://git.unesp.br").rstrip("/")
    if not token:
        print("Defina a variável de ambiente GITLAB_TOKEN e abra um novo terminal.")
        return 1
    if args.inicio > args.fim:
        print("A data inicial é posterior à final.")
        return 1
    endereco = urlparse(url)
    if endereco.scheme != "https" and endereco.hostname not in ("localhost", "127.0.0.1"):
        print("GITLAB_URL precisa usar https.")
        return 1

    try:
        usuario = (consultar(url, token, CONSULTA_USUARIO).get("currentUser") or {}).get("username")
        if not usuario:
            raise Falha("O token não foi aceito: nenhum usuário identificado.")
        itens = buscar_timelogs(url, token, usuario, args.inicio, args.fim)
    except Falha as falha:
        print(f"FALHOU: {falha}")
        return 1

    print(f"Consulta timelogs OK. Período: {args.inicio:%d/%m/%Y} a {args.fim:%d/%m/%Y}\n")
    if not itens:
        print("Nenhum lançamento no período. Tente um período em que você sabe que lançou horas.")
        return 0
    imprimir(itens, args.detalhes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
