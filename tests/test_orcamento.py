from datetime import datetime, timezone

import pytest
import requests

from calculos import dolares, inicio_do_ciclo, situacao_orcamento
from litellm_client import ErroLiteLLM, LiteLLMClient
from modelos import Orcamento


def utc(mes, dia, hora=0, ano=2030):
    return datetime(ano, mes, dia, hora, tzinfo=timezone.utc)


def test_ciclo_mensal_comeca_no_dia_1_e_os_demais_recuam_a_duracao():
    assert inicio_do_ciclo(utc(3, 1), "30d") == utc(2, 1)
    assert inicio_do_ciclo(utc(3, 20), "7d") == utc(3, 13)
    assert inicio_do_ciclo(utc(3, 20), "") is None


def test_previsao_de_esgotamento_antes_da_renovacao():
    dados = situacao_orcamento(Orcamento(100.0, 200.0, "30d", utc(5, 1)), utc(4, 11))
    assert dados["saldo"] == 100
    assert dados["nivel"] == "ok"
    assert dados["inicio_ciclo"] == utc(4, 1)
    assert (dados["dias_decorridos"], dados["dias_restantes"]) == (10, 20)
    assert dados["media_diaria"] == pytest.approx(10)
    assert dados["esgota_em"] == utc(4, 21)
    assert dados["gasto_previsto"] == pytest.approx(300)
    assert dados["por_dia_ate_renovar"] == pytest.approx(5)


@pytest.mark.parametrize("gasto, nivel", [(79.0, "ok"), (80.0, "aviso"), (100.0, "esgotado"), (100.1, "esgotado")])
def test_niveis_de_alerta(gasto, nivel):
    dados = situacao_orcamento(Orcamento(gasto, 100.0, "30d", utc(5, 1)), utc(4, 11))
    assert dados["nivel"] == nivel


def test_sem_limite_e_sem_renovacao_nao_inventa_valores():
    dados = situacao_orcamento(Orcamento(5.0), utc(4, 11))
    assert all(valor is None for valor in dados.values())


def test_formato_em_dolar():
    assert dolares(1234.5) == "US$ 1.234,50"
    assert dolares(-0.11) == "-US$ 0,11"


class SessaoFalsa:
    def __init__(self, status=200, corpo=None, erro=None):
        self.headers, self.status, self.corpo, self.erro = {}, status, corpo, erro
        self.chamadas = []

    def get(self, url, **opcoes):
        self.chamadas.append((url, opcoes))
        if self.erro:
            raise self.erro
        resposta = requests.Response()
        resposta.status_code = self.status
        resposta.json = lambda: self.corpo
        return resposta


def cliente(sessao):
    return LiteLLMClient("https://litellm.exemplo", "chave-ficticia", sessao)


def test_le_o_orcamento_da_propria_chave():
    info = {"spend": 12.5, "max_budget": 50.0, "budget_duration": "30d", "budget_reset_at": "2030-05-01T00:00:00Z"}
    sessao = SessaoFalsa(corpo={"info": info})
    assert cliente(sessao).orcamento() == Orcamento(12.5, 50.0, "30d", utc(5, 1))
    url, opcoes = sessao.chamadas[0]
    assert url == "https://litellm.exemplo/key/info"
    assert opcoes["allow_redirects"] is False


@pytest.mark.parametrize(
    "sessao",
    [
        SessaoFalsa(status=401),
        SessaoFalsa(status=403),
        SessaoFalsa(status=500),
        SessaoFalsa(corpo={"outra": 1}),
        SessaoFalsa(erro=requests.ConnectionError("chave-ficticia")),
    ],
)
def test_erros_nao_mostram_a_chave(sessao):
    with pytest.raises(ErroLiteLLM) as erro:
        cliente(sessao).orcamento()
    assert "chave-ficticia" not in str(erro.value)


def test_exige_https():
    with pytest.raises(ErroLiteLLM):
        LiteLLMClient("http://litellm.exemplo", "chave-ficticia")
