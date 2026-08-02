"""
Script COMPLETO para avaliar prompts otimizados.

Este script:
1. Carrega dataset de avaliação de arquivo .jsonl (datasets/bug_to_user_story.jsonl)
2. Cria/atualiza dataset no LangSmith
3. Puxa prompts otimizados do LangSmith Hub (fonte única de verdade)
4. Executa o prompt contra o dataset via langsmith.evaluate(), registrando um
   Experiment no LangSmith (runs + feedback scores) para cada execução
5. Calcula 5 métricas (Helpfulness, Correctness, F1-Score, Clarity, Precision)
   através de um evaluator customizado que reutiliza as rubricas de metrics.py
6. Exibe resumo no terminal e o link do experimento no dashboard do LangSmith

Suporta múltiplos providers de LLM:
- OpenAI (gpt-4o, gpt-4o-mini)
- Google Gemini (gemini-2.5-flash)

Configure o provider no arquivo .env através da variável LLM_PROVIDER.
"""

import os
import sys
import json
from typing import List, Dict, Any
from pathlib import Path
from dotenv import load_dotenv
from langsmith import Client, evaluate as langsmith_evaluate
from langsmith.schemas import Run, Example
from langchain import hub
from langchain_core.prompts import ChatPromptTemplate
from utils import check_env_vars, format_score, print_section_header, get_llm as get_configured_llm
from metrics import evaluate_f1_score, evaluate_clarity, evaluate_precision

load_dotenv()  # Carrega as variáveis definidas no arquivo .env para o ambiente do processo


def get_llm():
    return get_configured_llm(temperature=0)  # Retorna o LLM principal (que responde) com temperatura 0 para respostas determinísticas


def load_dataset_from_jsonl(jsonl_path: str) -> List[Dict[str, Any]]:
    examples = []  # Lista que vai acumular cada exemplo lido do arquivo

    try:
        with open(jsonl_path, 'r', encoding='utf-8') as f:  # Abre o arquivo .jsonl em modo leitura, UTF-8
            for line in f:  # Percorre o arquivo linha por linha
                line = line.strip()  # Remove espaços em branco e quebras de linha das bordas
                if line:  # Ignorar linhas vazias
                    example = json.loads(line)  # Faz o parse da linha como um objeto JSON individual
                    examples.append(example)  # Adiciona o exemplo parseado à lista de resultados

        return examples  # Retorna a lista completa de exemplos carregados

    except FileNotFoundError:  # Caso o arquivo informado não exista
        print(f"Arquivo não encontrado: {jsonl_path}")  # Informa qual arquivo não foi localizado
        print("\nCertifique-se de que o arquivo datasets/bug_to_user_story.jsonl existe.")  # Orienta o usuário sobre o arquivo esperado
        return []  # Retorna lista vazia indicando falha
    except json.JSONDecodeError as e:  # Caso alguma linha não seja um JSON válido
        print(f"Erro ao parsear JSONL: {e}")  # Exibe o erro de parsing
        return []  # Retorna lista vazia indicando falha
    except Exception as e:  # Captura qualquer outro erro inesperado de leitura
        print(f"Erro ao carregar dataset: {e}")  # Exibe a mensagem do erro genérico
        return []  # Retorna lista vazia indicando falha


