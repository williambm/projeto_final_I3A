import json
from datetime import date

import pytest

import calculos
from codex_logs import ler_usos
from litellm_client import LiteLLMClient
from modelos import Preco, Uso
from test_orcamento import SessaoFalsa

PRECOS = {"caro": Preco(10.0, 20.0, 1.0, 12.0), "barato": Preco(1.0, 2.0, 0.1, 1.2)}


def uso(modelo="caro", entrada=100, cache=40, saida=10, dia=date(2020, 4, 2), sessao="s1"):
    return Uso(dia, modelo, "projeto-ficticio", sessao, entrada, cache, 0, saida, 5)


def test_custo_separa_cache_da_entrada_nova():
    assert calculos.custo(uso(), PRECOS) == 60 * 10 + 40 * 1 + 10 * 20
    assert calculos.custo(uso("sem-preco"), PRECOS) is None


def test_agrupa_e_ordena_por_sessao():
    usos = [uso(sessao="pequena", entrada=50, cache=0), uso(sessao="grande"), uso(sessao="grande")]
    lista = calculos.sessoes(usos, lambda u: u.tokens)
    assert [(s["respostas"], s["tokens"]) for s in lista] == [(2, 220), (1, 60)]


def test_ideias_compara_com_o_modelo_mais_barato():
    frases = " ".join(calculos.ideias([uso(), uso("barato", entrada=10, cache=0)], PRECOS))
    assert "no barato" in frases
    assert calculos.ideias([], PRECOS) == []


def evento(total, ultimo, hora="2020-04-02T15:00:00Z"):
    contagem = lambda n: {"input_tokens": n, "cached_input_tokens": 0, "output_tokens": 1, "total_tokens": n + 1}
    info = {"total_token_usage": contagem(total), "last_token_usage": contagem(ultimo)}
    return {"timestamp": hora, "type": "event_msg", "payload": {"type": "token_count", "info": info}}


def gravar(pasta, nome, provedor, *registros):
    destino = pasta / "sessions" / "2020" / "04"
    destino.mkdir(parents=True, exist_ok=True)
    meta = {"type": "session_meta", "payload": {"id": nome, "model_provider": provedor, "cwd": "C:\\x\\meu-projeto"}}
    contexto = {"type": "turn_context", "payload": {"model": "caro"}}
    linhas = [json.dumps(r) for r in (meta, contexto, *registros)] + ["{linha quebrada token_count"]
    (destino / f"{nome}.jsonl").write_text("\n".join(linhas), encoding="utf-8")


def test_le_registros_sem_contar_repeticoes(tmp_path):
    gravar(tmp_path, "a", "UNESP", evento(10, 10), evento(10, 10), evento(30, 20))
    gravar(tmp_path, "b-derivada", "UNESP", evento(10, 10), evento(70, 40, "2020-04-03T01:00:00Z"))
    gravar(tmp_path, "outro", "azure", evento(99, 99))
    usos = ler_usos(tmp_path, date(2020, 4, 1), date(2020, 4, 30), "UNESP")
    assert sorted(u.entrada for u in usos) == [10, 20, 40]
    assert {u.projeto for u in usos} == {"meu-projeto"}
    # 01h UTC do dia 3 ainda é dia 2 em Brasília
    assert {u.dia for u in usos} == {date(2020, 4, 2)}


def test_pasta_inexistente_nao_e_erro(tmp_path):
    assert ler_usos(tmp_path / "nada", date(2020, 4, 1), date(2020, 4, 30), "UNESP") == []


def test_le_os_precos_dos_modelos():
    info = {"input_cost_per_token": 2e-6, "output_cost_per_token": 8e-6}
    sessao = SessaoFalsa(corpo={"data": [{"model_name": "m", "model_info": info},
                                         {"model_name": "sem-preco", "model_info": {}}]})
    precos = LiteLLMClient("https://litellm.exemplo", "chave-ficticia", sessao).precos()
    assert precos == {"m": Preco(2e-6, 8e-6, 2e-6, 2e-6)}
    assert sessao.chamadas[0][0].endswith("/model/info")
    assert precos["m"].entrada == pytest.approx(2e-6)
