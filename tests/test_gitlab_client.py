from datetime import date

import pytest
import requests

from gitlab_client import ErroGitLab, GitLabClient, referencias

DIA = date(2026, 12, 10)
TOKEN = "token-falso-de-teste"


class Resposta:
    def __init__(self, corpo=None, status=200, cabecalhos=None):
        self.corpo, self.status_code, self.headers = corpo, status, cabecalhos or {}

    def json(self):
        return self.corpo


class Sessao:
    def __init__(self, *respostas):
        self.respostas, self.pedidos, self.headers = list(respostas), [], {}

    def request(self, metodo, url, **opcoes):
        self.pedidos.append((metodo, url))
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


def pagina(segundos, quando, proxima=None):
    no = {
        "timeSpent": segundos, "spentAt": quando, "summary": "",
        "project": {"id": "gid://gitlab/Project/5", "fullPath": "demo/a", "webUrl": "https://x.invalid/demo/a"},
        "issue": {"iid": "1", "title": "Tarefa", "webUrl": "u"}, "mergeRequest": None,
    }
    info = {"hasNextPage": proxima is not None, "endCursor": proxima}
    return Resposta({"data": {"timelogs": {"pageInfo": info, "nodes": [no]}}})


def cliente(*respostas):
    return GitLabClient("https://x.invalid", TOKEN, Sessao(*respostas))


def test_percorre_as_paginas_e_usa_o_dia_de_brasilia():
    c = cliente(pagina(60, "2026-12-10T12:00:00Z", "p2"), pagina(60, "2026-12-11T01:00:00Z"))
    lancamentos, projetos = c.timelogs("demo", DIA, DIA)
    assert [x.dia for x in lancamentos] == [DIA, DIA]
    assert projetos == {5: ("demo/a", "https://x.invalid/demo/a")}


def test_falha_no_meio_da_paginacao_nao_devolve_total_parcial():
    c = cliente(pagina(60, "2026-12-10T12:00:00Z", "p2"), Resposta(status=500))
    with pytest.raises(ErroGitLab):
        c.timelogs("demo", DIA, DIA)


@pytest.mark.parametrize(
    "resposta, trecho",
    [
        (Resposta(status=401), "401"),
        (Resposta(status=403), "read_api"),
        (requests.ConnectionError(f"falha com {TOKEN}"), "VPN"),
        (Resposta({"errors": [{"message": "campo inexistente"}]}), "campo inexistente"),
    ],
)
def test_erros_sao_claros_e_sem_token(resposta, trecho):
    with pytest.raises(ErroGitLab) as erro:
        cliente(resposta).usuario()
    assert trecho in str(erro.value)
    assert TOKEN not in str(erro.value)


def test_recusa_http_fora_do_computador():
    with pytest.raises(ErroGitLab):
        GitLabClient("http://x.invalid", TOKEN)


def test_atividades_usam_so_get_e_montam_o_link():
    eventos = [{"created_at": "2026-12-10T15:00:00Z", "project_id": 5,
                "target_type": "Issue", "target_iid": 2, "target_title": "Outra"}]
    c = cliente(Resposta(eventos))
    [atividade] = c.atividades(DIA, DIA, {5: ("demo/a", "https://x.invalid/demo/a")})
    assert atividade.item.url == "https://x.invalid/demo/a/-/issues/2"
    assert [metodo for metodo, _ in c.sessao.pedidos] == ["GET"]


def test_referencias_de_push_comentario_e_evento_sem_alvo():
    push = {"push_data": {"commit_title": "Ajusta tela #7", "ref": "12-ajuste"}}
    assert referencias(push) == [("#", "12", ""), ("#", "7", "")]
    nota = {"note": {"noteable_type": "MergeRequest", "noteable_iid": 3}, "target_title": "MR"}
    assert referencias(nota) == [("!", "3", "MR")]
    assert referencias({"action_name": "joined"}) == []