def create_evaluation_dataset(client: Client, dataset_name: str, jsonl_path: str) -> str:
    print(f"Criando dataset de avaliação: {dataset_name}...")  # Informa o nome do dataset que será criado/verificado

    examples = load_dataset_from_jsonl(jsonl_path)  # Carrega os exemplos do arquivo .jsonl local

    if not examples:  # Se nenhum exemplo foi carregado (arquivo ausente ou vazio)
        print("Nenhum exemplo carregado do arquivo .jsonl")  # Avisa que não há dados para popular o dataset
        return dataset_name  # Retorna o nome mesmo assim, para o fluxo seguir adiante

    print(f"   Carregados {len(examples)} exemplos do arquivo {jsonl_path}")  # Informa quantos exemplos foram lidos do arquivo

    try:
        datasets = client.list_datasets(dataset_name=dataset_name)  # Consulta o LangSmith por datasets com esse nome
        existing_dataset = None  # Variável que vai guardar o dataset existente, se encontrado

        for ds in datasets:  # Percorre os datasets retornados pela busca
            if ds.name == dataset_name:  # Confere se o nome bate exatamente com o esperado
                existing_dataset = ds  # Guarda a referência do dataset já existente
                break  # Interrompe a busca assim que encontrar o dataset

        if existing_dataset:  # Se já existe um dataset com esse nome no LangSmith
            print(f"   Dataset '{dataset_name}' já existe, usando existente")  # Informa que o dataset será reaproveitado
            return dataset_name  # Retorna o nome sem recriar nada
        else:  # Caso nenhum dataset com esse nome tenha sido encontrado
            dataset = client.create_dataset(dataset_name=dataset_name)  # Cria um novo dataset vazio no LangSmith

            for example in examples:  # Percorre cada exemplo carregado do arquivo .jsonl
                client.create_example(  # Cria um exemplo dentro do dataset recém-criado
                    dataset_id=dataset.id,
                    inputs=example["inputs"],  # Define os inputs do exemplo (o que será enviado ao prompt)
                    outputs=example["outputs"]  # Define os outputs esperados (referência para avaliação)
                )

            print(f"   Dataset criado com {len(examples)} exemplos")  # Confirma quantos exemplos foram inseridos
            return dataset_name  # Retorna o nome do dataset recém-criado

    except Exception as e:  # Captura qualquer erro na comunicação com a API do LangSmith
        print(f"   Erro ao criar dataset: {e}")  # Exibe a mensagem do erro ocorrido
        return dataset_name  # Retorna o nome mesmo em caso de erro, para não interromper o fluxo


def pull_prompt_from_langsmith(prompt_name: str) -> ChatPromptTemplate:
    try:
        print(f"   Puxando prompt do LangSmith Hub: {prompt_name}")  # Informa qual prompt será buscado no Hub
        prompt = hub.pull(prompt_name)  # Faz o download do template de prompt publicado no Hub
        print(f"   Prompt carregado com sucesso")  # Confirma que o download foi concluído
        return prompt  # Retorna o ChatPromptTemplate carregado

    except Exception as e:  # Captura qualquer erro ao buscar o prompt (não encontrado, sem acesso, sem rede, etc.)
        error_msg = str(e).lower()  # Converte a mensagem de erro para minúsculas, facilitando a checagem de substrings

        print(f"\n{'=' * 70}")  # Imprime uma linha separadora
        print(f"ERRO: Não foi possível carregar o prompt '{prompt_name}'")  # Anuncia o erro ao usuário
        print(f"{'=' * 70}\n")  # Imprime outra linha separadora

        if "not found" in error_msg or "404" in error_msg:  # Verifica se o erro indica que o prompt não existe no Hub
            print("O prompt não foi encontrado no LangSmith Hub.\n")  # Explica a causa provável do erro
            print("AÇÕES NECESSÁRIAS:")  # Introduz a lista de ações corretivas sugeridas
            print("1. Verifique se você já fez push do prompt otimizado:")
            print(f"   python src/push_prompts.py")
            print()
            print("2. Confirme se o prompt foi publicado com sucesso em:")
            print(f"   https://smith.langchain.com/prompts")
            print()
            print(f"3. Certifique-se de que o nome do prompt está correto: '{prompt_name}'")
            print()
            print("4. Se você alterou o prompt no YAML, refaça o push:")
            print(f"   python src/push_prompts.py")
        else:  # Para qualquer outro tipo de erro (autenticação, rede, etc.)
            print(f"Erro técnico: {e}\n")  # Exibe a mensagem de erro original
            print("Verifique:")  # Lista possíveis causas para o usuário investigar
            print("- LANGSMITH_API_KEY está configurada corretamente no .env")
            print("- Você tem acesso ao workspace do LangSmith")
            print("- Sua conexão com a internet está funcionando")

        print(f"\n{'=' * 70}\n")  # Imprime uma linha separadora final
        raise  # Relança a exceção original para que o chamador saiba que a operação falhou


