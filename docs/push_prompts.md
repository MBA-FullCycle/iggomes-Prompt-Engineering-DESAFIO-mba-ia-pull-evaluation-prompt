# `src/push_prompts.py`

## O que o arquivo faz

Script executável (`python src/push_prompts.py`) que lê o prompt otimizado de
`prompts/bug_to_user_story_v2.yml`, valida sua estrutura e o publica
**publicamente** no LangSmith Prompt Hub, sob o nome
`{USERNAME_LANGSMITH_HUB}/bug_to_user_story_v2`. É o passo que "sobe" a
versão otimizada para o Hub, tornando-a a fonte única de verdade que
`evaluate.py` vai buscar depois via `hub.pull()`.

## Passo a passo

### Constantes de módulo
- `PROMPT_KEY = "bug_to_user_story_v2"` — chave usada dentro do YAML local e
  como sufixo do nome no Hub.
- `LOCAL_YAML_PATH = "prompts/bug_to_user_story_v2.yml"` — caminho do arquivo
  de origem.

### `push_prompt_to_langsmith(prompt_name, prompt_data)`
1. Monta um `ChatPromptTemplate.from_messages([...])` com duas mensagens:
   `("system", prompt_data["system_prompt"])` e
   `("human", prompt_data["user_prompt"])`. É esse objeto, não o dicionário
   YAML bruto, que o LangSmith Hub entende.
2. Combina as `tags` declaradas manualmente no YAML com a lista
   `techniques_applied` numa única lista, remove duplicatas com `set()` e
   ordena com `sorted()` — assim as técnicas de prompt engineering aplicadas
   (ex.: `few-shot`, `role-prompting`, `chain-of-thought`) também aparecem
   como tags pesquisáveis no Hub.
3. Chama `hub.push(prompt_name, chat_prompt_template, new_repo_is_public=True,
   new_repo_description=..., tags=...)`, publicando o prompt como um
   repositório público.
4. Se a chamada tiver sucesso, imprime a URL retornada e retorna `True`.
5. Se falhar (nome de usuário incorreto, sem permissão, sem rede), imprime um
   bloco de erro com uma checklist de possíveis causas e retorna `False`.

### `validate_prompt(prompt_data)`
Não reimplementa nenhuma regra própria — apenas repassa `prompt_data` para
`utils.validate_prompt_structure`, garantindo que a validação usada aqui seja
exatamente a mesma usada pela suíte de testes (`tests/test_prompts.py`).

### `main()`
1. Imprime o cabeçalho de seção.
2. Confere se `LANGSMITH_API_KEY` e `USERNAME_LANGSMITH_HUB` estão
   configuradas; se alguma faltar, encerra com código `1`.
3. Carrega o YAML local com `load_yaml(LOCAL_YAML_PATH)`. Se o arquivo não
   existir ou não contiver a chave `bug_to_user_story_v2`, imprime o motivo e
   encerra com código `1`.
4. Extrai `prompt_data = prompts[PROMPT_KEY]`.
5. Chama `validate_prompt(prompt_data)`. Se inválido, imprime cada erro
   encontrado (campo faltando, `TODO` esquecido, menos de 2 técnicas, etc.) e
   **cancela a publicação**, retornando `1` sem chamar o Hub.
6. Se válido, monta o nome completo `f"{username}/{PROMPT_KEY}"` e chama
   `push_prompt_to_langsmith(prompt_name, prompt_data)`.
7. Se a publicação teve sucesso, imprime a confirmação e o link
   `https://smith.langchain.com/prompts`, retornando `0`; caso contrário,
   retorna `1`.

### Bloco final
```python
if __name__ == "__main__":
    sys.exit(main())
```
Mesmo padrão de CLI dos outros scripts do projeto: código de saída reflete
sucesso (`0`) ou falha (`1`).

## Por que esse desenho

- A validação acontece **antes** de qualquer chamada de rede ao Hub — evita
  publicar (mesmo que publicamente) um prompt estruturalmente quebrado.
- `new_repo_is_public=True` é obrigatório pelo enunciado do desafio: o link
  do prompt precisa ser acessível publicamente para avaliação/entrega.
