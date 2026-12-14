# Especificação — Painel de Horas GitLab

## 1. Objetivo

Mostrar ao usuário, em um painel local, quantas horas ele lançou no GitLab em um período, em quais tasks e projetos, e quanto falta para a meta diária de 8h.

## 2. Contexto

No trabalho, as horas são lançadas nas tasks com o comando `/spend`. Conferir o total de um dia exige abrir as tasks uma a uma, e é fácil esquecer um lançamento.

## 3. Entradas

| Entrada | Origem | Padrão |
|---|---|---|
| Token de acesso (escopo `read_api`) | variável de ambiente `GITLAB_TOKEN` | obrigatório fora do modo demonstração |
| Endereço do GitLab | variável de ambiente `GITLAB_URL` | `https://git.unesp.br` |
| Período (início e fim) | seletor no painel, com atalhos: hoje, esta semana, este mês | hoje |
| Meta diária | campo no painel | 8h |
| Modo demonstração | argumento `--demo` | desligado |

O usuário é identificado pelo próprio token. Não há nome ou ID fixo no código.

## 4. Processamento

1. Identificar o usuário do token.
2. Buscar os timelogs do usuário no período pela API GraphQL (`timelogs`), percorrendo todas as páginas.
3. Buscar os eventos do usuário no período (commits, merge requests, comentários).
4. Converter datas para o fuso `America/Sao_Paulo`.
5. Somar o tempo por dia, por task e por projeto. A data considerada é a do trabalho (`spentAt`), não a do lançamento.
6. Calcular o saldo de cada dia: lançado menos a meta. Sábado e domingo têm meta zero.
7. Listar as tasks e os merge requests com atividade no dia e sem hora lançada nele.

Regras:
- Lançamento negativo (`/spend -1h`) reduz o total.
- Lançamento em merge request conta como o de uma task.
- Totais são calculados em segundos e exibidos como `Xh YYmin`.

## 5. Saídas

1. **Indicadores:** horas lançadas, meta do período, saldo e quantidade de dias abaixo da meta.
2. **Gráfico de barras:** um barra por dia, empilhada por task, uma cor por task, com linha da meta de 8h. A mesma task mantém a cor em todo o período. Acima de 10 tasks, as menores são agrupadas em "Outras".
3. **Gráfico de pizza:** distribuição das horas por projeto, com horas e percentual.
4. **Tabela de lançamentos:** data, projeto, task (com link), tempo e descrição.
5. **Atividade sem apontamento:** dia, projeto e task em que houve atividade e nenhuma hora.

O painel não grava arquivos.

## 6. Casos de erro

| Situação | Comportamento esperado |
|---|---|
| `GITLAB_TOKEN` não definida | Explicar como definir a variável. Nunca pedir o token na tela. |
| Token inválido ou expirado (401) | Mensagem clara, sem exibir o token. |
| Token sem permissão (403) | Informar o escopo necessário, `read_api`. |
| GitLab inacessível ou lento | Avisar para conferir rede ou VPN. Não travar além do tempo limite. |
| Período sem lançamentos | Mostrar "nenhuma hora lançada", não um erro. |
| Data inicial maior que a final | Bloquear a consulta e avisar. |
| Falha no meio da paginação | Mostrar erro. Não exibir total parcial como se fosse completo. |

## 7. Critérios de aceite

- [ ] CA1: o total de um dia é igual à soma dos lançamentos daquele dia no GitLab.
- [ ] CA2: o usuário seleciona o período e os gráficos e a tabela respeitam a seleção.
- [ ] CA3: o gráfico de barras diferencia as tasks por cor e mostra a meta de 8h.
- [ ] CA4: o gráfico de pizza soma 100% das horas do período.
- [ ] CA5: task com atividade e sem hora lançada aparece na lista de pendências.
- [ ] CA6: o modo demonstração funciona sem token e sem rede.
- [ ] CA7: nenhuma operação altera dados no GitLab.
- [ ] CA8: o token não aparece em tela, log, erro ou repositório.
- [ ] CA9: `pytest` passa usando somente dados fictícios.

## 8. Estrutura prevista

```
src/app.py              interface (Streamlit)
src/gitlab_client.py    consultas ao GitLab, somente leitura
src/litellm_client.py   orçamento e preços no LiteLLM, somente leitura
src/codex_logs.py       tokens nos registros locais do Codex
src/tela_uso.py         gráficos de consumo de IA
src/calculos.py         somas, meta, pendências
src/modelos.py          estruturas de dados
src/dados_demo.py       dados fictícios
tests/                  testes de cálculo e de erros
requirements.txt        streamlit, plotly, pandas, requests, tzdata, pytest
README.md
```

