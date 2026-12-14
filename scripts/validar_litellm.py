#!/usr/bin/env python3
"""Verifica quais consultas de consumo a sua chave do LiteLLM pode fazer.

Somente GET, sem chamada a modelo (não gera custo). A chave vem de UNESP_API_KEY.
A saída mostra status, nomes de campos e tipos, mais os números do orçamento.
Não mostra chave, e-mail, nomes nem o corpo de erros, e pode ser compartilhada.

    python scripts/validar_litellm.py
"""

import os
import sys
from datetime import date, timedelta
from urllib.parse import urlparse

import requests

# nesses campos as chaves do dicionário são dados (modelos, hashes), não nomes de campo
DINAMICOS = {
    "models", "model_groups", "mcp_servers", "providers", "api_keys", "endpoints", "entities",
    "model_spend", "model_max_budget", "model_max_budget_usage", "metadata",
}
ORCAMENTO = ("spend", "max_budget", "soft_budget", "budget_duration", "budget_reset_at")


def estrutura(valor, nome="", nivel=1):
    recuo = "  " * nivel
    if isinstance(valor, list):
        print(f"{recuo}{nome}: lista com {len(valor)} item(ns)")
        if valor:
            estrutura(valor[0], "[0]", nivel + 1)
    elif isinstance(valor, dict):
        if nome in DINAMICOS:
            print(f"{recuo}{nome}: {len(valor)} entrada(s)")
            if valor:
                estrutura(next(iter(valor.values())), "<uma entrada>", nivel + 1)
            return
        print(f"{recuo}{nome}:")
        for campo, conteudo in valor.items():
            estrutura(conteudo, campo, nivel + 1)
    else:
        print(f"{recuo}{nome}: {type(valor).__name__}")


def consultar(url: str, chave: str, caminho: str, **parametros):
    print(f"\nGET {caminho}")
    try:
        resposta = requests.get(
            f"{url}{caminho}",
            params=parametros,
            headers={"Authorization": f"Bearer {chave}"},
            timeout=60,
            allow_redirects=False,
        )
    except requests.RequestException as erro:
        print(f"  falhou ({type(erro).__name__}). Confira a rede ou a VPN.")
        return None
    print(f"  HTTP {resposta.status_code}")
    if resposta.status_code != 200:
        return None
    try:
        corpo = resposta.json()
    except ValueError:
        print("  a resposta não é JSON")
        return None
    estrutura(corpo, "resposta")
    return corpo


def main() -> int:
    chave = os.environ.get("UNESP_API_KEY")
    url = os.environ.get("LITELLM_URL", "https://llm.tools.unesp.br").rstrip("/")
    if not chave:
        print("Defina a variável de ambiente UNESP_API_KEY e abra um novo terminal.")
        return 1
    endereco = urlparse(url)
    if endereco.scheme != "https" and endereco.hostname not in ("localhost", "127.0.0.1"):
        print("LITELLM_URL precisa usar https.")
        return 1

    info = (consultar(url, chave, "/key/info") or {}).get("info") or {}
    if info:
        print("\n  Orçamento da chave:")
        for campo in ORCAMENTO:
            print(f"    {campo} = {info.get(campo)}")

    periodo = {"start_date": (date.today() - timedelta(days=6)).isoformat(), "end_date": date.today().isoformat()}
    usuario = {"user_id": info["user_id"]} if info.get("user_id") else {}
    consultar(url, chave, "/model/info")
    consultar(url, chave, "/user/info", **usuario)
    consultar(url, chave, "/user/daily/activity", **periodo, **usuario)
    consultar(url, chave, "/spend/logs", **periodo, **usuario, summarize="true")
    return 0


if __name__ == "__main__":
    sys.exit(main())
