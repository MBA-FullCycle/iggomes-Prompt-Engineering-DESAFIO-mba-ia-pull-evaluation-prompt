# `src/evaluate.py`

## O que o arquivo faz

Script executável (`python src/evaluate.py`) que roda a avaliação completa do
prompt otimizado. Ele: carrega o dataset local de 15 exemplos, garante que
esse dataset exista no LangSmith, baixa a versão publicada do prompt
(`{username}/bug_to_user_story_v2`) do Hub, executa esse prompt contra os 15
exemplos usando `langsmith.evaluate()` (o que registra um **Experiment** real
no LangSmith, com tracing e feedback por execução), calcula as 5 métricas
exigidas pelo desafio (Helpfulness, Correctness, F1-Score, Clarity,
Precision) e imprime um relatório de aprovação/reprovação no terminal.

## Passo a passo

### `get_llm()`
Atalho para `utils.get_llm(temperature=0)` — retorna o LLM principal (o que
"responde" ao bug report), sempre com temperatura 0 para reprodutibilidade.

### `load_dataset_from_jsonl(jsonl_path)`
1. Abre o arquivo `.jsonl` linha por linha.
2. Ignora linhas em branco.
3. Faz `json.loads` em cada linha (cada linha do `.jsonl` é um objeto JSON
   independente) e acumula os objetos numa lista.
4. Trata separadamente `FileNotFoundError`, erro de parsing JSON e qualquer
   outro erro, retornando lista vazia em todos os casos de falha (nunca
   lança exceção para quem chamou).

### `create_evaluation_dataset(client, dataset_name, jsonl_path)`
1. Carrega os exemplos locais com a função acima.
2. Se não houver exemplos, avisa e retorna o nome do dataset sem fazer nada
   (deixa o restante do fluxo seguir, mesmo que o dataset fique vazio).
3. Consulta o LangSmith (`client.list_datasets(dataset_name=...)`) para ver
   se já existe um dataset com esse nome.
4. Se já existir, reaproveita — **não recria nem duplica exemplos** a cada
   execução.
5. Se não existir, cria um dataset novo (`client.create_dataset`) e, para
   cada exemplo do `.jsonl`, chama `client.create_example(...)` passando os
   campos `inputs` e `outputs` do exemplo.
6. Qualquer erro de comunicação com a API é capturado e reportado, sem
   interromper o restante do script.

### `pull_prompt_from_langsmith(prompt_name)`
Baixa o prompt publicado no Hub via `hub.pull(prompt_name)`. Se falhar,
distingue "prompt não encontrado" (404) — nesse caso orienta o usuário a
rodar `push_prompts.py` — de qualquer outro erro técnico (credenciais, rede),
imprimindo uma checklist específica. Em ambos os casos, **relança a exceção**
(`raise`) depois de imprimir o diagnóstico, para que `evaluate_prompt`
capture e trate a falha.

### `make_target(prompt_template, llm)`
Fábrica de função. Monta a *chain* `prompt_template | llm` uma única vez e
retorna uma função `target(inputs) -> {"answer": ...}`. Essa é exatamente a
assinatura que `langsmith.evaluate()` espera para a função que ele vai
executar em cada exemplo do dataset: recebe os `inputs` de um exemplo,
devolve um dicionário de `outputs`.

### `make_combined_evaluator(collected_scores)`
Fábrica do **evaluator por exemplo**, registrado no experimento do
LangSmith. Recebe uma lista `collected_scores` (compartilhada com o summary
evaluator, ver abaixo) e devolve a função `combined_evaluator(run, example)`:

1. Extrai `inputs` do exemplo, `outputs` de referência do exemplo e
   `outputs` produzidos pelo `run` (a execução do `target`).
2. Extrai o texto da resposta (`answer`), o texto de referência
   (`reference`) e a pergunta/relato original (`question`, tentando as
   chaves `question`, `bug_report` ou `pr_title`, nessa ordem).
3. Se não houver resposta (`answer` vazio), registra as 5 métricas como
   `0.0`, acumula esse resultado em `collected_scores` e retorna.
4. Caso contrário, chama as 3 métricas base de `metrics.py`:
   `evaluate_f1_score`, `evaluate_clarity`, `evaluate_precision` — cada uma
   faz uma chamada ao LLM-juiz.
5. Deriva `helpfulness = (clarity + precision) / 2` e
   `correctness = (f1_score + precision) / 2` — as mesmas fórmulas exigidas
   pelo desafio.
6. Acumula os 5 valores em `collected_scores` (para o summary evaluator
   reaproveitar sem gastar novas chamadas de LLM).
7. Retorna as 5 métricas no formato de lista de feedback que o LangSmith
   espera: `[{"key": ..., "score": ..., "comment": ...}, ...]`. Cada score
   vira um feedback anexado àquele *run* específico, visível no tracing.

### `make_summary_evaluator(collected_scores)`
Fábrica do **evaluator de resumo**, que roda uma única vez ao final, depois
de todos os exemplos terem sido avaliados. Recebe a mesma lista
`collected_scores` já preenchida pelo evaluator por exemplo e:

