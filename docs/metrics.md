# `src/metrics.py`

## O que o arquivo faz

Módulo de métricas **LLM-as-Judge**: cada função monta uma rubrica de
avaliação em português, envia essa rubrica junto com a pergunta/resposta/
referência para um LLM configurado como juiz (`EVAL_MODEL`), pede que o juiz
responda em JSON com uma nota de `0.0` a `1.0` (e uma justificativa), e faz o
parsing dessa resposta. Implementa 7 métricas: as 3 métricas base
efetivamente usadas pelo pipeline de avaliação (`evaluate_f1_score`,
`evaluate_clarity`, `evaluate_precision`, chamadas por `evaluate.py`) e 4
métricas específicas do domínio "Bug to User Story" (`evaluate_tone_score`,
`evaluate_acceptance_criteria_score`, `evaluate_user_story_format_score`,
`evaluate_completeness_score`) que existem para experimentação manual, mas
**não** são chamadas pelo pipeline oficial de `evaluate.py`.

Quando executado diretamente (`python src/metrics.py`), roda um teste manual
que chama as 7 métricas com dados de exemplo fixos e imprime os resultados.

## Passo a passo

### `get_evaluator_llm()`
Atalho para `utils.get_eval_llm(temperature=0)` — retorna o LLM configurado
como juiz (`EVAL_MODEL`), com temperatura 0 para julgamentos consistentes.

### `extract_json_from_response(response_text)`
Versão local (independente da de `utils.py`) de extração de JSON a partir de
uma resposta de LLM que pode vir com texto extra ao redor:

1. Tenta `json.loads` no texto inteiro.
2. Se falhar, localiza o primeiro `{` e o último `}` no texto e tenta o
   parse apenas nesse trecho.
3. Se ainda falhar, imprime os 200 primeiros caracteres da resposta
   problemática e retorna um dicionário padrão `{"score": 0.0, "reasoning":
   "Erro ao processar resposta"}` — diferente da versão em `utils.py`, que
   retorna `None` nesse caso. Isso garante que as funções de métrica sempre
   tenham um `score` numérico para trabalhar, mesmo quando o LLM-juiz não
   respondeu em JSON válido.

### As 3 métricas base

Todas seguem exatamente a mesma estrutura interna:

**`evaluate_f1_score(question, answer, reference)`**
1. Monta uma rubrica pedindo ao LLM-juiz duas notas separadas: `precision`
   (quanto da resposta gerada é correto/relevante) e `recall` (quanto da
   resposta esperada está coberto pela resposta gerada).
2. Envia a rubrica ao LLM-juiz (`llm.invoke([HumanMessage(...)])`) e faz o
   parsing do JSON de retorno.
3. Calcula o F1-Score com a fórmula padrão de média harmônica:
   `2 * (precision * recall) / (precision + recall)`, evitando divisão por
   zero quando ambas as notas são `0.0`.
4. Retorna `{"score", "precision", "recall", "reasoning"}`.
5. Em caso de erro (falha de rede, resposta inesperada), retorna tudo
   zerado com a mensagem de erro no campo `reasoning`.

**`evaluate_clarity(question, answer, reference)`**
1. Monta uma rubrica com 4 critérios (organização, linguagem, ausência de
   ambiguidade, concisão), cada um de `0.0` a `1.0`, pedindo ao LLM-juiz que
   calcule a média dos 4 e devolva um único `score`.
2. Envia, faz o parsing, retorna `{"score", "reasoning"}` (ou zerado em caso
   de erro).

**`evaluate_precision(question, answer, reference)`**
1. Monta uma rubrica com 3 critérios (ausência de alucinações, foco na
   pergunta, correção factual comparada à referência), pedindo a média dos
   3 como `score` único.
2. Envia, faz o parsing, retorna `{"score", "reasoning"}` (ou zerado em caso
   de erro).

> Essas 3 funções são as únicas chamadas por `src/evaluate.py`
> (`make_combined_evaluator`), que deriva `helpfulness` e `correctness` a
> partir delas — ver [`docs/evaluate.md`](./evaluate.md).

### As 4 métricas específicas de domínio

Mesma estrutura (rubrica → `llm.invoke` → parse do JSON → `score` +
`reasoning`, com fallback zerado em caso de erro), mas avaliando aspectos
específicos de uma User Story derivada de um bug report:

- **`evaluate_tone_score(bug_report, user_story, reference)`** — média de 4
  critérios: profissionalismo, empatia com o usuário, foco em valor de
  negócio, linguagem positiva.
- **`evaluate_acceptance_criteria_score(bug_report, user_story, reference)`**
  — média de 4 critérios: formato estruturado (Given-When-Then),
  especificidade/testabilidade, quantidade adequada de critérios, cobertura
  completa.
- **`evaluate_user_story_format_score(bug_report, user_story, reference)`**
  — média de 5 critérios: aderência ao template "Como um / Eu quero / Para
  que", identificação de persona, clareza da ação, benefício articulado,
  separação de seções.
- **`evaluate_completeness_score(bug_report, user_story, reference)`** —
  média de 5 critérios: cobertura do problema, contexto técnico, impacto/
  severidade, tasks técnicas sugeridas, informações adicionais relevantes
  (com instrução explícita de calibrar a expectativa pela complexidade do
  bug: simples não precisa dos mesmos detalhes que um bug complexo).

Essas 4 funções não são chamadas por `evaluate.py`; existem para quem quiser
inspecionar aspectos mais específicos do output durante a iteração manual do
prompt.

### Bloco `if __name__ == "__main__":`
Roteiro de teste manual, executado apenas quando o arquivo é rodado
diretamente (não quando importado):

1. Imprime o provider e o modelo de avaliação configurados.
2. Define uma pergunta/resposta/referência de exemplo genéricas e chama as 3
   métricas base sobre elas, imprimindo score (e, no caso do F1,
   precision/recall) e a justificativa de cada uma.
3. Define um bug report e uma user story de exemplo (usando a própria user
   story como "referência", só para fins de teste) e chama as 4 métricas
   específicas de domínio sobre eles, imprimindo score e justificativa de
   cada uma.

## Por que esse desenho

- **Uma chamada de LLM por métrica**: cada rubrica é isolada e focada num
  único aspecto, o que produz notas mais consistentes do que pedir ao juiz
  para avaliar vários critérios diferentes numa única resposta.
- **`temperature=0` no LLM-juiz**: julgamentos devem ser o mais determinísticos
  possível — a mesma resposta avaliada duas vezes deve tender à mesma nota.
- **Fallback zerado em vez de exceção**: se uma chamada ao LLM-juiz falhar
  (rate limit, erro de rede, resposta malformada), a função retorna
  `score: 0.0` em vez de interromper toda a avaliação do dataset — o
  restante dos exemplos continua sendo processado.
