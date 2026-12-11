# AGENTS.md — Painel de Horas GitLab

Instruções para agentes de IA que trabalham neste repositório.

## Projeto

Painel local, em Python, que lê os apontamentos de horas (`/spend`) do próprio usuário no GitLab e mostra o total por dia, por task e por projeto, com meta diária de 8h.

A especificação em `docs/specs/project_spec.md` é a fonte da verdade. Leia antes de alterar código.

## Escopo

Dentro do escopo:
- Ler timelogs e atividades do próprio usuário.
- Calcular totais e mostrar gráficos.
- Modo demonstração com dados fictícios.

Fora do escopo (não implemente sem pedido explícito e atualização da spec):
- Criar, alterar ou apagar qualquer coisa no GitLab, inclusive lançar horas.
- Consultar horas ou atividades de outras pessoas.
- Chamar modelo de linguagem ou outro serviço externo a partir da aplicação.
- Banco de dados, login, hospedagem em servidor.

## Chaves de acesso

- O agente não manipula chaves de acesso: não pede, não lê o valor, não imprime, não copia e não grava.
- A aplicação lê o token somente da variável de ambiente `GITLAB_TOKEN`, em tempo de execução.
- Para diagnóstico, é permitido verificar apenas se a variável está definida, sem exibir o valor.
- Nenhuma chave entra em código, teste, documentação, log, mensagem de erro ou controle de versão.
- Não crie arquivo `.env` com token. Mantenha `.env` no `.gitignore`.
- Se uma chave aparecer em um arquivo ou na conversa, pare, avise e recomende revogá-la.

## Proteção de dados

- Dados reais do GitLab (títulos de tasks, nomes de projetos e de pessoas) não entram no repositório.
- Testes, exemplos e capturas de tela usam somente dados fictícios.
- O agente executa a aplicação apenas em modo demonstração. A execução com dados reais é feita pelo usuário, para que dados da instituição não cheguem ao modelo de IA.
- A aplicação não salva os dados consultados em disco.

## Código

- Python 3.10 ou superior. Dependências registradas em `requirements.txt`.
- Separar acesso ao GitLab, cálculo e interface. O cálculo não faz acesso à rede nem depende da interface.
- Toda regra de cálculo tem teste em `tests/`, executável com `pytest`, sem rede e sem token.
- Não registrar cabeçalhos HTTP em log.

## Antes de dar uma tarefa por concluída

Siga a skill `.claude/skills/validar-entrega/SKILL.md`.

## Git

Não faça commit nem push sem pedido explícito.