## 9. Limites

- Feriados, férias e jornada parcial não são tratados.
- Horas não lançadas não são estimadas.
- Atividade sem vínculo com task (um push sem referência, por exemplo) pode não aparecer como pendência.

## 10. A validar antes da implementação

- Se o `git.unesp.br` responde à consulta GraphQL `timelogs` filtrada por usuário, e com quais campos. O teste é feito pelo usuário, com o token dele.

## 11. Consumo de IA (LiteLLM)

Área separada no painel para acompanhar o gasto do próprio usuário no LiteLLM da instituição e evitar o bloqueio por orçamento excedido (`Budget has been exceeded`, HTTP 422).

### Entradas

| Entrada | Origem | Padrão |
|---|---|---|
| Chave do LiteLLM | variável de ambiente `UNESP_API_KEY` | obrigatória fora do modo demonstração |
| Endereço do LiteLLM | variável de ambiente `LITELLM_URL` | `https://llm.tools.unesp.br` |

### Saídas

Aba "Consumo de IA", ao lado da aba "Horas".

1. Gasto do ciclo, orçamento, saldo, percentual usado e data de renovação (`/key/info`).
2. Aviso a partir de 80% do orçamento e alerta quando esgotado.
3. Média diária, quanto ainda pode gastar por dia até a renovação, gasto previsto no fim do ciclo e, se for antes da renovação, a data em que o orçamento acaba.
4. Quadro recolhível "Como esses valores são calculados", com a origem dos dados, as contas feitas com os números atuais e o que é estimativa.

### Regras

- Somente requisições GET de consulta. Nenhuma chamada a modelo, que geraria custo.
- Valores em dólar, como o LiteLLM registra.
- A chave não aparece em tela, log nem mensagem de erro. O corpo das respostas de erro não é exibido.
- O início do ciclo é estimado pela data de renovação e pela duração. Ciclo de `30d` que renova no dia 1 começa no dia 1 do mês anterior.
- Média e previsão são estimativas: o gasto é considerado espalhado igualmente pelos dias corridos.
- Modo demonstração com dados fictícios, sem chave e sem rede.
- Falha no LiteLLM não impede o uso da área do GitLab, e vice-versa.

### Limite do servidor

Com a chave do usuário, `/key/info` responde, inclusive com o orçamento esgotado. `/user/info` (404), `/user/daily/activity` (403) e `/spend/logs` (401) não estão disponíveis, então não há gasto por dia nem por modelo. O painel não grava histórico próprio.

### Critérios de aceite

- [ ] CA10: os valores da aba são iguais aos de `/key/info`.
- [ ] CA11: com o gasto igual ou acima do orçamento, a aba mostra o alerta e a data de renovação.
- [ ] CA12: sem `UNESP_API_KEY`, a aba explica como definir e a aba "Horas" continua funcionando.

## 12. Uso por dia e por modelo

Na aba "Consumo de IA", a partir dos registros locais do Codex.

### Entradas

| Entrada | Origem | Padrão |
|---|---|---|
| Registros do Codex | pasta da variável `CODEX_HOME` | `~/.codex` |
| Provedor contado | variável `CODEX_PROVEDOR` | `UNESP` |
| Preço por modelo | `GET /model/info` do LiteLLM | sem preço, mostra só tokens |
| Período | seletor na aba: ciclo atual, 7 dias, 30 dias | ciclo atual |

### Saídas

1. Custo estimado, tokens, respostas e parcela da entrada vinda do cache.
2. Barras por dia empilhadas por modelo, com a linha do gasto diário que cabe no orçamento.
3. Barras por modelo e por pasta de projeto.
4. Tipo de token por dia: entrada nova, em cache e saída.
5. Sessões que mais consumiram.
6. Ideias sobre o uso, calculadas por regras, sem chamar modelo.
7. Quadro "Como o uso é calculado".

### Regras

- Somente leitura. Só saem dos registros: data no fuso de Brasília, modelo, pasta do projeto, sessão e tokens. Nada de conversa, e nada é gravado.
- Evento de tokens repetido, inclusive em sessão derivada, é contado uma vez.
- Cache faz parte da entrada; raciocínio faz parte da saída.
- O custo é estimativa e não substitui o gasto da chave. Preços diferenciados para contexto longo não são considerados.
- Cobre apenas o Codex deste computador.

### Critérios de aceite

- [ ] CA13: os gráficos separam o consumo por dia e por modelo.
- [ ] CA14: sem preços, a aba mostra tokens, sem erro.
- [ ] CA15: nenhum trecho de conversa aparece na tela.