1. Para cada uma das 5 métricas, calcula a média aritmética entre todos os
   exemplos coletados.
2. Retorna o resultado no formato `{"results": [{"key": ..., "score": ...},
   ...]}` — formato exigido especificamente pelos *summary evaluators* do
   LangSmith (diferente do formato de lista solta aceito pelos evaluators
   por linha).
3. Essas médias ficam publicadas como métricas de resumo do próprio
   Experiment no dashboard do LangSmith — não são recalculadas com novas
   chamadas de LLM, só reaproveitam o que já foi calculado por exemplo.

### `evaluate_prompt(prompt_name, dataset_name, client)`
Orquestra a avaliação de um prompt:

1. Baixa o prompt do Hub (`pull_prompt_from_langsmith`).
2. Obtém o LLM principal (`get_llm`).
3. Monta `target`, a lista compartilhada `collected_scores`, o
   `combined_evaluator` e o `summary_evaluator`.
4. Chama `langsmith_evaluate(target, data=dataset_name,
   evaluators=[combined_evaluator], summary_evaluators=[summary_evaluator],
   client=client, experiment_prefix=..., metadata={...})`. Essa chamada é
   **bloqueante**: só retorna depois de rodar o `target` e os evaluators em
   todos os exemplos do dataset, e de registrar tudo (runs, feedback,
   resumo) como um Experiment no LangSmith.
5. Depois que `langsmith_evaluate` retorna, `collected_scores` já tem um
   item por exemplo — calcula localmente a média de cada uma das 5 métricas,
   para exibir no terminal.
6. Imprime quantos exemplos foram avaliados e o nome do experimento
   registrado no LangSmith.
7. Se qualquer etapa falhar, captura a exceção, imprime o erro e o
   *traceback* completo, e retorna todas as métricas zeradas (o script
   continua rodando em vez de travar).

### `display_results(prompt_name, scores)`
1. Imprime um cabeçalho com o nome do prompt.
2. Imprime as métricas derivadas (Helpfulness, Correctness) e as métricas
   base (F1-Score, Clarity, Precision), cada uma formatada com
   `format_score` (mostra `OK` ou `FAIL` conforme o limite de `0.8`).
3. Calcula a média geral das 5 métricas.
4. Verifica se **todas** as métricas individualmente atingem `>= 0.8` e se a
   média também atinge — só aí considera `passed = True` (o desafio exige
   que todas passem, não só a média).
5. Imprime o veredito (`APROVADO`/`REPROVADO`); se reprovado, lista quais
   métricas especificamente ficaram abaixo do limite.
6. Retorna `passed` (booleano).

### `main()`
1. Imprime o cabeçalho geral e a configuração ativa (provider, modelo
   principal, modelo de avaliação).
2. Monta a lista de variáveis de ambiente obrigatórias (a chave do provider
   ativo muda: `OPENAI_API_KEY` ou `GOOGLE_API_KEY`) e valida com
   `check_env_vars`.
3. Cria o `Client()` do LangSmith e resolve o nome do dataset de avaliação
   (`{LANGSMITH_PROJECT}-eval`).
4. Confere que `datasets/bug_to_user_story.jsonl` existe.
5. Garante que o dataset exista no LangSmith
   (`create_evaluation_dataset`).
6. Confere que `USERNAME_LANGSMITH_HUB` está configurada (necessária para
   montar o nome completo do prompt no Hub).
7. Monta a lista `prompts_to_evaluate` (hoje, só o `bug_to_user_story_v2`).
8. Para cada prompt da lista: chama `evaluate_prompt`, exibe o resultado com
   `display_results`, acumula em `results_summary` e atualiza a flag
   `all_passed`. Se uma exceção não tratada escapar, registra o prompt como
   reprovado com todas as métricas zeradas.
9. Imprime o resumo final (quantos prompts avaliados, aprovados,
   reprovados).
10. Se todos passaram, imprime o link do projeto no LangSmith e os próximos
    passos sugeridos, retornando `0`. Caso contrário, sugere refatorar o
    prompt e reexecutar o ciclo, retornando `1`.

### Bloco final
```python
if __name__ == "__main__":
    sys.exit(main())
```

## Por que esse desenho

- **`langsmith.evaluate()` em vez de um loop manual**: além de calcular as
  métricas, essa chamada já cuida de registrar o Experiment, o tracing de
  cada execução e o feedback por métrica no LangSmith — sem isso, os
  resultados só existiriam no terminal, sem evidência auditável na
  plataforma.
- **`collected_scores` compartilhado entre os dois evaluators**: evita
  recalcular as métricas (que envolvem chamadas caras ao LLM-juiz) só para
  obter a média de resumo — o summary evaluator reaproveita o que o
  evaluator por exemplo já calculou.
- **Threshold verificado métrica a métrica, não só na média**: uma média alta
  poderia esconder uma métrica isolada abaixo de `0.8`; o desafio exige que
  todas passem.
