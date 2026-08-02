# Especificação de Funcionalidade: Pipeline de Pull, Otimização e Avaliação de Prompts

**Branch da Funcionalidade**: `001-prompt-optimization-evaluation`

**Criado em**: 2026-07-28

**Status**: Rascunho

**Entrada**: Descrição do usuário: "Pull, Otimização e Avaliação de Prompts com LangChain e LangSmith — pull a low-quality bug-report-to-user-story prompt from the LangSmith Prompt Hub, refactor it with few-shot plus at least one advanced prompt-engineering technique, push the optimized version back to the Hub as a public versioned artifact, and evaluate it with an LLM-as-judge pipeline until Helpfulness, Correctness, F1-Score, Clarity, and Precision all score >= 0.8."

## Cenários de Usuário e Testes *(obrigatório)*

### História de Usuário 1 - Recuperar o prompt base do Hub (Prioridade: P1)

Como pessoa responsável por executar o pipeline, preciso trazer o prompt de baixa qualidade existente do LangSmith Prompt Hub para um arquivo local, para ter um ponto de partida concreto e inspecionável que possa ser analisado e melhorado.

**Por que esta prioridade**: Nada mais no pipeline pode começar sem uma cópia local do prompt base para estudar suas fraquezas.

**Teste Independente**: Pode ser totalmente testado executando a etapa de pull com credenciais válidas e confirmando que um arquivo YAML local contendo o system prompt, o user prompt e os metadados do prompt base agora existe e corresponde ao que está publicado no Hub.

**Cenários de Aceitação**:

1. **Dado** que credenciais válidas do Hub estão configuradas, **Quando** a etapa de pull é executada, **Então** o prompt base é salvo localmente como YAML com seu system prompt, user prompt e metadados intactos.
2. **Dado** que o arquivo base local já existe de um pull anterior, **Quando** a etapa de pull é executada novamente, **Então** o arquivo é atualizado para corresponder ao conteúdo atual do Hub sem exigir limpeza manual.

---

### História de Usuário 2 - Publicar o prompt otimizado como um artefato público e versionado do Hub (Prioridade: P1)

Como pessoa responsável por executar o pipeline, preciso publicar meu prompt otimizado de volta no Hub, de forma pública e sob um novo nome de versão, com metadados descrevendo quais técnicas apliquei, para que a etapa de avaliação e qualquer revisor possam acessar exatamente o que foi publicado.

**Por que esta prioridade**: A etapa de avaliação e qualquer revisão externa só observam o que está publicado no Hub, não os arquivos locais — sem uma publicação pública bem-sucedida, nada a jusante pode ser verificado.

**Teste Independente**: Pode ser totalmente testado ao criar um arquivo de prompt otimizado estruturalmente válido, executar a etapa de publicação e confirmar que a nova versão aparece no painel do Hub sob o nome esperado, está publicamente acessível e carrega os metadados de técnica declarados.

**Cenários de Aceitação**:

1. **Dado** um arquivo de prompt otimizado que atende a todos os requisitos estruturais (persona, exemplos few-shot, formato de saída exigido, sem placeholders remanescentes, pelo menos duas técnicas declaradas), **Quando** a etapa de publicação é executada, **Então** ele é enviado ao Hub sob o namespace do autor como uma nova versão pública com seus metadados.
2. **Dado** um arquivo de prompt otimizado que está sem um elemento obrigatório (ex.: sem exemplos few-shot, ou um marcador de placeholder remanescente), **Quando** a etapa de publicação é executada, **Então** a publicação é rejeitada com uma descrição clara do que está faltando, e nada é enviado ao Hub.

---

### História de Usuário 3 - Pontuar o prompt publicado em relação ao dataset fixo (Prioridade: P1)

Como pessoa responsável por executar o pipeline, preciso rodar cada exemplo do dataset fixo de relatos de bug através do prompt otimizado atualmente publicado e receber um relatório claro de aprovação/reprovação por métrica, para saber se o prompt está bom o suficiente ou precisa de mais uma iteração.

**Por que esta prioridade**: Este é o verdadeiro gate de sucesso do pipeline — tudo o mais existe para produzir um prompt que consiga superar essa barra.

