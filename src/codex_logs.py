"""Lê o consumo de tokens nos registros locais do Codex, somente leitura.

Os arquivos contêm as conversas. Daqui só saem data, modelo, nome da pasta do
projeto, identificador da sessão e contagens de tokens.
"""

import json
from datetime import date, datetime
from pathlib import Path

from gitlab_client import FUSO
from modelos import Uso


def arquivos(pasta: Path, inicio: date):
    for nome in ("sessions", "archived_sessions"):
        for arquivo in sorted((pasta / nome).rglob("*.jsonl")):
            # arquivo sem alteração desde antes do período não tem uso nele
            if datetime.fromtimestamp(arquivo.stat().st_mtime, FUSO).date() >= inicio:
                yield arquivo


def ler_usos(pasta: Path, inicio: date, fim: date, provedor: str) -> list[Uso]:
    usos, vistos = [], set()
    for arquivo in arquivos(pasta, inicio):
        try:
            usos.extend(_ler_arquivo(arquivo, provedor, vistos))
        except OSError:
            continue
    return [u for u in usos if inicio <= u.dia <= fim]


def _ler_arquivo(arquivo: Path, provedor: str, vistos: set):
    sessao = None
    modelo = "(não informado)"
    with open(arquivo, encoding="utf-8", errors="replace") as linhas:
        for linha in linhas:
            # evita interpretar as linhas de conversa, que são a maior parte
            if not any(marca in linha for marca in ("session_meta", "turn_context", "token_count")):
                continue
            try:
                registro = json.loads(linha)
                tipo, dados = registro.get("type"), registro.get("payload")
                if tipo == "session_meta" and sessao is None:
                    if dados.get("model_provider") != provedor:
                        return
                    projeto = str(dados.get("cwd") or "").replace("\\", "/").rstrip("/").split("/")[-1]
                    sessao = (str(dados.get("id") or arquivo.stem), projeto or "(sem pasta)")
                elif tipo == "turn_context":
                    modelo = dados.get("model") or modelo
                elif tipo == "event_msg" and dados.get("type") == "token_count" and sessao:
                    info = dados.get("info") or {}
                    total, ultimo = info.get("total_token_usage"), info.get("last_token_usage")
                    if not total or not ultimo:
                        continue
                    # o Codex repete o evento, e uma sessão derivada copia o histórico da original
                    chave = (tuple(sorted(total.items())), tuple(sorted(ultimo.items())))
                    if chave in vistos:
                        continue
                    vistos.add(chave)
                    momento = datetime.fromisoformat(registro["timestamp"].replace("Z", "+00:00"))
                    yield Uso(
                        momento.astimezone(FUSO).date(),
                        modelo,
                        sessao[1],
                        sessao[0],
                        int(ultimo.get("input_tokens") or 0),
                        int(ultimo.get("cached_input_tokens") or 0),
                        int(ultimo.get("cache_write_input_tokens") or 0),
                        int(ultimo.get("output_tokens") or 0),
                        int(ultimo.get("reasoning_output_tokens") or 0),
                    )
            except (ValueError, KeyError, TypeError, AttributeError):
                continue  # linha incompleta ou de outro formato
