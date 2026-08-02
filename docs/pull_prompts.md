# `src/pull_prompts.py`

## O que o arquivo faz

Script executável (`python src/pull_prompts.py`) que baixa o prompt de baixa
qualidade `bug_to_user_story_v1`, publicado no LangSmith Prompt Hub, e o
salva localmente em `prompts/bug_to_user_story_v1.yml`. É o primeiro passo do
fluxo do desafio: reproduzir localmente o ponto de partida "ruim" antes de
otimizá-lo.

## Passo a passo

### Constantes de módulo
- `PROMPT_NAME = "bug_to_user_story_v1"` — nome do prompt no Hub.
- `OUTPUT_PATH = "prompts/bug_to_user_story_v1.yml"` — onde o resultado é
  gravado.

### `_extract_system_and_user_prompt(prompt_template)`
O objeto retornado por `hub.pull()` é um `ChatPromptTemplate` do LangChain,
que guarda uma lista de mensagens (`system`, `human`, etc.), não strings
soltas. Esta função "desmonta" esse objeto:

1. Percorre `prompt_template.messages` (lista vazia se o atributo não
   existir).
2. Para cada mensagem, extrai o texto bruto do template
   (`message.prompt.template`), usando `getattr` em cascata para não
   quebrar caso algum atributo esteja ausente.
3. Olha o nome da classe da mensagem (`message.__class__.__name__`): se
   contém `"System"`, guarda o texto como `system_prompt`; se contém
   `"Human"`, guarda como `user_prompt`.
4. Retorna a tupla `(system_prompt, user_prompt)`.

### `pull_prompts_from_langsmith()`
1. Chama `hub.pull(PROMPT_NAME)` para baixar o template publicado.
2. Usa `_extract_system_and_user_prompt` para separar os dois textos.
3. Cria um `Client()` do LangSmith e chama `client.get_prompt(PROMPT_NAME)`
   para obter metadados do repositório (descrição, tags, data de criação) —
   informação que não vem junto do `hub.pull()`.
4. Monta a `description`: usa a do Hub se existir, senão usa uma frase
   padrão fixa no código.
5. Copia as `tags` do Hub para uma lista (vazia se não houver).
6. Formata `created_at` como string `YYYY-MM-DD` (só a data, sem hora), se
   disponível.
7. Monta o dicionário `prompt_entry` com `description`, `system_prompt`,
   `user_prompt` e `version: "v1"`; adiciona `created_at` e `tags` apenas se
   tiverem sido obtidos (evita gravar campos vazios/nulos no YAML).
8. Envolve tudo em `{"bug_to_user_story_v1": prompt_entry}` e chama
   `save_yaml(...)` (de `utils.py`) para gravar em `OUTPUT_PATH`.
9. Se algo falhar em qualquer etapa (prompt não encontrado, sem permissão,
   sem rede), cai no bloco `except`: normaliza a mensagem de erro,
   identifica se é um erro de "não encontrado" (404) para dar uma
   orientação específica, ou imprime um erro técnico genérico com uma
   checklist de possíveis causas (API key, acesso ao workspace, conexão).
   Retorna `False`.

### `main()`
1. Imprime o cabeçalho de seção (`print_section_header`).
2. Confere se `LANGSMITH_API_KEY` está configurada (`check_env_vars`); se
   não estiver, encerra com código de saída `1`.
3. Chama `pull_prompts_from_langsmith()`.
4. Se `True`, imprime mensagem de sucesso e retorna `0`; se `False`, imprime
   mensagem de falha (remetendo aos detalhes já impressos) e retorna `1`.

### Bloco final
```python
if __name__ == "__main__":
    sys.exit(main())
```
Faz o script se comportar como um CLI de verdade: o código de saída do
processo reflete se a operação teve sucesso (`0`) ou falha (`1`), o que
importa para uso em pipelines/CI.

## Por que esse desenho

- A extração de `system_prompt`/`user_prompt` é feita "na unha" (via
  `getattr` em cascata) porque o formato interno do `ChatPromptTemplate`
  pulado do Hub pode variar; o código tolera mensagens ausentes sem lançar
  exceção.
- Metadados (`description`, `tags`, `created_at`) vêm de uma segunda chamada
  (`client.get_prompt`) porque `hub.pull()` retorna apenas o template de
  prompt, não os metadados do repositório.
