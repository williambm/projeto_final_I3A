# Painel de Horas GitLab

Página local que mostra as horas lançadas com `/spend` no GitLab: total por dia contra a meta de 8h, barras por task, pizza por projeto e tasks com atividade sem apontamento. Somente leitura.

A aba "Consumo de IA" mostra o gasto, o orçamento, a renovação e a previsão da sua chave no LiteLLM.

## Instalação (Windows, PowerShell)

Requer Python 3.10 ou superior.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Configuração

| Variável | Uso |
|---|---|
| `GITLAB_TOKEN` | Personal Access Token com escopo `read_api` |
| `GITLAB_URL` | opcional; padrão `https://git.unesp.br` |
| `UNESP_API_KEY` | sua chave do LiteLLM, para a aba de consumo |
| `LITELLM_URL` | opcional; padrão `https://llm.tools.unesp.br` |
| `CODEX_HOME` | opcional; pasta dos registros do Codex, padrão `~/.codex` |
| `CODEX_PROVEDOR` | opcional; provedor contado nos gráficos, padrão `UNESP` |

Defina o token nas variáveis de ambiente do Windows. Não o grave em arquivos do projeto.

## Execução

Na pasta do projeto:

```powershell
.venv\Scripts\streamlit run src/app.py              # seus dados
.venv\Scripts\streamlit run src/app.py -- --demo    # dados fictícios
```

A página abre em `http://localhost:8501`. Para encerrar, use `Ctrl+C`.

## Testes

```powershell
.venv\Scripts\python -m pytest
```

Rodam com dados fictícios, sem token e sem acesso ao GitLab.

## Limites

- Feriados, férias e jornada parcial não são tratados.
- Um push só é ligado a uma task se o commit citar `#número` ou o branch começar com o número.
- Hora lançada na issue não quita a atividade no merge request correspondente, e vice-versa.

## Diagnóstico

`python scripts/validar_timelogs.py` testa a consulta de horas pelo terminal. `python scripts/validar_litellm.py` mostra quais consultas de consumo a sua chave pode fazer.
