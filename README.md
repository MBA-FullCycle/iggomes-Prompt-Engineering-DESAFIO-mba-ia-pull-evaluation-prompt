# Pull, Otimização e Avaliação de Prompts com LangChain e LangSmith

## Objetivo

Você deve entregar um software capaz de:

1. **Fazer pull de prompts** do LangSmith Prompt Hub contendo prompts de baixa qualidade
2. **Refatorar e otimizar** esses prompts usando técnicas avançadas de Prompt Engineering
3. **Fazer push dos prompts otimizados** de volta ao LangSmith
4. **Avaliar a qualidade** através de métricas customizadas (Helpfulness, Correctness, F1-Score, Clarity, Precision)
5. **Atingir pontuação mínima** de 0.8 (80%) em todas as métricas de avaliação

---

## Exemplo no CLI

**Exemplo de prompt RUIM (v1) — apenas ilustrativo, para você entender o ponto de partida:**

```
==================================================
Prompt: {seu_username}/bug_to_user_story_v1
==================================================

Métricas Derivadas:
  - Helpfulness: 0.45 FAIL
  - Correctness: 0.52 FAIL

Métricas Base:
  - F1-Score: 0.48 FAIL
  - Clarity: 0.50 FAIL
  - Precision: 0.46 FAIL

STATUS: REPROVADO
Métricas abaixo de 0.8: helpfulness, correctness, f1_score, clarity, precision
```

**Exemplo de prompt OTIMIZADO (v2) — seu objetivo é chegar aqui:**

```bash
# Após refatorar os prompts e fazer push
python src/push_prompts.py

# Executar avaliação
python src/evaluate.py

Executando avaliação dos prompts...
==================================================
Prompt: {seu_username}/bug_to_user_story_v2
==================================================

Métricas Derivadas:
  - Helpfulness: 0.94 OK
  - Correctness: 0.96 OK

Métricas Base:
  - F1-Score: 0.93 OK
  - Clarity: 0.95 OK
  - Precision: 0.92 OK

STATUS: APROVADO - Todas as métricas >= 0.8
```

---

## Tecnologias obrigatórias

- **Linguagem:** Python 3.9+
- **Framework:** LangChain
- **Plataforma de avaliação:** LangSmith
- **Gestão de prompts:** LangSmith Prompt Hub
- **Formato de prompts:** YAML

---

## Pacotes recomendados

```python
from langchain import hub  # Pull e Push de prompts
from langsmith import Client  # Interação com LangSmith API
from langsmith.evaluation import evaluate  # Avaliação de prompts
from langchain_openai import ChatOpenAI  # LLM OpenAI
from langchain_google_genai import ChatGoogleGenerativeAI  # LLM Gemini
```

---

## OpenAI

- Crie uma **API Key** da OpenAI: https://platform.openai.com/api-keys
- **Modelo de LLM para responder**: `gpt-4o-mini`
- **Modelo de LLM para avaliação**: `gpt-4o`
- **Custo estimado:** ~$1-5 para completar o desafio

## Gemini (modelo free)

- Crie uma **API Key** da Google: https://aistudio.google.com/app/apikey
- **Modelo de LLM para responder**: `gemini-2.5-flash`
- **Modelo de LLM para avaliação**: `gemini-2.5-flash`
- **Limite:** 15 req/min, 1500 req/dia

---

## Requisitos

### 1. Pull do Prompt inicial do LangSmith

O repositório base já contém prompts de **baixa qualidade** publicados no LangSmith Prompt Hub. Sua primeira tarefa é criar o código capaz de fazer o pull desses prompts para o seu ambiente local.

**Tarefas:**

1. Configurar suas credenciais do LangSmith no arquivo `.env` (conforme o arquivo `.env.example`)
2. Implementar o script `src/pull_prompts.py` (esqueleto já existe) que:
   - Conecta ao LangSmith usando suas credenciais
   - Faz pull do seguinte prompt:
     - `leonanluppi/bug_to_user_story_v1`
   - Salva o prompt localmente em `prompts/bug_to_user_story_v1.yml`