def make_target(prompt_template: ChatPromptTemplate, llm: Any):
    """
    Cria a função-alvo executada pelo langsmith.evaluate() para cada exemplo
    do dataset. Recebe os `inputs` do exemplo e retorna os `outputs` do run.
    """
    chain = prompt_template | llm  # Monta a chain combinando o template de prompt com o LLM configurado

    def target(inputs: Dict[str, Any]) -> Dict[str, Any]:
        response = chain.invoke(inputs)  # Executa a chain com os inputs do exemplo, gerando a resposta do modelo
        return {"answer": response.content}  # Empacota o texto da resposta no formato esperado pelo evaluate()

    return target  # Retorna a função-alvo pronta para ser usada pelo langsmith.evaluate()


def make_combined_evaluator(collected_scores: List[Dict[str, float]]):
    """
    Cria o evaluator customizado registrado no experimento do LangSmith.

    Reaproveita as 3 métricas base de metrics.py (F1, Clarity, Precision) e
    deriva Helpfulness/Correctness com as mesmas fórmulas usadas no resto do
    pipeline, retornando as 5 métricas como feedback de cada run no LangSmith.

    Cada score também é acumulado em `collected_scores` (sem custo extra de
    chamadas LLM) para alimentar o summary evaluator que registra as médias
    no nível do experimento.
    """

    def combined_evaluator(run: Run, example: Example) -> List[Dict[str, Any]]:
        inputs = example.inputs if example.inputs else {}  # Obtém os inputs do exemplo original, ou dicionário vazio
        reference_outputs = example.outputs if example.outputs else {}  # Obtém os outputs de referência do exemplo, ou dicionário vazio
        run_outputs = run.outputs if run.outputs else {}  # Obtém os outputs produzidos pela execução (target), ou dicionário vazio

        answer = run_outputs.get("answer", "")  # Extrai o texto da resposta gerada pelo modelo
        reference = reference_outputs.get("reference", "") if isinstance(reference_outputs, dict) else ""  # Extrai o texto de referência esperado, com checagem de tipo
        question = inputs.get("question", inputs.get("bug_report", inputs.get("pr_title", "N/A"))) if isinstance(inputs, dict) else "N/A"  # Extrai a pergunta/relato original, tentando várias chaves possíveis

        if not answer:  # Se o modelo não produziu nenhuma resposta
            zero_scores = {"f1_score": 0.0, "clarity": 0.0, "precision": 0.0, "helpfulness": 0.0, "correctness": 0.0}  # Define todas as métricas como zero
            collected_scores.append(zero_scores)  # Acumula o resultado zerado para entrar na média do summary evaluator
            return [{"key": key, "score": score} for key, score in zero_scores.items()]  # Retorna as métricas zeradas no formato de feedback do LangSmith

        f1 = evaluate_f1_score(question, answer, reference)  # Calcula o F1-Score via LLM-juiz, comparando resposta e referência
        clarity = evaluate_clarity(question, answer, reference)  # Calcula a métrica de Clareza via LLM-juiz
        precision = evaluate_precision(question, answer, reference)  # Calcula a métrica de Precisão via LLM-juiz

        helpfulness = round((clarity["score"] + precision["score"]) / 2, 4)  # Deriva Helpfulness como a média de Clarity e Precision
        correctness = round((f1["score"] + precision["score"]) / 2, 4)  # Deriva Correctness como a média de F1-Score e Precision

        collected_scores.append({  # Acumula todos os 5 scores deste exemplo na lista compartilhada
            "f1_score": f1["score"],
            "clarity": clarity["score"],
            "precision": precision["score"],
            "helpfulness": helpfulness,
            "correctness": correctness,
        })

        return [  # Retorna as 5 métricas no formato de lista de feedback esperado pelo langsmith.evaluate()
            {"key": "f1_score", "score": f1["score"], "comment": f1.get("reasoning", "")},
            {"key": "clarity", "score": clarity["score"], "comment": clarity.get("reasoning", "")},
            {"key": "precision", "score": precision["score"], "comment": precision.get("reasoning", "")},
            {"key": "helpfulness", "score": helpfulness},
            {"key": "correctness", "score": correctness},
        ]

    return combined_evaluator  # Retorna a função de avaliação por exemplo, já vinculada à lista compartilhada de scores


