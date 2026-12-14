import socket
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "src" / "app.py")


@pytest.mark.parametrize("periodo", ["Hoje", "Esta semana", "Este mês", "Personalizado"])
def test_demonstracao_funciona_sem_token_e_sem_rede(monkeypatch, periodo):
    conectar = socket.socket.connect

    def sem_rede(soquete, endereco):
        # o próprio Python usa conexão local para criar o loop de eventos no Windows
        if endereco[0] not in ("127.0.0.1", "::1"):
            raise AssertionError("o modo demonstração tentou usar a rede")
        return conectar(soquete, endereco)

    monkeypatch.setattr(socket.socket, "connect", sem_rede)
    monkeypatch.setattr(sys, "argv", ["app.py", "--demo"])
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.sidebar.radio[0].set_value(periodo).run()
    assert not app.exception
    horas, consumo = app.tabs
    assert not horas.error
    assert len(horas.metric) == 4
    assert len(consumo.metric) == 10
    assert consumo.expander[0].label == "Como esses valores são calculados"
    assert "fictícios" in consumo.expander[0].markdown[0].value


def test_sem_token_explica_como_definir(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["app.py"])
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    assert "GITLAB_TOKEN" in app.error[0].value
    assert not app.text_input


def test_sem_chave_do_litellm_nao_afeta_as_horas(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["app.py"])
    app = AppTest.from_file(APP, default_timeout=60).run()
    consumo = app.tabs[1]
    assert not app.exception
    assert "UNESP_API_KEY" in consumo.error[0].value
    assert not consumo.metric
    assert "Nenhum uso do Codex" in consumo.warning[0].value