---

### 2. Otimização do Prompt

Agora que você tem o prompt inicial, é hora de refatorá-lo usando as técnicas de prompt aprendidas no curso.

**Tarefas:**

1. Analisar o prompt em `prompts/bug_to_user_story_v1.yml`
2. Criar um novo arquivo `prompts/bug_to_user_story_v2.yml` com suas versões otimizadas
3. Aplicar **obrigatoriamente Few-shot Learning** (exemplos claros de entrada/saída) e **pelo menos uma** das seguintes técnicas adicionais:
   - **Chain of Thought (CoT)**: Instruir o modelo a "pensar passo a passo"
   - **Tree of Thought**: Explorar múltiplos caminhos de raciocínio
   - **Skeleton of Thought**: Estruturar a resposta em etapas claras
   - **ReAct**: Raciocínio + Ação para tarefas complexas
   - **Role Prompting**: Definir persona e contexto detalhado
4. Documentar no `README.md` quais técnicas você escolheu e por quê

**Requisitos do prompt otimizado:**

- Deve conter **instruções claras e específicas**
- Deve incluir **regras explícitas** de comportamento
- Deve ter **exemplos de entrada/saída** (Few-shot) — **obrigatório**
- Deve incluir **tratamento de edge cases**
- Deve usar **System vs User Prompt** adequadamente

---

### 3. Push e Avaliação

Após refatorar os prompts, você deve enviá-los de volta ao LangSmith Prompt Hub.

**Tarefas:**

1. Implementar o script `src/push_prompts.py` (esqueleto já existe) que:
   - Lê os prompts otimizados de `prompts/bug_to_user_story_v2.yml`
   - Faz push para o LangSmith com nomes versionados:
     - `{seu_username}/bug_to_user_story_v2`
   - Adiciona metadados (tags, descrição, técnicas utilizadas)
2. Executar o script e verificar no dashboard do LangSmith se os prompts foram publicados
3. Deixá-lo público

---

### 4. Iteração

- Espera-se 3-5 iterações.
- Analisar métricas baixas e identificar problemas
- Editar prompt, fazer push e avaliar novamente
- Repetir até **TODAS as métricas >= 0.8**

### Critério de Aprovação:

```
- Helpfulness >= 0.8
- Correctness >= 0.8
- F1-Score >= 0.8
- Clarity >= 0.8
- Precision >= 0.8

MÉDIA das 5 métricas >= 0.8
```

**IMPORTANTE:** TODAS as 5 métricas devem estar >= 0.8, não apenas a média!

### 5. Testes de Validação

**O que você deve fazer:** Edite o arquivo `tests/test_prompts.py` e implemente, no mínimo, os 6 testes abaixo usando `pytest`:

- `test_prompt_has_system_prompt`: Verifica se o campo existe e não está vazio.
- `test_prompt_has_role_definition`: Verifica se o prompt define uma persona (ex: "Você é um Product Manager").
- `test_prompt_mentions_format`: Verifica se o prompt exige formato Markdown ou User Story padrão.
- `test_prompt_has_few_shot_examples`: Verifica se o prompt contém exemplos de entrada/saída (técnica Few-shot).
- `test_prompt_no_todos`: Garante que você não esqueceu nenhum `[TODO]` no texto.
- `test_minimum_techniques`: Verifica (através dos metadados do yaml) se pelo menos 2 técnicas foram listadas.

**Como validar:**

```bash
pytest tests/test_prompts.py
```

---

## Estrutura obrigatória do projeto