def make_summary_evaluator(collected_scores: List[Dict[str, float]]):
    """
    Cria o summary evaluator registrado no experimento do LangSmith.

    Consome os scores já calculados por `combined_evaluator` (sem novas
    chamadas LLM) e publica as médias — Helpfulness, Correctness, F1-Score,
    Clarity, Precision — como métricas de resumo do experimento, exatamente
    como exibidas no terminal por `display_results`.
    """

    def summary_evaluator(runs: List[Run], examples: List[Example]) -> Dict[str, List[Dict[str, Any]]]:
        keys = ["f1_score", "clarity", "precision", "helpfulness", "correctness"]  # Define a ordem/lista das 5 métricas de resumo

        return {
            "results": [  # Monta a lista de resultados de resumo no formato exigido pelo langsmith.evaluate()
                {
                    "key": key,  # Nome da métrica de resumo
                    "score": round(
                        sum(row[key] for row in collected_scores) / len(collected_scores), 4  # Calcula a média aritmética da métrica entre todos os exemplos
                    ) if collected_scores else 0.0,  # Usa 0.0 como fallback caso nenhum score tenha sido coletado
                }
                for key in keys  # Repete o cálculo para cada uma das 5 métricas
            ]
        }

    return summary_evaluator  # Retorna a função de resumo, já vinculada à mesma lista compartilhada de scores


def evaluate_prompt(
    prompt_name: str,
    dataset_name: str,
    client: Client
) -> Dict[str, float]:
    print(f"\nAvaliando: {prompt_name}")  # Informa qual prompt está sendo avaliado

    try:
        prompt_template = pull_prompt_from_langsmith(prompt_name)  # Baixa a versão publicada do prompt no Hub (fonte única de verdade)
        llm = get_llm()  # Obtém o LLM principal configurado para responder aos exemplos

        target = make_target(prompt_template, llm)  # Monta a função-alvo que executa o prompt para cada exemplo
        collected_scores: List[Dict[str, float]] = []  # Lista compartilhada onde cada exemplo avaliado terá seus scores acumulados
        combined_evaluator = make_combined_evaluator(collected_scores)  # Cria o evaluator por exemplo, ligado à lista compartilhada
        summary_evaluator = make_summary_evaluator(collected_scores)  # Cria o evaluator de resumo, ligado à mesma lista compartilhada

        print("   Executando experimento no LangSmith (langsmith.evaluate)...")  # Avisa que a execução do experimento está começando

        experiment_results = langsmith_evaluate(  # Executa o prompt contra todo o dataset e registra um Experiment no LangSmith
            target,
            data=dataset_name,  # Nome do dataset do LangSmith usado como fonte de exemplos
            evaluators=[combined_evaluator],  # Evaluator aplicado a cada exemplo individualmente
            summary_evaluators=[summary_evaluator],  # Evaluator aplicado uma única vez, sobre todos os exemplos
            client=client,  # Cliente autenticado do LangSmith usado para toda a comunicação com a API
            experiment_prefix=prompt_name.split("/")[-1],  # Usa apenas o nome do prompt (sem o usuário) como prefixo do experimento
            metadata={  # Metadados anexados ao experimento para referência futura
                "prompt_name": prompt_name,
                "llm_provider": os.getenv("LLM_PROVIDER", "openai"),
                "llm_model": os.getenv("LLM_MODEL", ""),
            },
        )

        # `evaluate()` é bloqueante por padrão: ao final da chamada acima,
        # `collected_scores` já contém um item por exemplo do dataset.
        keys = ["f1_score", "clarity", "precision", "helpfulness", "correctness"]  # Define a lista das 5 métricas a serem resumidas localmente
        scores = {  # Calcula a média local de cada métrica, para exibição no terminal
            key: round(sum(row[key] for row in collected_scores) / len(collected_scores), 4)
            if collected_scores else 0.0
            for key in keys
        }

        print(f"   Dataset: {len(collected_scores)} exemplos avaliados")  # Informa quantos exemplos tiveram scores calculados

        experiment_name = getattr(experiment_results, "experiment_name", None)  # Obtém o nome gerado para o experimento no LangSmith, se disponível
        if experiment_name:  # Se o nome do experimento foi retornado com sucesso
            print(f"   Experimento registrado no LangSmith: {experiment_name}")  # Confirma que o experimento foi registrado
            print(f"   Métricas de resumo (Helpfulness, Correctness, F1-Score, Clarity, Precision) publicadas no experimento.")  # Confirma a publicação das métricas de resumo

        return scores  # Retorna o dicionário com as 5 médias calculadas

    except Exception as e:  # Captura qualquer erro ocorrido durante o pull, execução ou avaliação
        print(f"   Erro na avaliação: {e}")  # Exibe a mensagem do erro ocorrido
        import traceback  # Importa o módulo de rastreamento de pilha apenas quando necessário
        print(f"   Traceback: {traceback.format_exc()}")  # Imprime o stack trace completo para depuração
        return {  # Retorna todas as métricas zeradas, sinalizando falha total da avaliação
            "helpfulness": 0.0,
            "correctness": 0.0,
            "f1_score": 0.0,
            "clarity": 0.0,
            "precision": 0.0
        }