**Teste Independente**: Pode ser totalmente testado executando a etapa de avaliação contra uma versão de prompt publicada e confirmando que um relatório é produzido mostrando uma pontuação numérica e uma flag de aprovação/reprovação para cada uma das 5 métricas, além de um veredito geral de aprovação/reprovação.

**Cenários de Aceitação**:

1. **Dado** que um prompt otimizado está publicado no Hub, **Quando** a etapa de avaliação é executada, **Então** todos os 15 exemplos do dataset são processados e uma pontuação para cada uma das métricas Helpfulness, Correctness, F1-Score, Clarity e Precision é reportada, cada uma individualmente marcada como aprovada ou reprovada em relação ao limiar de 0.8.
2. **Dado** que todas as 5 métricas pontuam pelo menos 0.8, **Quando** a etapa de avaliação termina, **Então** o veredito geral é reportado como aprovado.
3. **Dado** que pelo menos uma métrica pontua abaixo de 0.8 mesmo que a média das 5 seja igual ou superior a 0.8, **Quando** a etapa de avaliação termina, **Então** o veredito geral é reportado como não aprovado, e a(s) métrica(s) reprovada(s) específica(s) são nomeadas.

---

### História de Usuário 4 - Detectar problemas estruturais localmente antes de publicar (Prioridade: P2)

Como pessoa responsável por executar o pipeline, preciso de uma verificação local e rápida da estrutura do meu prompt otimizado (persona presente, exemplos presentes, formato exigido referenciado, sem placeholders remanescentes, contagem mínima de técnicas) que não exija acesso ao Hub ou a LLMs, para detectar erros óbvios antes de gastar um ciclo de publicação e avaliação com eles.

**Por que esta prioridade**: Isso acelera significativamente a iteração, mas não é, por si só, o gate de aprovação/reprovação do desafio — a avaliação do Hub é definitiva.

**Teste Independente**: Pode ser totalmente testado executando as verificações estruturais locais tanto em um arquivo de prompt deliberadamente quebrado (esperando falhas) quanto em um arquivo de prompt bem formado (esperando que todas as verificações passem), sem necessidade de acesso à rede.

**Cenários de Aceitação**:

1. **Dado** um arquivo de prompt otimizado sem uma definição de persona, **Quando** as verificações estruturais são executadas, **Então** a verificação relevante falha e identifica claramente a persona ausente.
2. **Dado** um arquivo de prompt otimizado que satisfaz todas as regras estruturais, **Quando** as verificações estruturais são executadas, **Então** todas as verificações passam.

---

### História de Usuário 5 - Iterar e documentar a jornada de otimização (Prioridade: P3)

Como pessoa responsável por executar o pipeline, preciso repetir o ciclo de editar → publicar → avaliar ao longo de várias rodadas e manter um registro do que mudou e de como as pontuações evoluíram, para que o resultado final seja reprodutível e o raciocínio por trás dele seja visível para um revisor.

**Por que esta prioridade**: Valioso para transparência e avaliação, mas o pipeline está funcionalmente completo assim que as Histórias 1-4 funcionam; esta história trata de capturar o processo, não de habilitar uma nova capacidade.

**Teste Independente**: Pode ser totalmente testado realizando pelo menos um ciclo completo de editar/publicar/avaliar e confirmando que as pontuações resultantes e as escolhas de técnica por trás delas estão registradas em algum lugar que um revisor possa ler sem reexecutar o pipeline.

**Cenários de Aceitação**:

1. **Dado** que duas ou mais iterações de otimização foram realizadas, **Quando** um revisor observa a documentação do projeto, **Então** ele consegue ver quais técnicas foram aplicadas em cada etapa e as pontuações de métrica resultantes, incluindo uma comparação entre o baseline original e a versão final otimizada.

---

### Casos de Borda