Faça um fork do repositório base: **[Clique aqui para o template](https://github.com/devfullcycle/mba-ia-pull-evaluation-prompt)**

```
mba-ia-pull-evaluation-prompt/
├── .env.example              # Template das variáveis de ambiente
├── requirements.txt          # Dependências Python
├── README.md                 # Sua documentação do processo
│
├── prompts/
│   ├── bug_to_user_story_v1.yml  # Prompt inicial (já incluso)
│   └── bug_to_user_story_v2.yml  # Seu prompt otimizado (criar)
│
├── datasets/
│   └── bug_to_user_story.jsonl   # 15 exemplos de bugs (já incluso)
│
├── src/
│   ├── pull_prompts.py       # Pull do LangSmith (implementar)
│   ├── push_prompts.py       # Push ao LangSmith (implementar)
│   ├── evaluate.py           # Avaliação automática (pronto)
│   ├── metrics.py            # 5 métricas implementadas (pronto)
│   └── utils.py              # Funções auxiliares (pronto)
│
├── tests/
│   └── test_prompts.py       # Testes de validação (implementar)
```

**O que você deve implementar:**

- `prompts/bug_to_user_story_v2.yml` — Criar do zero com seu prompt otimizado
- `src/pull_prompts.py` — Implementar o corpo das funções (esqueleto já existe)
- `src/push_prompts.py` — Implementar o corpo das funções (esqueleto já existe)
- `tests/test_prompts.py` — Implementar os 6 testes de validação (esqueleto já existe)
- `README.md` — Documentar seu processo de otimização

**O que já vem pronto (não alterar):**

- `src/evaluate.py` — Script de avaliação completo
- `src/metrics.py` — 5 métricas implementadas (Helpfulness, Correctness, F1-Score, Clarity, Precision)
- `src/utils.py` — Funções auxiliares
- `datasets/bug_to_user_story.jsonl` — Dataset com 15 bugs (5 simples, 7 médios, 3 complexos)
- Suporte multi-provider (OpenAI e Gemini)

## Repositórios úteis

- [Repositório boilerplate do desafio](https://github.com/devfullcycle/mba-ia-prompt-engineering)
- [LangSmith Documentation](https://docs.smith.langchain.com/)
- [Prompt Engineering Guide](https://www.promptingguide.ai/)

## VirtualEnv para Python

Crie e ative um ambiente virtual antes de instalar dependências:

```bash
python3 -m venv venv
source venv/bin/activate  # No Windows: venv\Scripts\activate
pip install -r requirements.txt
```

---

## Ordem de execução

### 1. Executar pull dos prompts ruins

```bash
python src/pull_prompts.py
```

### 2. Refatorar prompts

Edite manualmente o arquivo `prompts/bug_to_user_story_v2.yml` aplicando as técnicas aprendidas no curso.

### 3. Fazer push dos prompts otimizados

```bash
python src/push_prompts.py
```

### 4. Executar avaliação

```bash
python src/evaluate.py
```

---

## Entregável

**1. Repositório público no GitHub** (fork do repositório base) contendo:

- Todo o código-fonte implementado
- Arquivo `prompts/bug_to_user_story_v2.yml` 100% preenchido e funcional
- Arquivo `README.md` atualizado

**2. README.md deve conter:**

**A) Seção "Técnicas Aplicadas (Fase 2)":**

- Quais técnicas avançadas você escolheu para refatorar os prompts
- Justificativa de por que escolheu cada técnica
- Exemplos práticos de como aplicou cada técnica

**B) Seção "Resultados Finais":**

- Link público do seu dashboard do LangSmith mostrando as avaliações
- Screenshots das avaliações com as notas mínimas de 0.8 atingidas
- Tabela comparativa: prompts ruins (v1) vs prompts otimizados (v2)

**C) Seção "Como Executar":**

- Instruções claras e detalhadas de como executar o projeto
- Pré-requisitos e dependências
- Comandos para cada fase do projeto

**3. Evidências no LangSmith:**

- Link público (ou screenshots) do dashboard do LangSmith
- Devem estar visíveis:
  - Dataset de avaliação com 15 exemplos
  - Execuções dos prompts v2 (otimizados) com notas ≥ 0.8
  - Tracing detalhado de pelo menos 3 exemplos

---

## Dicas Finais

- **Lembre-se da importância da especificidade, contexto e persona** ao refatorar prompts
- **Use Few-shot Learning com 2-3 exemplos claros** para melhorar drasticamente a performance
- **Chain of Thought (CoT)** é excelente para tarefas que exigem raciocínio complexo (como análise de bugs)
- **Use o Tracing do LangSmith** como sua principal ferramenta de debug - ele mostra exatamente o que o LLM está "pensando"
- **Não altere os datasets de avaliação** - apenas os prompts em `prompts/bug_to_user_story_v2.yml`
- **Itere, itere, itere** - é normal precisar de 3-5 iterações para atingir 0.8 em todas as métricas
- **Documente seu processo** - a jornada de otimização é tão importante quanto o resultado final

---

# Documentação da Implementação

As seções abaixo (tudo a partir daqui) fazem parte do entregável desta implementação:
o processo de otimização, os resultados obtidos e as instruções de execução.

## Técnicas Aplicadas (Fase 2)

O prompt otimizado (`prompts/bug_to_user_story_v2.yml`) aplica três técnicas de
Prompt Engineering, combinadas: **Few-shot Learning** (obrigatória) + **Role
Prompting** + **Chain of Thought (CoT)**.

### 1. Few-shot Learning (obrigatória)

**Por quê:** o dataset (`datasets/bug_to_user_story.jsonl`) tem 15 exemplos
divididos em 3 níveis de complexidade (5 simples, 7 médios, 3 complexos), e cada
nível espera um **formato de saída diferente** — de um bloco simples de 5 linhas
até um documento multi-seção com títulos `=== ... ===` e tasks técnicas
numeradas. Sem exemplos concretos, o modelo não tem como adivinhar essa
gradação de formato só a partir de uma instrução textual.

**Como foi aplicado:** o `system_prompt` embute 3 exemplos completos de
entrada/saída, um por nível de complexidade, calibrados a partir da inspeção
real dos 15 exemplos do dataset:

- **Exemplo 1 (SIMPLES)** — bug de um link "Esqueci minha senha" → User Story
  curta com "Como um / Eu quero / Para que" + 5 Critérios de Aceitação em
  Given-When-Then.
- **Exemplo 2 (MÉDIO)** — bug de exportação de PDF com erro técnico (endpoint,
  Out of Memory) → mesma estrutura do Exemplo 1, acrescida de um bloco
  `Contexto Técnico:` preservando os detalhes técnicos citados no relato.
- **Exemplo 3 (COMPLEXO)** — bug de login com 3 problemas relacionados
  (segurança + performance + UX) e alto impacto de negócio → o template
  expandido `=== USER STORY PRINCIPAL === / === CRITÉRIOS DE ACEITAÇÃO ===`
  (com sub-critérios A/B/C) `/ === CRITÉRIOS TÉCNICOS === / === CONTEXTO DO
  BUG === / === TASKS TÉCNICAS SUGERIDAS ===`.

### 2. Role Prompting

**Por quê:** a v1 (`prompts/bug_to_user_story_v1.yml`) não define nenhuma
persona — o modelo não sabe se deve responder como desenvolvedor, QA ou gestor
de produto, o que gera respostas com tom inconsistente e focadas no "bug"
em vez de no "valor para o usuário" (prejudicando diretamente as métricas de
Helpfulness e Clarity).

**Como foi aplicado:** logo na primeira linha do `system_prompt`:

```
Você é um(a) Product Manager / Business Analyst sênior, especialista em
transformar relatos de bugs (reportados por usuários, QA ou suporte) em
User Stories ágeis claras, acionáveis e prontas para entrarem no backlog
de desenvolvimento.
```

Essa persona é reforçada nas Regras de Comportamento (ex.: "SEMPRE escreva a
persona ('Como um...') de forma específica ao contexto do bug... nunca
genérica como apenas 'usuário'"), garantindo que o próprio *output* também
carregue uma persona de usuário final bem definida, não só o "assistente" que
escreve a resposta.

### 3. Chain of Thought (CoT)

**Por quê:** decidir automaticamente "este bug é simples, médio ou complexo?"
e "quais critérios de aceitação capturam tudo o que foi reportado?" exige
raciocínio antes de escrever — pedir a resposta final direto, sem passos
intermediários, tende a produzir user stories incompletas nos bugs mais
complexos (que é justamente onde o dataset tem menos exemplos e mais
variação).

**Como foi aplicado:** uma seção explícita "Processo de raciocínio (siga
internamente; NÃO inclua esse raciocínio na resposta final)" com 5 passos:

```
1. Identifique quem é afetado, o que está quebrado e o valor desejado.
2. Classifique a complexidade (SIMPLES / MÉDIO / COMPLEXO).
3. Escolha o template de saída correspondente.
4. Componha preservando todo dado técnico concreto do relato original.
5. Revise: a resposta final deve conter APENAS a User Story formatada.
```

O raciocínio é deliberadamente mantido "invisível" (não deve aparecer na
resposta final) para não contaminar a comparação da métrica com a referência
do dataset, que também é só a User Story final, sem raciocínio exposto.

---

## Resultados Finais

O prompt otimizado (`igormoises/bug_to_user_story_v2`) foi avaliado com o
ciclo `push_prompts.py` → `evaluate.py` contra os **15 exemplos** do dataset
e atingiu **todas as 5 métricas >= 0.8** — status **APROVADO**.

**Configuração da avaliação:**

- Provider: **OpenAI**
- Modelo que responde (`LLM_MODEL`): `gpt-5.4-mini`
- Modelo juiz (`EVAL_MODEL`): `gpt-5.4`
- Prompt avaliado: `igormoises/bug_to_user_story_v2` (público no Hub)
- Projeto LangSmith: `prompt-optimization-challenge`
- Dataset de avaliação: `prompt-optimization-challenge-eval` (15 exemplos)

**Relatório final do `evaluate.py`:**

```
Prompt: igormoises/bug_to_user_story_v2

Métricas Derivadas:
  - Helpfulness: 0.84 OK
  - Correctness: 0.83 OK

Métricas Base:
  - F1-Score: 0.86 OK
  - Clarity: 0.87 OK
  - Precision: 0.81 OK

MÉDIA GERAL: 0.8410

STATUS: APROVADO - Todas as métricas >= 0.8
```

**Tabela comparativa (v1 vs v2):**

| Métrica | v1 (baseline)* | v2 (otimizado) |
|---|---|---|
| Helpfulness | 0.45 | **0.84** |
| Correctness | 0.52 | **0.83** |
| F1-Score | 0.48 | **0.86** |
| Clarity | 0.50 | **0.87** |
| Precision | 0.46 | **0.81** |
| **Média geral** | **~0.48** | **0.8410** |

> \* Os valores da coluna **v1** correspondem ao exemplo ilustrativo do
> enunciado do desafio (o baseline intencionalmente ruim). O prompt `v1`
> **não foi avaliado neste ambiente** — o `evaluate.py` está fixado no
> prompt `bug_to_user_story_v2`. Se desejar substituir esses valores por uma
> medição real do `v1`, é possível executá-la (envolve uma nova rodada de
> avaliação). Os valores da coluna **v2 são medições reais** da execução
> descrita acima.

**Evidências no LangSmith:**

- Prompt público: `igormoises/bug_to_user_story_v2` em
  https://smith.langchain.com/prompts
- Dashboard de execuções (dataset com 15 exemplos + tracing detalhado por
  exemplo): evidenciado abaixo através dos screenshots do experimento, do
  dataset e do tracing capturados diretamente na interface do LangSmith.

![Dashboard do experimento no LangSmith](dash_experimento_lang_smith.png)
*Experimento `bug_to_user_story_v2` com as 5 métricas de resumo (Helpfulness, Correctness, F1-Score, Clarity, Precision) registradas para os 15 exemplos do dataset.*

![Dataset de avaliação no LangSmith](dataset_lang_smith.png)
*Dataset `prompt-optimization-challenge-eval` com os 15 exemplos utilizados na avaliação.*

![Tracing detalhado no LangSmith](traces_lang_smith.png)
*Tracing detalhado de um dos exemplos, mostrando a execução do prompt e os scores atribuídos pelo LLM-juiz.*

**Resumo da jornada de otimização (6 iterações):** o gargalo até a última
iteração foi o **F1-Score**, que ficou preso em ~0.77 por **recall baixo** —
a resposta não cobria detalhes técnicos que as referências do dataset
esperavam (ex.: RecyclerView/ViewHolder, índices, sanitização), mas que não
estavam nos relatos de bug originais. A regra "nunca inventar" protegia a
precision mas derrubava o recall. A correção decisiva foi **distinguir FATOS
(proibido inventar: números, métricas, nomes) de SOLUÇÕES técnicas de domínio
(esperado propor na seção "Critérios Técnicos")**, reforçada por um exemplo
few-shot médio. Isso elevou o F1 de ~0.77 para **0.86**, sem derrubar a
precision.

## Como Executar

### Pré-requisitos

- Python 3.9+ (este projeto foi validado com Python 3.13; evite o Python
  3.14 mais recente do sistema caso ele não tenha builds pré-compilados de
  `pydantic-core` disponíveis ainda — use `python3.13` ou outra versão
  3.9-3.13 se isso acontecer)
- Uma conta no [LangSmith](https://smith.langchain.com/) com uma API Key
- Uma API Key da OpenAI **ou** da Google (Gemini), conforme o provider
  escolhido

### 1. Configurar o ambiente

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edite o `.env` e preencha (deixando descomentado apenas o bloco do provider
escolhido):

- `LANGSMITH_API_KEY` — sua chave do LangSmith
- `USERNAME_LANGSMITH_HUB` — seu usuário no LangSmith Hub (veja no ícone de
  cadeado de qualquer prompt seu já publicado)
- `LLM_PROVIDER=google` (gratuito, com limite de 15 req/min e 1500 req/dia)
  **ou** `LLM_PROVIDER=openai`
- `GOOGLE_API_KEY` **ou** `OPENAI_API_KEY`, conforme o provider escolhido

### 2. Pull do prompt base (v1)

```bash
python src/pull_prompts.py
```

Reproduz localmente, em `prompts/bug_to_user_story_v1.yml`, o prompt
`leonanluppi/bug_to_user_story_v1` publicado no Hub.

### 3. Rodar os testes estruturais locais (rápido, sem rede)

```bash
pytest tests/test_prompts.py -v
```

Confirma que `prompts/bug_to_user_story_v2.yml` tem persona, formato,
exemplos few-shot, nenhum `[TODO]` e pelo menos 2 técnicas declaradas —
antes de gastar um ciclo de publicação/avaliação com um prompt
estruturalmente quebrado.

### 4. Publicar o prompt otimizado (v2)

```bash
python src/push_prompts.py
```

Valida a estrutura do `prompts/bug_to_user_story_v2.yml` e publica em
`{USERNAME_LANGSMITH_HUB}/bug_to_user_story_v2` no Hub, como versão pública.

### 5. Avaliar

```bash
python src/evaluate.py
```

Executa os 15 exemplos do dataset contra a versão `v2` publicada e reporta
as 5 métricas (Helpfulness, Correctness, F1-Score, Clarity, Precision), com
veredito final aprovado somente se **todas** estiverem `>= 0.8`.

### 6. Iterar

Se alguma métrica ficar abaixo de 0.8: edite
`prompts/bug_to_user_story_v2.yml`, rode novamente os passos 3-5, e repita
(espera-se de 3 a 5 rodadas) até todas as métricas passarem.