def display_results(prompt_name: str, scores: Dict[str, float]) -> bool:
    print("\n" + "=" * 50)  # Imprime uma linha separadora antes do relatório
    print(f"Prompt: {prompt_name}")  # Imprime o nome do prompt avaliado
    print("=" * 50)  # Imprime outra linha separadora

    print("\nMétricas Derivadas:")  # Introduz a seção das métricas derivadas
    print(f"  - Helpfulness: {format_score(scores['helpfulness'], threshold=0.8)}")  # Imprime Helpfulness formatada com indicador OK/FAIL
    print(f"  - Correctness: {format_score(scores['correctness'], threshold=0.8)}")  # Imprime Correctness formatada com indicador OK/FAIL

    print("\nMétricas Base:")  # Introduz a seção das métricas base
    print(f"  - F1-Score: {format_score(scores['f1_score'], threshold=0.8)}")  # Imprime F1-Score formatado com indicador OK/FAIL
    print(f"  - Clarity: {format_score(scores['clarity'], threshold=0.8)}")  # Imprime Clarity formatada com indicador OK/FAIL
    print(f"  - Precision: {format_score(scores['precision'], threshold=0.8)}")  # Imprime Precision formatada com indicador OK/FAIL

    average_score = sum(scores.values()) / len(scores)  # Calcula a média geral das 5 métricas

    print("\n" + "-" * 50)  # Imprime uma linha separadora antes do resumo final
    print(f"MÉDIA GERAL: {average_score:.4f}")  # Imprime a média geral com 4 casas decimais
    print("-" * 50)  # Imprime outra linha separadora

    all_above_threshold = all(score >= 0.8 for score in scores.values())  # Verifica se todas as métricas individualmente atingem o limite de 0.8
    passed = all_above_threshold and average_score >= 0.8  # Considera aprovado somente se todas as métricas E a média atingirem 0.8

    if passed:  # Caso o prompt tenha sido aprovado
        print(f"\nSTATUS: APROVADO - Todas as métricas >= 0.8")  # Anuncia a aprovação
    else:  # Caso alguma métrica ou a média não tenha atingido o limite
        print(f"\nSTATUS: REPROVADO")  # Anuncia a reprovação
        failed_metrics = [name for name, score in scores.items() if score < 0.8]  # Lista os nomes das métricas que ficaram abaixo do limite
        if failed_metrics:  # Se há métricas específicas abaixo do limite
            print(f"Métricas abaixo de 0.8: {', '.join(failed_metrics)}")  # Lista quais métricas reprovaram
        print(f"Média atual: {average_score:.4f} | Necessário: 0.8000")  # Mostra a média atual comparada ao mínimo exigido

    return passed  # Retorna se o prompt foi aprovado (True) ou reprovado (False)


