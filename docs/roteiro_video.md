# Roteiro do vídeo — Painel de Horas GitLab

Duração alvo: cerca de 7 minutos (o permitido é de 4 a 8).

## Instruções para a LLM que vai editar o vídeo

- Você recebe este roteiro e as gravações de tela. Narre em português do Brasil, em primeira pessoa, em tom simples e direto.
- A "Narração" é a base do texto. Ajuste o ritmo à gravação, sem acrescentar fatos.
- A "Explicação" é contexto para você entender o assunto. Não precisa ser lida em voz alta.
- Trechos marcados com `[PREENCHER]` dependem do que foi de fato feito. Não invente: pergunte ao autor.
- Não diga que algo funciona ou foi testado sem a gravação ou o resultado que mostre isso.
- Se aparecer token, e-mail, nome de colega ou dado real do GitLab em alguma gravação, desfoque o trecho e avise o autor.
- Confira a spec (`docs/specs/project_spec.md`) e o `AGENTS.md`. Se divergirem deste roteiro, avise o autor.

## Cena 1 — Contexto e problema (0:00–1:00)

**Na tela:** uma task de exemplo, fictícia, com o comando `/spend 2h`.

**Narração:**
> Trabalho na Unesp e lançamos no GitLab as horas de cada task, com o comando /spend. No fim do dia, para saber se fechei as 8 horas, preciso abrir task por task. É fácil esquecer um lançamento. Por isso criei um painel que mostra, em uma tela, quanto lancei, onde gastei o tempo e o que ficou sem apontar.

**Explicação:** o problema é de rotina e afeta o próprio autor. O projeto está na Trilha de Inovação: ferramenta de apoio à profissão. `/spend` é um comando do GitLab que registra tempo gasto em uma issue ou merge request.

## Cena 2 — Especificação (1:00–2:30)

**Na tela:** `docs/specs/project_spec.md`, rolando pelas seções.

**Narração:**
> Antes de programar, escrevi a especificação. A entrada é o período e o token, lido de uma variável de ambiente. O processamento busca os lançamentos, soma por dia, task e projeto e compara com a meta de 8 horas. A saída é um gráfico de barras por dia, com uma cor por task, uma pizza por projeto e a lista do que teve atividade e ficou sem hora. Defini também os casos de erro e os critérios de aceite, que é como sei que terminou.

**Explicação:** Spec-Driven Development é escrever o que o sistema deve fazer antes do código e usar o documento para guiar e conferir a implementação. Destaque na tela as seções 3 a 7: entradas, processamento, saídas, casos de erro e critérios de aceite.

## Cena 3 — Harness: AGENTS.md e skill (2:30–4:00)

**Na tela:** `AGENTS.md`, depois `CLAUDE.md` e `.claude/skills/validar-entrega/SKILL.md`.

**Narração:**
> O harness é o conjunto de instruções que controla como o agente de IA trabalha. No AGENTS.md limitei o escopo: a ferramenta só lê o GitLab, não lança horas e não olha dados de outras pessoas. O agente não manipula chaves de acesso e nada de chave vai para o versionamento. Ele também só executa o modo demonstração, para que dados da instituição não cheguem ao modelo. E há uma skill de validação, um passo a passo que o agente segue antes de dizer que terminou.

**Explicação:** `AGENTS.md` é um arquivo de instruções lido por agentes de IA; o `CLAUDE.md` apenas o importa para o Claude Code. Uma skill é um procedimento reutilizável. As regras orientam o agente, mas não são uma barreira técnica: a revisão humana continua necessária.

## Cena 4 — Demonstração do painel (4:00–5:15)

**Na tela:** `streamlit run src/app.py -- --demo`; escolher o período; mostrar indicadores, barras, pizza, tabela e pendências.

**Narração:**
> Este é o painel em modo demonstração, com dados fictícios. Escolho o período e vejo o total lançado e o saldo em relação à meta. Nas barras, cada cor é uma task e a linha marca as 8 horas. A pizza mostra quanto do tempo foi para cada projeto. E aqui está o que teve atividade e não recebeu hora.

**Explicação:** a demonstração usa só dados fictícios, para não expor informação da instituição. Esta cena não é exigida como item separado na proposta, mas mostra o artefato funcionando. `[PREENCHER: confirmar que o painel foi implementado e que cada item narrado aparece na gravação.]`

## Cena 5 — Como a IA foi usada (5:15–6:00)

**Na tela:** trechos da conversa com o agente, sem dados pessoais.

**Narração:**
> Usei IA como ferramenta de desenvolvimento: para discutir o escopo, escrever a especificação e o harness. [PREENCHER: o que a IA fez no código, nos testes e no diagnóstico de problemas.] A IA não faz parte da solução. O painel não chama nenhum modelo, as somas são feitas por código comum e podem ser testadas. Não houve treinamento de modelo.

**Explicação:** a proposta pede para separar IA no desenvolvimento de IA como componente. Aqui é só a primeira, portanto não há base de dados de treino, hiperparâmetros nem divisão de treino, validação e teste.

## Cena 6 — Qualidade, testes e reprodutibilidade (6:00–6:45)

**Na tela:** execução do `pytest`, `README.md` e `requirements.txt`.

**Narração:**
> Os testes usam dados fictícios e rodam sem rede e sem token. Eles conferem as somas, a meta, os fins de semana, os lançamentos negativos e os erros. [PREENCHER: resultado real do pytest.] O README explica como instalar e executar, e as dependências estão no requirements.txt.

**Explicação:** reprodutibilidade significa que outra pessoa consegue instalar e rodar seguindo o README. O manifesto de execução (`manifest.yaml`) não se aplica, pois não há pipeline científico nem experimento.

## Cena 7 — Ética e segurança (6:45–7:30)

**Na tela:** `.gitignore`, a seção de chaves do `AGENTS.md` e a seção de limites da spec.

**Narração:**
> Sobre privacidade e LGPD: o painel mostra apenas os meus próprios dados, não salva nada em disco e o repositório não tem informação real. O token fica na variável de ambiente, com permissão somente de leitura. Usei IA para desenvolver e validei o que ela gerou com testes, revisão e conferência dos totais no GitLab. A ferramenta tem limites: não conhece feriados nem estima horas esquecidas. Ela avisa, e a decisão de lançar continua sendo minha.

**Explicação:** LGPD é a Lei Geral de Proteção de Dados. Títulos de tasks e nomes de pessoas podem ser dados pessoais ou internos. `[PREENCHER: confirmar que a revisão do código e a conferência com o GitLab foram feitas.]`

## O que gravar

- [ ] Task fictícia com `/spend` (cena 1)
- [ ] Spec, `AGENTS.md`, `CLAUDE.md` e skill (cenas 2 e 3)
- [ ] Painel em modo demonstração (cena 4)
- [ ] Trechos da conversa com o agente (cena 5)
- [ ] `pytest`, `README.md`, `requirements.txt` (cena 6)
- [ ] `.gitignore` (cena 7)

Antes de gravar: feche abas e notificações com dados reais e não exiba as variáveis de ambiente no terminal.