- O que acontece quando o Hub está inacessível ou as credenciais são inválidas durante uma tentativa de pull ou publicação? A etapa DEVE falhar com um erro claro e acionável, em vez de silenciosamente produzir um arquivo vazio ou parcial.
- O que acontece quando a etapa de avaliação é executada antes de qualquer versão otimizada ter sido publicada? A etapa DEVE falhar com um erro claro indicando que nenhuma versão publicada foi encontrada, em vez de avaliar conteúdo obsoleto ou inexistente.
- O que acontece quando o provedor de LLM configurado impõe um limite de taxa no meio da avaliação (notadamente os limites do nível gratuito do Gemini)? O pipeline DEVE ser capaz de concluir a avaliação completa dos 15 exemplos sem descartar exemplos silenciosamente, mesmo que isso exija espaçar as requisições.
- O que acontece quando apenas algumas métricas reprovam o limiar de 0.8 mesmo que a média das 5 ainda seja >= 0.8? O veredito reportado DEVE ser "não aprovado" e DEVE nomear explicitamente cada métrica que reprovou, já que a condição de aprovação é por métrica, não baseada na média.
- O que acontece quando uma tentativa de publicação tem como alvo um nome de prompt sem o próprio namespace do autor no Hub? A etapa DEVE rejeitar a tentativa em vez de publicar sob um nome incorreto ou ambíguo.
- O que acontece quando alguém edita o arquivo de prompt base congelado ou o dataset fixo? Isso está fora do escopo do pipeline prevenir programaticamente, mas o processo do projeto DEVE tratar ambos como entradas somente leitura.

## Requisitos *(obrigatório)*

### Requisitos Funcionais

- **FR-001**: O sistema DEVE recuperar o prompt base `leonanluppi/bug_to_user_story_v1` do LangSmith Prompt Hub e persisti-lo localmente como um arquivo YAML, preservando seu system prompt, user prompt e metadados.
- **FR-002**: O sistema DEVE suportar a criação de uma versão de prompt otimizada como um arquivo YAML contendo, no mínimo: uma descrição, um system prompt, um user prompt, um rótulo de versão e uma lista de pelo menos duas técnicas de engenharia de prompt aplicadas (sendo few-shot learning obrigatória entre elas).
- **FR-003**: O conteúdo do prompt otimizado DEVE incluir uma persona/papel definido, regras comportamentais explícitas, pelo menos um exemplo few-shot de entrada/saída trabalhado, orientação para lidar com entradas de casos de borda, e uma separação clara de responsabilidades entre o system prompt e o user prompt.
- **FR-004**: O sistema DEVE publicar o prompt otimizado no Hub sob o próprio namespace do autor como um artefato distintamente versionado e publicamente legível, anexando metadados descritivos (tags, descrição e as técnicas aplicadas).
- **FR-005**: O sistema DEVE validar a estrutura do prompt otimizado — system prompt não vazio, persona presente, formato de saída exigido referenciado, exemplos few-shot presentes, sem marcadores de placeholder remanescentes, e um mínimo de duas técnicas declaradas — e DEVE recusar a publicação de uma versão que falhe nessa validação, reportando quais verificações falharam.
- **FR-006**: O sistema DEVE avaliar a versão do prompt otimizado atualmente publicada, recuperada diretamente do Hub — nunca uma cópia local não publicada — sempre que uma avaliação for executada.
- **FR-007**: O sistema DEVE executar cada um dos 15 exemplos fixos do dataset através do prompt avaliado e pontuar cada exemplo em 5 métricas: Helpfulness, Correctness, F1-Score, Clarity e Precision.
- **FR-008**: O sistema DEVE reportar, para cada uma das 5 métricas, sua pontuação agregada e se essa pontuação individualmente atinge ou supera 0.8.
- **FR-009**: O sistema DEVE derivar um veredito geral de "aprovado" somente quando todas as 5 métricas individualmente atingirem ou superarem 0.8; qualquer métrica abaixo de 0.8 DEVE produzir um veredito geral de "não aprovado" que nomeie cada métrica reprovada, independentemente da média entre as 5.
- **FR-010**: O sistema DEVE fornecer uma suíte de testes estruturais local e automatizada — executável sem acesso à rede do Hub ou de LLM — que verifique o arquivo de prompt otimizado quanto a: um system prompt presente, uma persona/papel definido, uma referência ao formato de saída exigido em Markdown/User Story, presença de exemplos few-shot, ausência de marcadores de placeholder remanescentes, e pelo menos duas técnicas declaradas.
- **FR-011**: O sistema DEVE suportar pelo menos dois provedores de LLM intercambiáveis (OpenAI e Google Gemini) tanto para o papel de resposta quanto para o de julgamento, selecionáveis via configuração sem alterações de código.
- **FR-012**: O sistema DEVE obter todas as credenciais (Hub e provedor de LLM) apenas da configuração de ambiente local, e NÃO DEVE persistir valores reais de credenciais em nenhum arquivo que faça parte da saída compartilhável/publicada do projeto.
- **FR-013**: O sistema DEVE manter o arquivo de prompt base e o dataset fixo de 15 exemplos inalterados ao longo de todo o processo de otimização e avaliação.
- **FR-014**: A documentação do projeto DEVE registrar, por iteração de otimização, quais técnicas foram aplicadas, a justificativa de cada uma, e as pontuações de métrica resultantes, incluindo uma comparação entre as pontuações do prompt base e as da versão final otimizada.

