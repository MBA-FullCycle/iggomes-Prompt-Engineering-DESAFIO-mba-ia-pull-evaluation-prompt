"""
Módulo de métricas customizadas para avaliação de prompts.

Este módulo implementa métricas gerais e específicas para Bug to User Story:

MÉTRICAS GERAIS (3):
1. F1-Score: Balanceamento entre Precision e Recall
2. Clarity: Clareza e estrutura da resposta
3. Precision: Informações corretas e relevantes

MÉTRICAS ESPECÍFICAS PARA BUG TO USER STORY (4):
4. Tone Score: Tom profissional e empático
5. Acceptance Criteria Score: Qualidade dos critérios de aceitação
6. User Story Format Score: Formato correto (Como... Eu quero... Para que...)
7. Completeness Score: Completude e contexto técnico

Suporta múltiplos providers de LLM:
- OpenAI (gpt-4o, gpt-4o-mini)
- Google Gemini (gemini-2.5-flash)

Configure o provider no arquivo .env através da variável LLM_PROVIDER.
"""

import os
import json
import re
from typing import Dict, Any
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage
from utils import get_eval_llm

load_dotenv()  # Carrega as variáveis definidas no arquivo .env para o ambiente do processo


def get_evaluator_llm():
    """
    Retorna o LLM configurado para avaliação.
    Suporta OpenAI e Google Gemini baseado no .env
    """
    return get_eval_llm(temperature=0)  # Retorna o LLM juiz (EVAL_MODEL) com temperatura 0 para julgamentos determinísticos


def extract_json_from_response(response_text: str) -> Dict[str, Any]:
    """
    Extrai JSON de uma resposta de LLM que pode conter texto adicional.
    """
    try:
        # Tentar parsear diretamente
        return json.loads(response_text)  # Tenta interpretar a resposta inteira como um JSON válido
    except json.JSONDecodeError:  # Caso a resposta não seja um JSON puro (ex.: veio com texto ao redor)
        # Tentar encontrar JSON no meio do texto
        start = response_text.find('{')  # Localiza a posição do primeiro "{" na resposta
        end = response_text.rfind('}') + 1  # Localiza a posição logo após o último "}" na resposta

        if start != -1 and end > start:  # Verifica se foi encontrado um bloco "{...}" coerente
            try:
                json_str = response_text[start:end]  # Extrai apenas o trecho entre o primeiro "{" e o último "}"
                return json.loads(json_str)  # Tenta fazer o parse desse trecho como JSON
            except json.JSONDecodeError:  # Caso o trecho extraído também não seja válido
                pass  # Ignora o erro e segue para o fallback abaixo

        # Se não conseguir extrair, retornar valores default
        print(f"Não foi possível extrair JSON da resposta: {response_text[:200]}...")  # Loga os primeiros 200 caracteres da resposta problemática
        return {"score": 0.0, "reasoning": "Erro ao processar resposta"}  # Retorna um resultado padrão indicando falha de parsing


