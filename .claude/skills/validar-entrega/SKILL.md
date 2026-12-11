---
name: validar-entrega
description: Valida uma alteração do Painel de Horas antes de dá-la por concluída. Use ao terminar qualquer implementação, correção ou refatoração neste repositório.
---

# Validar entrega

1. Execute `pytest`. Todos os testes devem passar, sem rede e sem token.
2. Procure chaves nos arquivos do projeto: `glpat-`, `PRIVATE-TOKEN` e `Bearer` com valor escrito no código. O nome da variável `GITLAB_TOKEN` e o cabeçalho montado a partir dela são permitidos.
3. Confira que não há dados reais em testes, exemplos ou documentação.
4. Confira que o código só faz leitura no GitLab: nenhuma `mutation` GraphQL e nenhum POST, PUT, PATCH ou DELETE, exceto o POST de consulta ao endpoint `/api/graphql`.
5. Se a interface mudou, execute em modo demonstração: `streamlit run src/app.py -- --demo`.
6. Compare o resultado com os critérios de aceite de `docs/specs/project_spec.md`.
7. Relate separadamente o que foi validado, o que falhou e o que não foi executado.
