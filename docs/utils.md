# `src/utils.py`

## O que o arquivo faz

Módulo de funções auxiliares compartilhadas por todo o projeto. Não executa
nada sozinho (não tem bloco `if __name__ == "__main__":`) — é importado por
`pull_prompts.py`, `push_prompts.py`, `evaluate.py` e `metrics.py`. Concentra
tudo que é "infraestrutura": ler/gravar YAML, checar variáveis de ambiente,
formatar saída no terminal, validar a estrutura de um prompt, extrair JSON de
uma resposta de LLM e instanciar o cliente de LLM correto (OpenAI ou Google).

## Passo a passo (por função)

### `load_yaml(file_path)`
1. Abre o arquivo indicado em modo leitura, UTF-8.
2. Faz o parse do conteúdo com `yaml.safe_load`, convertendo para um
   dicionário Python.
3. Se o arquivo não existir, se o YAML for inválido, ou se ocorrer qualquer
   outro erro, imprime uma mensagem específica e retorna `None` em vez de
   propagar a exceção — quem chama decide o que fazer com `None`.

### `save_yaml(data, file_path)`
1. Converte o caminho para um objeto `Path` e cria os diretórios pais que
   ainda não existirem (`mkdir(parents=True, exist_ok=True)`).
2. Abre o arquivo em modo escrita e serializa o dicionário `data` para YAML
   com `yaml.dump` (mantendo acentuação, sem ordenar as chaves, indentação de
   2 espaços).
3. Retorna `True` em caso de sucesso, `False` se qualquer erro ocorrer.

### `check_env_vars(required_vars)`
1. Percorre a lista de nomes de variáveis obrigatórias.
2. Para cada uma, verifica com `os.getenv(var)` se ela existe e não está
   vazia; se não existir, adiciona o nome a uma lista de "faltando".
3. Se a lista de faltando não estiver vazia, imprime cada variável ausente e
   orienta o usuário a configurar o `.env`, retornando `False`.
4. Caso contrário, retorna `True`.

### `format_score(score, threshold=0.8)`
1. Compara o `score` recebido com o `threshold`.
2. Define o rótulo `"OK"` ou `"FAIL"` de acordo com essa comparação.
3. Retorna uma string formatada, por exemplo `"0.86 OK"`.

### `print_section_header(title, char="=", width=50)`
1. Imprime uma linha em branco seguida de uma linha decorativa (`char`
   repetido `width` vezes).
2. Imprime o título recebido.
3. Imprime outra linha decorativa seguida de uma linha em branco.

Usada para criar os cabeçalhos de seção que aparecem no terminal ao rodar
`pull_prompts.py`, `push_prompts.py` e `evaluate.py`.

### `validate_prompt_structure(prompt_data)`
Única fonte de verdade da validação estrutural de um prompt — usada tanto por
`push_prompts.py` quanto por `tests/test_prompts.py`.

1. Confere se os campos obrigatórios (`description`, `system_prompt`,
   `version`) existem no dicionário; cada ausência vira um item na lista de
   erros.
2. Extrai o `system_prompt` (com `strip()`) e verifica se ficou vazio.
3. Verifica se a string `'TODO'` ainda aparece no `system_prompt` (marcador
   de trabalho inacabado).
4. Lê a lista `techniques_applied` e verifica se tem pelo menos 2 itens.
5. Retorna uma tupla `(is_valid, errors)`: `is_valid` é `True` somente se a
   lista de erros estiver vazia.

### `extract_json_from_response(response_text)`
Usada por `metrics.py` para interpretar a resposta do LLM-juiz, que deveria
ser um JSON puro mas às vezes vem com texto ao redor.

1. Tenta fazer `json.loads` diretamente no texto completo.
2. Se falhar, procura a posição do primeiro `{` e do último `}` no texto e
   tenta novamente o `json.loads` apenas nesse trecho.
3. Se ainda assim falhar, retorna `None`.

*(Observação: existe uma segunda função com o mesmo nome e propósito dentro
de `metrics.py`, com um comportamento de fallback ligeiramente diferente —
ela retorna um dicionário `{"score": 0.0, "reasoning": "..."}` em vez de
`None`. São duas implementações independentes, cada módulo usa a sua.)*

### `get_llm(model=None, temperature=0.0)`
Fábrica do LLM "que responde" (o modelo avaliado, não o juiz).

1. Lê `LLM_PROVIDER` do `.env` (padrão `"openai"`) e normaliza para
   minúsculas.
2. Define o nome do modelo: usa o parâmetro `model` se informado, senão lê
   `LLM_MODEL` do `.env`, senão usa `"gpt-4o-mini"` como último recurso.
3. Se o provider for `"openai"`: importa `ChatOpenAI` sob demanda, lê
   `OPENAI_API_KEY` do `.env` (lança `ValueError` se não existir) e retorna
   uma instância configurada.
4. Se o provider for `"google"`: importa `ChatGoogleGenerativeAI` sob
   demanda, lê `GOOGLE_API_KEY` do `.env` (lança `ValueError` se não
   existir) e retorna uma instância configurada.
5. Para qualquer outro valor de provider, lança `ValueError` explicando que
   apenas `"openai"` e `"google"` são suportados.

### `get_eval_llm(temperature=0.0)`
1. Lê `EVAL_MODEL` do `.env` (padrão `"gpt-4o"`).
2. Chama `get_llm(model=eval_model, temperature=temperature)`, reaproveitando
   toda a lógica de seleção de provider acima, mas forçando o uso do modelo
   configurado como juiz em vez do modelo principal.

## Por que esse desenho

- Toda leitura/escrita de arquivo e toda decisão de provider de LLM está
  centralizada aqui — os demais scripts não duplicam essa lógica.
- `validate_prompt_structure` existir só neste módulo (e ser reaproveitada em
  `push_prompts.py` e nos testes) evita que a regra de "o que é um prompt
  válido" fique divergente entre o script de publicação e a suíte de testes.
