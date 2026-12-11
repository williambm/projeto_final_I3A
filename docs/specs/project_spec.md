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
