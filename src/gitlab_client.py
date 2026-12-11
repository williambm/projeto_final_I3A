"""Consultas ao GitLab, somente leitura. Nenhuma mensagem de erro inclui o token."""

import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse

import requests

from modelos import Atividade, Item, Lancamento

FUSO = timezone(timedelta(hours=-3))  # Brasília, sem horário de verão
TEMPO_LIMITE = 30

CONSULTA_USUARIO = "query { currentUser { username } }"

CONSULTA_TIMELOGS = """
query($usuario: String!, $inicio: Time!, $fim: Time!, $depois: String) {
  timelogs(username: $usuario, startTime: $inicio, endTime: $fim, first: 100, after: $depois) {
    pageInfo { hasNextPage endCursor }
    nodes {
      timeSpent
      spentAt
      summary
      project { id fullPath webUrl }
      issue { iid title webUrl }
      mergeRequest { iid title webUrl }
    }
  }
}
"""


class ErroGitLab(Exception):
    pass


def dia_local(texto: str) -> date:
    return datetime.fromisoformat(texto.replace("Z", "+00:00")).astimezone(FUSO).date()


class GitLabClient:
    def __init__(self, url: str, token: str, sessao: requests.Session | None = None):
        self.url = url.rstrip("/")
        endereco = urlparse(self.url)
        if endereco.scheme != "https" and endereco.hostname not in ("localhost", "127.0.0.1"):
            raise ErroGitLab("GITLAB_URL precisa usar https.")
        self.sessao = sessao or requests.Session()
        self.sessao.headers.update({"Authorization": f"Bearer {token}"})

    def _enviar(self, metodo: str, caminho: str, **opcoes) -> requests.Response:
        try:
            resposta = self.sessao.request(
                metodo, f"{self.url}{caminho}", timeout=TEMPO_LIMITE, allow_redirects=False, **opcoes
            )
        except requests.RequestException as erro:
            raise ErroGitLab(
                f"Não foi possível acessar o GitLab ({type(erro).__name__}). Confira a rede ou a VPN."
            ) from None
        if resposta.status_code == 401:
            raise ErroGitLab("Token inválido ou expirado (401).")
        if resposta.status_code == 403:
            raise ErroGitLab("Sem permissão (403). O token precisa do escopo read_api.")
        if resposta.status_code != 200:
            raise ErroGitLab(f"Resposta inesperada do GitLab: HTTP {resposta.status_code}.")
        return resposta

    def _json(self, resposta: requests.Response):
        try:
            return resposta.json()
        except ValueError:
            raise ErroGitLab("A resposta não é JSON. Confira o valor de GITLAB_URL.") from None

    def _graphql(self, consulta: str, variaveis: dict | None = None) -> dict:
        # POST é exigido pelo GraphQL; as consultas deste módulo são somente de leitura
        corpo = self._json(
            self._enviar("POST", "/api/graphql", json={"query": consulta, "variables": variaveis or {}})
        )
        if corpo.get("errors"):
            mensagens = "; ".join(e.get("message", "?") for e in corpo["errors"])
            raise ErroGitLab(f"O GitLab recusou a consulta: {mensagens}")
        return corpo["data"]

    def usuario(self) -> str:
        nome = (self._graphql(CONSULTA_USUARIO).get("currentUser") or {}).get("username")
        if not nome:
            raise ErroGitLab("O token não foi aceito: nenhum usuário identificado.")
        return nome

    def timelogs(self, usuario: str, inicio: date, fim: date) -> tuple[list[Lancamento], dict]:
        """Retorna os lançamentos e os projetos vistos, indexados pelo ID numérico."""
        variaveis = {
            "usuario": usuario,
            "inicio": datetime.combine(inicio, datetime.min.time(), FUSO).isoformat(),
            "fim": datetime.combine(fim, datetime.max.time(), FUSO).isoformat(),
            "depois": None,
        }
        lancamentos, projetos = [], {}
        while True:
            pagina = self._graphql(CONSULTA_TIMELOGS, variaveis)["timelogs"]
            for no in pagina["nodes"]:
                projeto = no.get("project") or {}
                caminho = projeto.get("fullPath") or "(projeto desconhecido)"
                if projeto.get("id"):
                    numero = int(str(projeto["id"]).rsplit("/", 1)[-1])
                    projetos[numero] = (caminho, projeto.get("webUrl") or "")
                alvo, marca = (no["issue"], "#") if no.get("issue") else (no.get("mergeRequest"), "!")
                item = None
                if alvo:
                    item = Item(caminho, marca, str(alvo["iid"]), alvo.get("title") or "", alvo.get("webUrl") or "")
                lancamentos.append(
                    Lancamento(dia_local(no["spentAt"]), no["timeSpent"], caminho, item, no.get("summary") or "")
                )
            if not pagina["pageInfo"]["hasNextPage"]:
                return lancamentos, projetos
            variaveis["depois"] = pagina["pageInfo"]["endCursor"]

    def _eventos(self, inicio: date, fim: date) -> list[dict]:
        # `after` e `before` são exclusivos e em UTC; a folga é filtrada depois pelo dia local
        parametros = {
            "after": (inicio - timedelta(days=2)).isoformat(),
            "before": (fim + timedelta(days=2)).isoformat(),
            "per_page": 100,
            "page": 1,
        }
        eventos = []
        while True:
            resposta = self._enviar("GET", "/api/v4/events", params=dict(parametros))
            eventos.extend(self._json(resposta))
            proxima = resposta.headers.get("X-Next-Page")
            if not proxima:
                return eventos
            parametros["page"] = int(proxima)

    def _projeto(self, numero: int) -> tuple[str, str]:
        try:
            dados = self._json(self._enviar("GET", f"/api/v4/projects/{numero}", params={"simple": "true"}))
        except ErroGitLab:
            return f"projeto {numero}", ""
        return dados.get("path_with_namespace") or f"projeto {numero}", dados.get("web_url") or ""

    def atividades(self, inicio: date, fim: date, projetos: dict) -> list[Atividade]:
        projetos = dict(projetos)
        atividades = []
        for evento in self._eventos(inicio, fim):
            dia = dia_local(evento["created_at"])
            numero = evento.get("project_id")
            if not (inicio <= dia <= fim) or not numero:
                continue
            for marca, iid, titulo in referencias(evento):
                if numero not in projetos:
                    projetos[numero] = self._projeto(numero)
                caminho, web = projetos[numero]
                area = "issues" if marca == "#" else "merge_requests"
                url = f"{web}/-/{area}/{iid}" if web else ""
                atividades.append(Atividade(dia, Item(caminho, marca, iid, titulo, url)))
        return atividades


def referencias(evento: dict) -> list[tuple[str, str, str]]:
    """Tasks e merge requests citados por um evento: (marca, iid, título)."""
    push = evento.get("push_data")
    if push:
        # um push não aponta para a task: usa "#12" no commit ou o branch "12-descricao"
        numeros = set(re.findall(r"(?<![\w/])#(\d+)\b", push.get("commit_title") or ""))
        branch = re.match(r"(?:[\w.]+/)?(\d+)-", push.get("ref") or "")
        if branch:
            numeros.add(branch.group(1))
        return [("#", numero, "") for numero in sorted(numeros)]

    titulo = evento.get("target_title") or ""
    nota = evento.get("note")
    if nota:
        tipo, iid = nota.get("noteable_type"), nota.get("noteable_iid")
    else:
        tipo, iid = evento.get("target_type"), evento.get("target_iid")
    marca = {"Issue": "#", "WorkItem": "#", "MergeRequest": "!"}.get(tipo)
    return [(marca, str(iid), titulo)] if marca and iid else []