### Entidades-Chave

- **Versão de Prompt**: Um artefato de prompt nomeado e versionado (base ou otimizado) com uma descrição, texto de system prompt, texto de user prompt, um rótulo de versão e (para versões otimizadas) uma lista de nomes de técnicas aplicadas e tags.
- **Exemplo de Relato de Bug**: Uma entrada no dataset fixo de avaliação, pareando uma descrição de relato de bug com uma user story de referência e um nível de complexidade (simples, médio ou complexo).
- **Execução de Avaliação**: Uma única execução da etapa de avaliação contra uma versão de prompt publicada, produzindo um conjunto de resultados por exemplo e agregado.
- **Pontuação de Métrica**: Uma métrica nomeada (Helpfulness, Correctness, F1-Score, Clarity ou Precision) com um valor numérico entre 0 e 1 e uma flag de aprovação/reprovação relativa ao limiar de 0.8.

## Critérios de Sucesso *(obrigatório)*

### Resultados Mensuráveis

- **SC-001**: O prompt otimizado atinge uma pontuação de pelo menos 0.8 nas 5 métricas de avaliação (Helpfulness, Correctness, F1-Score, Clarity, Precision) na mesma execução de avaliação.
- **SC-002**: O prompt base pode ser recuperado do Hub para um arquivo local e inspecionável com um único comando, concluindo em menos de um minuto sob condições normais de rede.
- **SC-003**: Um ciclo completo de otimização (editar o prompt, publicá-lo, avaliá-lo, ler o relatório) pode ser concluído em menos de 5 minutos de etapas ativas, excluindo qualquer espera causada por limites de taxa do provedor, suportando o fluxo de trabalho esperado de 3-5 iterações.
- **SC-004**: 100% das verificações estruturais locais passam antes que o prompt otimizado final seja publicado, com zero dessas verificações exigindo acesso a rede ou a LLM para serem executadas.
- **SC-005**: Um revisor consegue encontrar, na documentação do projeto, uma única comparação lado a lado mostrando as pontuações do prompt base e do prompt otimizado final em todas as 5 métricas.
- **SC-006**: Cada um dos 15 exemplos do dataset aparece nos resultados de cada execução de avaliação, e traces de execução detalhados por exemplo estão disponíveis para pelo menos 3 deles.

## Premissas

- A pessoa que executa o pipeline já possui credenciais válidas do LangSmith e do provedor de LLM (OpenAI ou Google) e as fornece via configuração de ambiente local; obter essas credenciais está fora do escopo desta funcionalidade.
- Apenas o fluxo de otimização de bug-report-para-user-story está no escopo; suportar outros temas ou datasets de prompt está fora do escopo.
- O dataset fixo de 15 exemplos e o arquivo de prompt base são entradas autoritativas e somente leitura durante toda a vida desta funcionalidade.
- "Publicamente acessível" significa visível a qualquer pessoa com o link do Hub ou acesso ao painel, sob o próprio modelo de compartilhamento da plataforma Hub; nenhuma camada adicional de controle de acesso precisa ser construída.
- A avaliação sempre tem como alvo a versão do Hub mais recentemente publicada do prompt otimizado; edições locais que ainda não foram publicadas não são avaliadas.
- Os limites de taxa do provedor Gemini no nível gratuito (15 requisições/minuto, 1500/dia) são uma restrição operacional aceita para ser administrada, não um defeito que exija redesenho da abordagem de avaliação.
- Espera-se e é aceitável que sejam necessárias de três a cinco iterações de otimização para atingir o limiar de 0.8 em todas as métricas; isso não é um requisito de tentativa única.