def evaluate_f1_score(question: str, answer: str, reference: str) -> Dict[str, Any]:
    """
    Calcula F1-Score usando LLM-as-Judge.

    F1-Score = 2 * (Precision * Recall) / (Precision + Recall)

    Args:
        question: Pergunta feita pelo usuário
        answer: Resposta gerada pelo prompt
        reference: Resposta esperada (ground truth)

    Returns:
        Dict com score e reasoning:
        {
            "score": 0.95,
            "precision": 0.9,
            "recall": 0.99,
            "reasoning": "Explicação do LLM..."
        }
    """
    # Rubrica enviada ao LLM-juiz: pede uma nota de Precision e uma de Recall (0.0-1.0) comparando answer x reference, para calcular o F1 a partir delas
    evaluator_prompt = f"""
Você é um avaliador especializado em medir a qualidade de respostas geradas por IA.

Sua tarefa é calcular PRECISION e RECALL para determinar o F1-Score.

PERGUNTA DO USUÁRIO:
{question}

RESPOSTA ESPERADA (Ground Truth):
{reference}

RESPOSTA GERADA PELO MODELO:
{answer}

INSTRUÇÕES:

1. PRECISION (0.0 a 1.0):
   - Quantas informações na resposta gerada são CORRETAS e RELEVANTES?
   - Penalizar informações incorretas, inventadas ou desnecessárias
   - 1.0 = todas informações são corretas e relevantes
   - 0.0 = nenhuma informação é correta ou relevante

2. RECALL (0.0 a 1.0):
   - Quantas informações da resposta esperada estão PRESENTES na resposta gerada?
   - Penalizar informações importantes que foram omitidas
   - 1.0 = todas informações importantes estão presentes
   - 0.0 = nenhuma informação importante está presente

3. RACIOCÍNIO:
   - Explique brevemente sua avaliação
   - Cite exemplos específicos do que estava correto/incorreto

IMPORTANTE: Retorne APENAS um objeto JSON válido no formato:
{{
  "precision": <valor entre 0.0 e 1.0>,
  "recall": <valor entre 0.0 e 1.0>,
  "reasoning": "<sua explicação em até 100 palavras>"
}}

NÃO adicione nenhum texto antes ou depois do JSON.
"""

    try:
        llm = get_evaluator_llm()  # Obtém o LLM configurado para atuar como juiz
        response = llm.invoke([HumanMessage(content=evaluator_prompt)])  # Envia a rubrica ao LLM-juiz e recebe a resposta
        result = extract_json_from_response(response.content)  # Extrai o objeto JSON (precision, recall, reasoning) da resposta

        precision = float(result.get("precision", 0.0))  # Lê a nota de precision retornada, com 0.0 como padrão
        recall = float(result.get("recall", 0.0))  # Lê a nota de recall retornada, com 0.0 como padrão

        # Calcular F1-Score
        if (precision + recall) > 0:  # Evita divisão por zero quando ambas as notas são 0.0
            f1_score = 2 * (precision * recall) / (precision + recall)  # Aplica a fórmula padrão do F1-Score (média harmônica)
        else:  # Caso precision e recall sejam ambos 0.0
            f1_score = 0.0  # Define o F1-Score como 0.0 diretamente, sem calcular a fórmula

        return {  # Monta o dicionário de retorno com o score final e os componentes usados no cálculo
            "score": round(f1_score, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "reasoning": result.get("reasoning", "")
        }

    except Exception as e:  # Captura qualquer erro na chamada ao LLM ou no processamento da resposta
        print(f"Erro ao avaliar F1-Score: {e}")  # Exibe a mensagem do erro ocorrido
        return {  # Retorna um resultado zerado, sinalizando falha na avaliação
            "score": 0.0,
            "precision": 0.0,
            "recall": 0.0,
            "reasoning": f"Erro na avaliação: {str(e)}"
        }


def evaluate_clarity(question: str, answer: str, reference: str) -> Dict[str, Any]:
    """
    Avalia a clareza e estrutura da resposta usando LLM-as-Judge.

    Critérios:
    - Organização e estrutura clara
    - Linguagem simples e direta
    - Ausência de ambiguidade
    - Fácil de entender

    Args:
        question: Pergunta feita pelo usuário
        answer: Resposta gerada pelo prompt
        reference: Resposta esperada (ground truth)

    Returns:
        Dict com score e reasoning:
        {
            "score": 0.92,
            "reasoning": "Explicação do LLM..."
        }
    """
    # Rubrica enviada ao LLM-juiz: pede uma única nota (0.0-1.0) de clareza, calculada como média de organização, linguagem, ausência de ambiguidade e concisão
    evaluator_prompt = f"""
Você é um avaliador especializado em medir a CLAREZA de respostas geradas por IA.

PERGUNTA DO USUÁRIO:
{question}

RESPOSTA GERADA PELO MODELO:
{answer}

RESPOSTA ESPERADA (Referência):
{reference}

INSTRUÇÕES:

Avalie a CLAREZA da resposta gerada com base nos critérios:

1. ORGANIZAÇÃO (0.0 a 1.0):
   - A resposta tem estrutura lógica e bem organizada?
   - Informações estão em ordem sensata?

2. LINGUAGEM (0.0 a 1.0):
   - Usa linguagem simples e direta?
   - Evita jargões desnecessários?
   - Fácil de entender?

3. AUSÊNCIA DE AMBIGUIDADE (0.0 a 1.0):
   - A resposta é clara e sem ambiguidades?
   - Não deixa dúvidas sobre o que está sendo comunicado?

4. CONCISÃO (0.0 a 1.0):
   - É concisa sem ser curta demais?
   - Não tem informações redundantes?

Calcule a MÉDIA dos 4 critérios para obter o score final.

IMPORTANTE: Retorne APENAS um objeto JSON válido no formato:
{{
  "score": <valor entre 0.0 e 1.0>,
  "reasoning": "<explicação detalhada da avaliação em até 100 palavras>"
}}

NÃO adicione nenhum texto antes ou depois do JSON.
"""

    try:
        llm = get_evaluator_llm()  # Obtém o LLM configurado para atuar como juiz
        response = llm.invoke([HumanMessage(content=evaluator_prompt)])  # Envia a rubrica ao LLM-juiz e recebe a resposta
        result = extract_json_from_response(response.content)  # Extrai o objeto JSON (score, reasoning) da resposta

        score = float(result.get("score", 0.0))  # Lê a nota de clareza retornada, com 0.0 como padrão

        return {  # Monta o dicionário de retorno com o score e a justificativa
            "score": round(score, 4),
            "reasoning": result.get("reasoning", "")
        }

    except Exception as e:  # Captura qualquer erro na chamada ao LLM ou no processamento da resposta
        print(f"Erro ao avaliar Clarity: {e}")  # Exibe a mensagem do erro ocorrido
        return {  # Retorna um resultado zerado, sinalizando falha na avaliação
            "score": 0.0,
            "reasoning": f"Erro na avaliação: {str(e)}"
        }


def evaluate_precision(question: str, answer: str, reference: str) -> Dict[str, Any]:
    """
    Avalia a precisão da resposta usando LLM-as-Judge.

    Critérios:
    - Ausência de informações inventadas (alucinações)
    - Resposta focada na pergunta
    - Informações corretas e verificáveis

    Args:
        question: Pergunta feita pelo usuário
        answer: Resposta gerada pelo prompt
        reference: Resposta esperada (ground truth)

    Returns:
        Dict com score e reasoning:
        {
            "score": 0.98,
            "reasoning": "Explicação do LLM..."
        }
    """

    # Rubrica enviada ao LLM-juiz: pede uma única nota (0.0-1.0) de precisão, calculada como média de ausência de alucinações, foco na pergunta e correção factual
    evaluator_prompt = f"""
Você é um avaliador especializado em detectar PRECISÃO e ALUCINAÇÕES em respostas de IA.

PERGUNTA DO USUÁRIO:
{question}

RESPOSTA GERADA PELO MODELO:
{answer}

RESPOSTA ESPERADA (Ground Truth):
{reference}

INSTRUÇÕES:

Avalie a PRECISÃO da resposta gerada:

1. AUSÊNCIA DE ALUCINAÇÕES (0.0 a 1.0):
   - A resposta contém informações INVENTADAS ou não verificáveis?
   - Todas as afirmações são baseadas em fatos?
   - 1.0 = nenhuma alucinação detectada
   - 0.0 = resposta cheia de informações inventadas

2. FOCO NA PERGUNTA (0.0 a 1.0):
   - A resposta responde EXATAMENTE o que foi perguntado?
   - Não divaga ou adiciona informações não solicitadas?
   - 1.0 = totalmente focada
   - 0.0 = completamente fora do tópico

3. CORREÇÃO FACTUAL (0.0 a 1.0):
   - As informações estão CORRETAS quando comparadas com a referência?
   - Não há erros ou imprecisões?
   - 1.0 = todas informações corretas
   - 0.0 = informações incorretas

Calcule a MÉDIA dos 3 critérios para obter o score final.

IMPORTANTE: Retorne APENAS um objeto JSON válido no formato:
{{
  "score": <valor entre 0.0 e 1.0>,
  "reasoning": "<explicação detalhada em até 100 palavras, cite exemplos>"
}}

NÃO adicione nenhum texto antes ou depois do JSON.
"""

    try:
        llm = get_evaluator_llm()  # Obtém o LLM configurado para atuar como juiz
        response = llm.invoke([HumanMessage(content=evaluator_prompt)])  # Envia a rubrica ao LLM-juiz e recebe a resposta
        result = extract_json_from_response(response.content)  # Extrai o objeto JSON (score, reasoning) da resposta

        score = float(result.get("score", 0.0))  # Lê a nota de precisão retornada, com 0.0 como padrão

        return {  # Monta o dicionário de retorno com o score e a justificativa
            "score": round(score, 4),
            "reasoning": result.get("reasoning", "")
        }

    except Exception as e:  # Captura qualquer erro na chamada ao LLM ou no processamento da resposta
        print(f"Erro ao avaliar Precision: {e}")  # Exibe a mensagem do erro ocorrido
        return {  # Retorna um resultado zerado, sinalizando falha na avaliação
            "score": 0.0,
            "reasoning": f"Erro na avaliação: {str(e)}"
        }


def evaluate_tone_score(bug_report: str, user_story: str, reference: str) -> Dict[str, Any]:
    """
    Avalia o tom da user story (profissional e empático).

    Critérios específicos para Bug to User Story:
    - Tom profissional mas não excessivamente técnico
    - Empatia com o usuário afetado pelo bug
    - Foco em valor de negócio, não apenas correção técnica
    - Linguagem positiva (o que o usuário QUER fazer, não só o que não funciona)

    Args:
        bug_report: Descrição do bug original
        user_story: User story gerada pelo prompt
        reference: User story esperada (ground truth)

    Returns:
        Dict com score e reasoning
    """
    # Rubrica enviada ao LLM-juiz: métrica específica do domínio (não usada no pipeline de evaluate.py), mede tom profissional, empatia, foco em valor e linguagem positiva
    evaluator_prompt = f"""
Você é um avaliador especializado em User Stories ágeis.

BUG REPORT ORIGINAL:
{bug_report}

USER STORY GERADA:
{user_story}

USER STORY ESPERADA (Referência):
{reference}

INSTRUÇÕES:

Avalie o TOM da user story gerada com base nos critérios:

1. PROFISSIONALISMO (0.0 a 1.0):
   - Usa linguagem profissional e apropriada para documentação?
   - Evita jargões excessivos ou linguagem muito informal?
   - Mantém padrão de qualidade de documentação ágil?

2. EMPATIA COM USUÁRIO (0.0 a 1.0):
   - Demonstra compreensão do impacto do bug no usuário?
   - Foca na necessidade/frustração do usuário?
   - Usa linguagem centrada no usuário ("Como um... eu quero...")?

3. FOCO EM VALOR (0.0 a 1.0):
   - Articula claramente o valor de negócio da solução?
   - Vai além de "consertar o bug" e explica o benefício?
   - Usa a estrutura "para que eu possa..." com valor real?

4. LINGUAGEM POSITIVA (0.0 a 1.0):
   - Foca no que o usuário QUER fazer (não só no que está quebrado)?
   - Tom construtivo e orientado a solução?
   - Evita linguagem negativa ou culpabilizante?

Calcule a MÉDIA dos 4 critérios para obter o score final.

IMPORTANTE: Retorne APENAS um objeto JSON válido no formato:
{{
  "score": <valor entre 0.0 e 1.0>,
  "reasoning": "<explicação detalhada em até 150 palavras>"
}}

NÃO adicione nenhum texto antes ou depois do JSON.
"""

    try:
        llm = get_evaluator_llm()  # Obtém o LLM configurado para atuar como juiz
        response = llm.invoke([HumanMessage(content=evaluator_prompt)])  # Envia a rubrica ao LLM-juiz e recebe a resposta
        result = extract_json_from_response(response.content)  # Extrai o objeto JSON (score, reasoning) da resposta

        score = float(result.get("score", 0.0))  # Lê a nota de tom retornada, com 0.0 como padrão

        return {  # Monta o dicionário de retorno com o score e a justificativa
            "score": round(score, 4),
            "reasoning": result.get("reasoning", "")
        }

    except Exception as e:  # Captura qualquer erro na chamada ao LLM ou no processamento da resposta
        print(f"Erro ao avaliar Tone Score: {e}")  # Exibe a mensagem do erro ocorrido
        return {  # Retorna um resultado zerado, sinalizando falha na avaliação
            "score": 0.0,
            "reasoning": f"Erro na avaliação: {str(e)}"
        }


def evaluate_acceptance_criteria_score(bug_report: str, user_story: str, reference: str) -> Dict[str, Any]:
    """
    Avalia a qualidade dos critérios de aceitação.

    Critérios específicos:
    - Usa formato Given-When-Then ou similar estruturado
    - Critérios são específicos e testáveis
    - Quantidade adequada (3-7 critérios idealmente)
    - Cobertura completa do bug e solução
    - Incluem cenários de edge case quando relevante

    Args:
        bug_report: Descrição do bug original
        user_story: User story gerada pelo prompt
        reference: User story esperada (ground truth)

    Returns:
        Dict com score e reasoning
    """
    # Rubrica enviada ao LLM-juiz: métrica específica do domínio (não usada no pipeline de evaluate.py), mede formato, especificidade, quantidade e cobertura dos critérios de aceitação
    evaluator_prompt = f"""
Você é um avaliador especializado em Critérios de Aceitação de User Stories.

BUG REPORT ORIGINAL:
{bug_report}

USER STORY GERADA:
{user_story}

USER STORY ESPERADA (Referência):
{reference}

INSTRUÇÕES:

Avalie os CRITÉRIOS DE ACEITAÇÃO da user story gerada:

1. FORMATO ESTRUTURADO (0.0 a 1.0):
   - Usa formato Given-When-Then ou estrutura similar?
   - Cada critério é claramente separado e identificável?
   - Formatação facilita leitura e entendimento?

2. ESPECIFICIDADE E TESTABILIDADE (0.0 a 1.0):
   - Critérios são específicos e não vagos?
   - É possível criar testes automatizados a partir deles?
   - Evita termos ambíguos como "deve funcionar bem"?
   - Critérios mensuráveis e verificáveis?

3. QUANTIDADE ADEQUADA (0.0 a 1.0):
   - Tem quantidade apropriada de critérios (nem muito, nem pouco)?
   - Ideal: 3-7 critérios para bugs simples/médios
   - Bugs complexos podem ter mais critérios organizados

4. COBERTURA COMPLETA (0.0 a 1.0):
   - Cobre todos os aspectos do bug?
   - Inclui cenários de sucesso e erro?
   - Considera edge cases quando relevante?
   - Aborda validações e requisitos técnicos do bug?

Calcule a MÉDIA dos 4 critérios para obter o score final.

IMPORTANTE: Retorne APENAS um objeto JSON válido no formato:
{{
  "score": <valor entre 0.0 e 1.0>,
  "reasoning": "<explicação detalhada com exemplos específicos, até 150 palavras>"
}}

NÃO adicione nenhum texto antes ou depois do JSON.
"""

    try:
        llm = get_evaluator_llm()  # Obtém o LLM configurado para atuar como juiz
        response = llm.invoke([HumanMessage(content=evaluator_prompt)])  # Envia a rubrica ao LLM-juiz e recebe a resposta
        result = extract_json_from_response(response.content)  # Extrai o objeto JSON (score, reasoning) da resposta

        score = float(result.get("score", 0.0))  # Lê a nota de critérios de aceitação retornada, com 0.0 como padrão

        return {  # Monta o dicionário de retorno com o score e a justificativa
            "score": round(score, 4),
            "reasoning": result.get("reasoning", "")
        }

    except Exception as e:  # Captura qualquer erro na chamada ao LLM ou no processamento da resposta
        print(f"Erro ao avaliar Acceptance Criteria Score: {e}")  # Exibe a mensagem do erro ocorrido
        return {  # Retorna um resultado zerado, sinalizando falha na avaliação
            "score": 0.0,
            "reasoning": f"Erro na avaliação: {str(e)}"
        }


def evaluate_user_story_format_score(bug_report: str, user_story: str, reference: str) -> Dict[str, Any]:
    """
    Avalia se a user story segue o formato padrão correto.

    Formato esperado:
    - "Como um [tipo de usuário]"
    - "Eu quero [ação/funcionalidade]"
    - "Para que [benefício/valor]"
    - Critérios de Aceitação claramente separados

    Args:
        bug_report: Descrição do bug original
        user_story: User story gerada pelo prompt
        reference: User story esperada (ground truth)

    Returns:
        Dict com score e reasoning
    """
    # Rubrica enviada ao LLM-juiz: métrica específica do domínio (não usada no pipeline de evaluate.py), mede aderência ao template "Como um / Eu quero / Para que" e separação de seções
    evaluator_prompt = f"""
Você é um avaliador especializado em formato de User Stories ágeis.

BUG REPORT ORIGINAL:
{bug_report}

USER STORY GERADA:
{user_story}

USER STORY ESPERADA (Referência):
{reference}

INSTRUÇÕES:

Avalie o FORMATO da user story gerada:

1. TEMPLATE PADRÃO (0.0 a 1.0):
   - Segue o formato "Como um [usuário], eu quero [ação], para que [benefício]"?
   - Todas as três partes estão presentes e corretas?
   - Ordem e estrutura seguem as melhores práticas?

2. IDENTIFICAÇÃO DE PERSONA (0.0 a 1.0):
   - "Como um..." identifica claramente o tipo de usuário?
   - Persona é específica e relevante para o bug?
   - Evita genéricos como "Como um usuário" sem contexto?

3. AÇÃO CLARA (0.0 a 1.0):
   - "Eu quero..." descreve claramente a ação/funcionalidade desejada?
   - Ação é específica e relacionada ao bug?
   - Evita descrições vagas ou muito técnicas?

4. BENEFÍCIO ARTICULADO (0.0 a 1.0):
   - "Para que..." explica claramente o valor/benefício?
   - Benefício é real e significativo (não trivial)?
   - Conecta a ação ao valor de negócio?

5. SEPARAÇÃO DE SEÇÕES (0.0 a 1.0):
   - User story principal está claramente separada dos critérios?
   - Critérios de aceitação têm seção própria?
   - Estrutura facilita leitura e navegação?

Calcule a MÉDIA dos 5 critérios para obter o score final.

IMPORTANTE: Retorne APENAS um objeto JSON válido no formato:
{{
  "score": <valor entre 0.0 e 1.0>,
  "reasoning": "<explicação detalhada com exemplos, até 150 palavras>"
}}

NÃO adicione nenhum texto antes ou depois do JSON.
"""

    try:
        llm = get_evaluator_llm()  # Obtém o LLM configurado para atuar como juiz
        response = llm.invoke([HumanMessage(content=evaluator_prompt)])  # Envia a rubrica ao LLM-juiz e recebe a resposta
        result = extract_json_from_response(response.content)  # Extrai o objeto JSON (score, reasoning) da resposta

        score = float(result.get("score", 0.0))  # Lê a nota de formato retornada, com 0.0 como padrão

        return {  # Monta o dicionário de retorno com o score e a justificativa
            "score": round(score, 4),
            "reasoning": result.get("reasoning", "")
        }

    except Exception as e:  # Captura qualquer erro na chamada ao LLM ou no processamento da resposta
        print(f"Erro ao avaliar User Story Format Score: {e}")  # Exibe a mensagem do erro ocorrido
        return {  # Retorna um resultado zerado, sinalizando falha na avaliação
            "score": 0.0,
            "reasoning": f"Erro na avaliação: {str(e)}"
        }


def evaluate_completeness_score(bug_report: str, user_story: str, reference: str) -> Dict[str, Any]:
    """
    Avalia a completude da user story em relação ao bug.

    Critérios específicos baseados na complexidade do bug:
    - Bugs simples: cobre o problema básico
    - Bugs médios: inclui contexto técnico relevante
    - Bugs complexos: aborda múltiplos aspectos, impacto, tasks técnicas

    Args:
        bug_report: Descrição do bug original
        user_story: User story gerada pelo prompt
        reference: User story esperada (ground truth)

    Returns:
        Dict com score e reasoning
    """
    # Rubrica enviada ao LLM-juiz: métrica específica do domínio (não usada no pipeline de evaluate.py), mede cobertura do problema, contexto técnico, impacto, tasks e informações adicionais
    evaluator_prompt = f"""
Você é um avaliador especializado em completude de User Stories derivadas de bugs.

BUG REPORT ORIGINAL:
{bug_report}

USER STORY GERADA:
{user_story}

USER STORY ESPERADA (Referência):
{reference}

INSTRUÇÕES:

Avalie a COMPLETUDE da user story em relação ao bug:

1. COBERTURA DO PROBLEMA (0.0 a 1.0):
   - A user story aborda TODOS os aspectos do bug reportado?
   - Nenhum detalhe importante foi omitido?
   - Se bug menciona múltiplos problemas, todos são cobertos?

2. CONTEXTO TÉCNICO (0.0 a 1.0):
   - Quando o bug inclui detalhes técnicos (logs, stack traces, endpoints):
     * User story preserva contexto técnico relevante?
     * Informações técnicas são incluídas de forma apropriada?
   - Bugs simples não precisam de muito contexto técnico
   - Bugs complexos DEVEM incluir seção de contexto técnico

3. IMPACTO E SEVERIDADE (0.0 a 1.0):
   - Se o bug menciona impacto (usuários afetados, perda financeira):
     * User story reconhece e documenta o impacto?
   - Severidade é refletida na priorização implícita?
   - Bugs críticos devem ter tratamento mais detalhado

4. TASKS TÉCNICAS (0.0 a 1.0):
   - Para bugs complexos com múltiplos componentes:
     * User story sugere tasks técnicas ou breakdown?
   - Para bugs simples/médios:
     * Tasks não são necessárias (não penalizar ausência)
   - Avalie se o nível de detalhe é apropriado à complexidade

5. INFORMAÇÕES ADICIONAIS RELEVANTES (0.0 a 1.0):
   - Se bug menciona: steps to reproduce, ambiente, logs
     * User story preserva ou referencia essas informações?
   - Contexto de negócio importante é mantido?
   - Sugestões de solução são apropriadas?

Calcule a MÉDIA dos 5 critérios para obter o score final.

IMPORTANTE:
- Bugs SIMPLES podem ter score alto mesmo sem muitos detalhes técnicos
- Bugs COMPLEXOS DEVEM ter seções adicionais (contexto técnico, tasks, impacto)
- Compare com a referência para calibrar expectativa de completude

Retorne APENAS um objeto JSON válido no formato:
{{
  "score": <valor entre 0.0 e 1.0>,
  "reasoning": "<explicação detalhada sobre o que foi bem coberto e o que faltou, até 200 palavras>"
}}

NÃO adicione nenhum texto antes ou depois do JSON.
"""

    try:
        llm = get_evaluator_llm()  # Obtém o LLM configurado para atuar como juiz
        response = llm.invoke([HumanMessage(content=evaluator_prompt)])  # Envia a rubrica ao LLM-juiz e recebe a resposta
        result = extract_json_from_response(response.content)  # Extrai o objeto JSON (score, reasoning) da resposta

        score = float(result.get("score", 0.0))  # Lê a nota de completude retornada, com 0.0 como padrão

        return {  # Monta o dicionário de retorno com o score e a justificativa
            "score": round(score, 4),
            "reasoning": result.get("reasoning", "")
        }

    except Exception as e:  # Captura qualquer erro na chamada ao LLM ou no processamento da resposta
        print(f"Erro ao avaliar Completeness Score: {e}")  # Exibe a mensagem do erro ocorrido
        return {  # Retorna um resultado zerado, sinalizando falha na avaliação
            "score": 0.0,
            "reasoning": f"Erro na avaliação: {str(e)}"
        }


# Exemplo de uso e testes
if __name__ == "__main__":
    # Mostrar provider configurado
    provider = os.getenv("LLM_PROVIDER", "openai")  # Lê o provider configurado no .env, apenas para exibição
    eval_model = os.getenv("EVAL_MODEL", "gpt-4o")  # Lê o modelo de avaliação configurado no .env, apenas para exibição

    print("=" * 70)  # Imprime uma linha separadora
    print("TESTANDO MÉTRICAS CUSTOMIZADAS")  # Título do bloco de teste manual
    print("=" * 70)  # Imprime outra linha separadora
    print(f"\nProvider: {provider}")  # Exibe o provider ativo
    print(f"Modelo de Avaliação: {eval_model}\n")  # Exibe o modelo usado como juiz

    print("=" * 70)  # Imprime uma linha separadora
    print("PARTE 1: MÉTRICAS GERAIS")  # Título da primeira parte do teste manual
    print("=" * 70)  # Imprime outra linha separadora

    # Teste das métricas gerais
    test_question = "Qual o horário de funcionamento da loja?"  # Pergunta de exemplo usada nos testes manuais
    test_answer = "A loja funciona de segunda a sexta das 9h às 18h."  # Resposta de exemplo gerada (simulada) para o teste
    test_reference = "Horário de funcionamento: Segunda a Sexta 9:00-18:00, Sábado 9:00-14:00"  # Referência de exemplo (ground truth) para o teste

    print("\n1. F1-Score:")  # Anuncia o teste da métrica F1-Score
    f1_result = evaluate_f1_score(test_question, test_answer, test_reference)  # Executa a avaliação de F1-Score com os dados de exemplo
    print(f"   Score: {f1_result['score']:.2f}")  # Imprime o score de F1 obtido
    print(f"   Precision: {f1_result['precision']:.2f}")  # Imprime a precision usada no cálculo do F1
    print(f"   Recall: {f1_result['recall']:.2f}")  # Imprime o recall usado no cálculo do F1
    print(f"   Reasoning: {f1_result['reasoning']}\n")  # Imprime a justificativa dada pelo LLM-juiz

    print("2. Clarity:")  # Anuncia o teste da métrica Clarity
    clarity_result = evaluate_clarity(test_question, test_answer, test_reference)  # Executa a avaliação de Clarity com os dados de exemplo
    print(f"   Score: {clarity_result['score']:.2f}")  # Imprime o score de clareza obtido
    print(f"   Reasoning: {clarity_result['reasoning']}\n")  # Imprime a justificativa dada pelo LLM-juiz

    print("3. Precision:")  # Anuncia o teste da métrica Precision
    precision_result = evaluate_precision(test_question, test_answer, test_reference)  # Executa a avaliação de Precision com os dados de exemplo
    print(f"   Score: {precision_result['score']:.2f}")  # Imprime o score de precisão obtido
    print(f"   Reasoning: {precision_result['reasoning']}\n")  # Imprime a justificativa dada pelo LLM-juiz

    print("=" * 70)  # Imprime uma linha separadora
    print("PARTE 2: MÉTRICAS ESPECÍFICAS PARA BUG TO USER STORY")  # Título da segunda parte do teste manual
    print("=" * 70)  # Imprime outra linha separadora

    # Teste das métricas específicas de Bug to User Story
    test_bug = "Botão de adicionar ao carrinho não funciona no produto ID 1234."  # Relato de bug de exemplo usado nos testes manuais
    test_user_story = """Como um cliente navegando na loja, eu quero adicionar produtos ao meu carrinho de compras, para que eu possa continuar comprando e finalizar minha compra depois.

Critérios de Aceitação:
- Dado que estou visualizando um produto
- Quando clico no botão "Adicionar ao Carrinho"
- Então o produto deve ser adicionado ao carrinho
- E devo ver uma confirmação visual
- E o contador do carrinho deve ser atualizado"""  # User story de exemplo (simulada) usada nos testes manuais

    test_reference_story = test_user_story  # Usando o mesmo para teste

    print("\n4. Tone Score (Tom profissional e empático):")  # Anuncia o teste da métrica Tone Score
    tone_result = evaluate_tone_score(test_bug, test_user_story, test_reference_story)  # Executa a avaliação de Tone Score com os dados de exemplo
    print(f"   Score: {tone_result['score']:.2f}")  # Imprime o score de tom obtido
    print(f"   Reasoning: {tone_result['reasoning']}\n")  # Imprime a justificativa dada pelo LLM-juiz

    print("5. Acceptance Criteria Score (Qualidade dos critérios):")  # Anuncia o teste da métrica Acceptance Criteria Score
    criteria_result = evaluate_acceptance_criteria_score(test_bug, test_user_story, test_reference_story)  # Executa a avaliação de critérios de aceitação com os dados de exemplo
    print(f"   Score: {criteria_result['score']:.2f}")  # Imprime o score de critérios de aceitação obtido
    print(f"   Reasoning: {criteria_result['reasoning']}\n")  # Imprime a justificativa dada pelo LLM-juiz

    print("6. User Story Format Score (Formato correto):")  # Anuncia o teste da métrica User Story Format Score
    format_result = evaluate_user_story_format_score(test_bug, test_user_story, test_reference_story)  # Executa a avaliação de formato com os dados de exemplo
    print(f"   Score: {format_result['score']:.2f}")  # Imprime o score de formato obtido
    print(f"   Reasoning: {format_result['reasoning']}\n")  # Imprime a justificativa dada pelo LLM-juiz

    print("7. Completeness Score (Completude e contexto):")  # Anuncia o teste da métrica Completeness Score
    completeness_result = evaluate_completeness_score(test_bug, test_user_story, test_reference_story)  # Executa a avaliação de completude com os dados de exemplo
    print(f"   Score: {completeness_result['score']:.2f}")  # Imprime o score de completude obtido
    print(f"   Reasoning: {completeness_result['reasoning']}\n")  # Imprime a justificativa dada pelo LLM-juiz

    print("=" * 70)  # Imprime uma linha separadora
    print("TODOS OS TESTES CONCLUÍDOS!")  # Mensagem final indicando que o script de teste terminou
    print("=" * 70)  # Imprime outra linha separadora