def main():
    print_section_header("AVALIAÇÃO DE PROMPTS OTIMIZADOS")  # Imprime o cabeçalho de seção no terminal

    provider = os.getenv("LLM_PROVIDER", "openai")  # Lê o provider de LLM configurado no .env (padrão "openai")
    llm_model = os.getenv("LLM_MODEL", "gpt-4o-mini")  # Lê o modelo principal configurado no .env, apenas para exibição
    eval_model = os.getenv("EVAL_MODEL", "gpt-4o")  # Lê o modelo de avaliação configurado no .env, apenas para exibição

    print(f"Provider: {provider}")  # Exibe o provider ativo
    print(f"Modelo Principal: {llm_model}")  # Exibe o modelo que responde aos exemplos
    print(f"Modelo de Avaliação: {eval_model}\n")  # Exibe o modelo usado como juiz

    required_vars = ["LANGSMITH_API_KEY", "LLM_PROVIDER"]  # Lista base de variáveis obrigatórias, independente do provider
    if provider == "openai":  # Se o provider ativo for OpenAI
        required_vars.append("OPENAI_API_KEY")  # Adiciona a chave da OpenAI como obrigatória
    elif provider in ["google", "gemini"]:  # Se o provider ativo for Google/Gemini
        required_vars.append("GOOGLE_API_KEY")  # Adiciona a chave do Google como obrigatória

    if not check_env_vars(required_vars):  # Verifica se todas as variáveis obrigatórias estão configuradas
        return 1  # Encerra com código de erro se alguma variável estiver faltando

    client = Client()  # Cria o cliente autenticado da API do LangSmith
    project_name = os.getenv("LANGSMITH_PROJECT", "prompt-optimization-challenge-resolved")  # Lê o nome do projeto LangSmith configurado no .env

    jsonl_path = "datasets/bug_to_user_story.jsonl"  # Define o caminho fixo do arquivo de dataset local

    if not Path(jsonl_path).exists():  # Verifica se o arquivo de dataset existe no caminho esperado
        print(f"Arquivo de dataset não encontrado: {jsonl_path}")  # Informa que o arquivo não foi localizado
        print("\nCertifique-se de que o arquivo existe antes de continuar.")  # Orienta o usuário a garantir a existência do arquivo
        return 1  # Encerra com código de erro

    dataset_name = f"{project_name}-eval"  # Monta o nome do dataset de avaliação a partir do nome do projeto
    create_evaluation_dataset(client, dataset_name, jsonl_path)  # Garante que o dataset exista no LangSmith, criando-o se necessário

    print("\n" + "=" * 70)  # Imprime uma linha separadora
    print("PROMPTS PARA AVALIAR")  # Introduz a seção informativa sobre os prompts a avaliar
    print("=" * 70)  # Imprime outra linha separadora
    print("\nEste script irá puxar prompts do LangSmith Hub.")  # Explica de onde os prompts serão obtidos
    print("Certifique-se de ter feito push dos prompts antes de avaliar:")  # Lembra o usuário do pré-requisito de publicação
    print("  python src/push_prompts.py\n")  # Mostra o comando necessário para publicar antes de avaliar

    username = os.getenv("USERNAME_LANGSMITH_HUB", "")  # Lê o nome de usuário do LangSmith Hub configurado no .env
    if not username:  # Verifica se o nome de usuário não foi configurado
        print("USERNAME_LANGSMITH_HUB não configurada no .env")  # Informa qual variável está faltando
        print("   Configure seu username do LangSmith Hub antes de continuar.")  # Orienta o usuário a configurá-la
        return 1  # Encerra com código de erro

    prompts_to_evaluate = [  # Define a lista de prompts (neste caso, apenas o v2) que serão avaliados
        f"{username}/bug_to_user_story_v2",
    ]

    all_passed = True  # Flag que indica se todos os prompts avaliados foram aprovados
    evaluated_count = 0  # Contador de quantos prompts foram efetivamente avaliados
    results_summary = []  # Lista que vai acumular o resultado resumido de cada prompt avaliado

    for prompt_name in prompts_to_evaluate:  # Percorre cada prompt da lista a ser avaliado
        evaluated_count += 1  # Incrementa o contador de prompts avaliados

        try:
            scores = evaluate_prompt(prompt_name, dataset_name, client)  # Executa a avaliação completa do prompt atual

            passed = display_results(prompt_name, scores)  # Exibe o relatório no terminal e obtém se foi aprovado
            all_passed = all_passed and passed  # Atualiza a flag geral: só permanece True se todos os prompts passarem

            results_summary.append({  # Adiciona o resultado deste prompt ao resumo final
                "prompt": prompt_name,
                "scores": scores,
                "passed": passed
            })

        except Exception as e:  # Captura qualquer erro não tratado internamente por evaluate_prompt
            print(f"\nFalha ao avaliar '{prompt_name}': {e}")  # Informa qual prompt falhou e o motivo
            all_passed = False  # Marca a avaliação geral como reprovada

            results_summary.append({  # Adiciona um resultado zerado/reprovado ao resumo final
                "prompt": prompt_name,
                "scores": {
                    "helpfulness": 0.0,
                    "correctness": 0.0,
                    "f1_score": 0.0,
                    "clarity": 0.0,
                    "precision": 0.0
                },
                "passed": False
            })

    print("\n" + "=" * 50)  # Imprime uma linha separadora antes do resumo final
    print("RESUMO FINAL")  # Título da seção de resumo final
    print("=" * 50 + "\n")  # Imprime outra linha separadora

    if evaluated_count == 0:  # Verifica se nenhum prompt chegou a ser avaliado
        print("Nenhum prompt foi avaliado")  # Informa que não houve avaliação
        return 1  # Encerra com código de erro

    print(f"Prompts avaliados: {evaluated_count}")  # Exibe quantos prompts foram avaliados no total
    print(f"Aprovados: {sum(1 for r in results_summary if r['passed'])}")  # Conta e exibe quantos prompts foram aprovados
    print(f"Reprovados: {sum(1 for r in results_summary if not r['passed'])}\n")  # Conta e exibe quantos prompts foram reprovados

    if all_passed:  # Se todos os prompts avaliados foram aprovados
        print("Todos os prompts atingiram todas as métricas >= 0.8!")  # Anuncia o sucesso geral
        print(f"\nConfira os resultados em:")  # Convida o usuário a conferir o dashboard
        print(f"  https://smith.langchain.com/projects/{project_name}")  # Mostra o link do projeto no LangSmith
        print("\nPróximos passos:")  # Sugere os próximos passos após o sucesso
        print("1. Documente o processo no README.md")
        print("2. Capture screenshots das avaliações")
        print("3. Faça commit e push para o GitHub")
        return 0  # Encerra com código de sucesso
    else:  # Se algum prompt não atingiu o limite mínimo
        print("Alguns prompts não atingiram todas as métricas >= 0.8")  # Informa que houve reprovação
        print("\nPróximos passos:")  # Sugere os próximos passos após a reprovação
        print("1. Refatore os prompts com score baixo")
        print("2. Faça push novamente: python src/push_prompts.py")
        print("3. Execute: python src/evaluate.py novamente")
        return 1  # Encerra com código de erro

if __name__ == "__main__":
    sys.exit(main())  # Executa main() e usa seu valor de retorno como código de saída do processo
