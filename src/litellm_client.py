"""Consulta do orçamento no LiteLLM, somente GET. Nenhuma mensagem de erro inclui a chave."""

from datetime import datetime
from urllib.parse import urlparse

import requests

from modelos import Orcamento, Preco

TEMPO_LIMITE = 30


class ErroLiteLLM(Exception):
    pass


class LiteLLMClient:
    def __init__(self, url: str, chave: str, sessao: requests.Session | None = None):
        self.url = url.rstrip("/")
        endereco = urlparse(self.url)
        if endereco.scheme != "https" and endereco.hostname not in ("localhost", "127.0.0.1"):
            raise ErroLiteLLM("LITELLM_URL precisa usar https.")
        self.sessao = sessao or requests.Session()
        self.sessao.headers.update({"Authorization": f"Bearer {chave}"})

    def _consultar(self, caminho: str) -> requests.Response:
        try:
            resposta = self.sessao.get(f"{self.url}{caminho}", timeout=TEMPO_LIMITE, allow_redirects=False)
        except requests.RequestException as erro:
            raise ErroLiteLLM(
                f"Não foi possível acessar o LiteLLM ({type(erro).__name__}). Confira a rede ou a VPN."
            ) from None
        if resposta.status_code == 401:
            raise ErroLiteLLM("Chave do LiteLLM inválida ou expirada (401).")
        if resposta.status_code == 403:
            raise ErroLiteLLM("A chave não tem permissão para esta consulta (403).")
        if resposta.status_code != 200:
            raise ErroLiteLLM(f"Resposta inesperada do LiteLLM: HTTP {resposta.status_code}.")
        return resposta

    def precos(self) -> dict[str, Preco]:
        """Preço por token de cada modelo liberado (`/model/info`)."""
        resposta = self._consultar("/model/info")
        try:
            precos = {}
            for modelo in resposta.json()["data"]:
                info = modelo.get("model_info") or {}
                entrada, saida = info.get("input_cost_per_token"), info.get("output_cost_per_token")
                if not entrada and not saida:
                    continue
                cache = info.get("cache_read_input_token_cost")
                escrita = info.get("cache_creation_input_token_cost")
                precos.setdefault(
                    modelo["model_name"],
                    Preco(
                        float(entrada or 0),
                        float(saida or 0),
                        float(entrada or 0) if cache is None else float(cache),
                        float(entrada or 0) if escrita is None else float(escrita),
                    ),
                )
            return precos
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ErroLiteLLM("Lista de preços do LiteLLM em formato inesperado.") from None

    def orcamento(self) -> Orcamento:
        """Orçamento da própria chave (`/key/info`). Não chama modelo, não gera custo."""
        resposta = self._consultar("/key/info")
        try:
            info = resposta.json()["info"]
            limite, renova = info.get("max_budget"), info.get("budget_reset_at")
            return Orcamento(
                gasto=float(info["spend"]),
                limite=None if limite is None else float(limite),
                duracao=info.get("budget_duration"),
                renova_em=datetime.fromisoformat(renova.replace("Z", "+00:00")) if renova else None,
            )
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ErroLiteLLM("Resposta do LiteLLM em formato inesperado. Confira LITELLM_URL.") from None
