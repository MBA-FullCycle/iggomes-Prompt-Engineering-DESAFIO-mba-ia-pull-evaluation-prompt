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

load_dotenv()


def get_llm():
    return get_configured_llm(temperature=0)


def load_dataset_from_jsonl(jsonl_path: str) -> List[Dict[str, Any]]:
    examples = []

    try:
        with open(jsonl_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:  # Ignorar linhas vazias
                    example = json.loads(line)
                    examples.append(example)

        return examples

    except FileNotFoundError:
        print(f"Arquivo não encontrado: {jsonl_path}")
        print("\nCertifique-se de que o arquivo datasets/bug_to_user_story.jsonl existe.")
        return []
    except json.JSONDecodeError as e:
        print(f"Erro ao parsear JSONL: {e}")
        return []
    except Exception as e:
        print(f"Erro ao carregar dataset: {e}")
        return []


def create_evaluation_dataset(client: Client, dataset_name: str, jsonl_path: str) -> str:
    print(f"Criando dataset de avaliação: {dataset_name}...")

    examples = load_dataset_from_jsonl(jsonl_path)

    if not examples:
        print("Nenhum exemplo carregado do arquivo .jsonl")
        return dataset_name

    print(f"   Carregados {len(examples)} exemplos do arquivo {jsonl_path}")

    try:
        datasets = client.list_datasets(dataset_name=dataset_name)
        existing_dataset = None

        for ds in datasets:
            if ds.name == dataset_name:
                existing_dataset = ds
                break

        if existing_dataset:
            print(f"   Dataset '{dataset_name}' já existe, usando existente")
            return dataset_name
        else:
            dataset = client.create_dataset(dataset_name=dataset_name)

            for example in examples:
                client.create_example(
                    dataset_id=dataset.id,
                    inputs=example["inputs"],
                    outputs=example["outputs"]
                )

            print(f"   Dataset criado com {len(examples)} exemplos")
            return dataset_name

    except Exception as e:
        print(f"   Erro ao criar dataset: {e}")
        return dataset_name


def pull_prompt_from_langsmith(prompt_name: str) -> ChatPromptTemplate:
    try:
        print(f"   Puxando prompt do LangSmith Hub: {prompt_name}")
        prompt = hub.pull(prompt_name)
        print(f"   Prompt carregado com sucesso")
        return prompt

    except Exception as e:
        error_msg = str(e).lower()

        print(f"\n{'=' * 70}")
        print(f"ERRO: Não foi possível carregar o prompt '{prompt_name}'")
        print(f"{'=' * 70}\n")

        if "not found" in error_msg or "404" in error_msg:
            print("O prompt não foi encontrado no LangSmith Hub.\n")
            print("AÇÕES NECESSÁRIAS:")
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
        else:
            print(f"Erro técnico: {e}\n")
            print("Verifique:")
            print("- LANGSMITH_API_KEY está configurada corretamente no .env")
            print("- Você tem acesso ao workspace do LangSmith")
            print("- Sua conexão com a internet está funcionando")

        print(f"\n{'=' * 70}\n")
        raise


def make_target(prompt_template: ChatPromptTemplate, llm: Any):
    """
    Cria a função-alvo executada pelo langsmith.evaluate() para cada exemplo
    do dataset. Recebe os `inputs` do exemplo e retorna os `outputs` do run.
    """
    chain = prompt_template | llm

    def target(inputs: Dict[str, Any]) -> Dict[str, Any]:
        response = chain.invoke(inputs)
        return {"answer": response.content}

    return target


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
        inputs = example.inputs if example.inputs else {}
        reference_outputs = example.outputs if example.outputs else {}
        run_outputs = run.outputs if run.outputs else {}

        answer = run_outputs.get("answer", "")
        reference = reference_outputs.get("reference", "") if isinstance(reference_outputs, dict) else ""
        question = inputs.get("question", inputs.get("bug_report", inputs.get("pr_title", "N/A"))) if isinstance(inputs, dict) else "N/A"

        if not answer:
            zero_scores = {"f1_score": 0.0, "clarity": 0.0, "precision": 0.0, "helpfulness": 0.0, "correctness": 0.0}
            collected_scores.append(zero_scores)
            return [{"key": key, "score": score} for key, score in zero_scores.items()]

        f1 = evaluate_f1_score(question, answer, reference)
        clarity = evaluate_clarity(question, answer, reference)
        precision = evaluate_precision(question, answer, reference)

        helpfulness = round((clarity["score"] + precision["score"]) / 2, 4)
        correctness = round((f1["score"] + precision["score"]) / 2, 4)

        collected_scores.append({
            "f1_score": f1["score"],
            "clarity": clarity["score"],
            "precision": precision["score"],
            "helpfulness": helpfulness,
            "correctness": correctness,
        })

        return [
            {"key": "f1_score", "score": f1["score"], "comment": f1.get("reasoning", "")},
            {"key": "clarity", "score": clarity["score"], "comment": clarity.get("reasoning", "")},
            {"key": "precision", "score": precision["score"], "comment": precision.get("reasoning", "")},
            {"key": "helpfulness", "score": helpfulness},
            {"key": "correctness", "score": correctness},
        ]

    return combined_evaluator


def make_summary_evaluator(collected_scores: List[Dict[str, float]]):
    """
    Cria o summary evaluator registrado no experimento do LangSmith.

    Consome os scores já calculados por `combined_evaluator` (sem novas
    chamadas LLM) e publica as médias — Helpfulness, Correctness, F1-Score,
    Clarity, Precision — como métricas de resumo do experimento, exatamente
    como exibidas no terminal por `display_results`.
    """

    def summary_evaluator(runs: List[Run], examples: List[Example]) -> Dict[str, List[Dict[str, Any]]]:
        keys = ["f1_score", "clarity", "precision", "helpfulness", "correctness"]

        return {
            "results": [
                {
                    "key": key,
                    "score": round(
                        sum(row[key] for row in collected_scores) / len(collected_scores), 4
                    ) if collected_scores else 0.0,
                }
                for key in keys
            ]
        }

    return summary_evaluator


def evaluate_prompt(
    prompt_name: str,
    dataset_name: str,
    client: Client
) -> Dict[str, float]:
    print(f"\nAvaliando: {prompt_name}")

    try:
        prompt_template = pull_prompt_from_langsmith(prompt_name)
        llm = get_llm()

        target = make_target(prompt_template, llm)
        collected_scores: List[Dict[str, float]] = []
        combined_evaluator = make_combined_evaluator(collected_scores)
        summary_evaluator = make_summary_evaluator(collected_scores)

        print("   Executando experimento no LangSmith (langsmith.evaluate)...")

        experiment_results = langsmith_evaluate(
            target,
            data=dataset_name,
            evaluators=[combined_evaluator],
            summary_evaluators=[summary_evaluator],
            client=client,
            experiment_prefix=prompt_name.split("/")[-1],
            metadata={
                "prompt_name": prompt_name,
                "llm_provider": os.getenv("LLM_PROVIDER", "openai"),
                "llm_model": os.getenv("LLM_MODEL", ""),
            },
        )

        # `evaluate()` é bloqueante por padrão: ao final da chamada acima,
        # `collected_scores` já contém um item por exemplo do dataset.
        keys = ["f1_score", "clarity", "precision", "helpfulness", "correctness"]
        scores = {
            key: round(sum(row[key] for row in collected_scores) / len(collected_scores), 4)
            if collected_scores else 0.0
            for key in keys
        }

        print(f"   Dataset: {len(collected_scores)} exemplos avaliados")

        experiment_name = getattr(experiment_results, "experiment_name", None)
        if experiment_name:
            print(f"   Experimento registrado no LangSmith: {experiment_name}")
            print(f"   Métricas de resumo (Helpfulness, Correctness, F1-Score, Clarity, Precision) publicadas no experimento.")

        return scores

    except Exception as e:
        print(f"   Erro na avaliação: {e}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return {
            "helpfulness": 0.0,
            "correctness": 0.0,
            "f1_score": 0.0,
            "clarity": 0.0,
            "precision": 0.0
        }


def display_results(prompt_name: str, scores: Dict[str, float]) -> bool:
    print("\n" + "=" * 50)
    print(f"Prompt: {prompt_name}")
    print("=" * 50)

    print("\nMétricas Derivadas:")
    print(f"  - Helpfulness: {format_score(scores['helpfulness'], threshold=0.8)}")
    print(f"  - Correctness: {format_score(scores['correctness'], threshold=0.8)}")

    print("\nMétricas Base:")
    print(f"  - F1-Score: {format_score(scores['f1_score'], threshold=0.8)}")
    print(f"  - Clarity: {format_score(scores['clarity'], threshold=0.8)}")
    print(f"  - Precision: {format_score(scores['precision'], threshold=0.8)}")

    average_score = sum(scores.values()) / len(scores)

    print("\n" + "-" * 50)
    print(f"MÉDIA GERAL: {average_score:.4f}")
    print("-" * 50)

    all_above_threshold = all(score >= 0.8 for score in scores.values())
    passed = all_above_threshold and average_score >= 0.8

    if passed:
        print(f"\nSTATUS: APROVADO - Todas as métricas >= 0.8")
    else:
        print(f"\nSTATUS: REPROVADO")
        failed_metrics = [name for name, score in scores.items() if score < 0.8]
        if failed_metrics:
            print(f"Métricas abaixo de 0.8: {', '.join(failed_metrics)}")
        print(f"Média atual: {average_score:.4f} | Necessário: 0.8000")

    return passed


def main():
    print_section_header("AVALIAÇÃO DE PROMPTS OTIMIZADOS")

    provider = os.getenv("LLM_PROVIDER", "openai")
    llm_model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    eval_model = os.getenv("EVAL_MODEL", "gpt-4o")

    print(f"Provider: {provider}")
    print(f"Modelo Principal: {llm_model}")
    print(f"Modelo de Avaliação: {eval_model}\n")

    required_vars = ["LANGSMITH_API_KEY", "LLM_PROVIDER"]
    if provider == "openai":
        required_vars.append("OPENAI_API_KEY")
    elif provider in ["google", "gemini"]:
        required_vars.append("GOOGLE_API_KEY")

    if not check_env_vars(required_vars):
        return 1

    client = Client()
    project_name = os.getenv("LANGSMITH_PROJECT", "prompt-optimization-challenge-resolved")

    jsonl_path = "datasets/bug_to_user_story.jsonl"

    if not Path(jsonl_path).exists():
        print(f"Arquivo de dataset não encontrado: {jsonl_path}")
        print("\nCertifique-se de que o arquivo existe antes de continuar.")
        return 1

    dataset_name = f"{project_name}-eval"
    create_evaluation_dataset(client, dataset_name, jsonl_path)

    print("\n" + "=" * 70)
    print("PROMPTS PARA AVALIAR")
    print("=" * 70)
    print("\nEste script irá puxar prompts do LangSmith Hub.")
    print("Certifique-se de ter feito push dos prompts antes de avaliar:")
    print("  python src/push_prompts.py\n")

    username = os.getenv("USERNAME_LANGSMITH_HUB", "")
    if not username:
        print("USERNAME_LANGSMITH_HUB não configurada no .env")
        print("   Configure seu username do LangSmith Hub antes de continuar.")
        return 1

    prompts_to_evaluate = [
        f"{username}/bug_to_user_story_v2",
    ]

    all_passed = True
    evaluated_count = 0
    results_summary = []

    for prompt_name in prompts_to_evaluate:
        evaluated_count += 1

        try:
            scores = evaluate_prompt(prompt_name, dataset_name, client)

            passed = display_results(prompt_name, scores)
            all_passed = all_passed and passed

            results_summary.append({
                "prompt": prompt_name,
                "scores": scores,
                "passed": passed
            })

        except Exception as e:
            print(f"\nFalha ao avaliar '{prompt_name}': {e}")
            all_passed = False

            results_summary.append({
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

    print("\n" + "=" * 50)
    print("RESUMO FINAL")
    print("=" * 50 + "\n")

    if evaluated_count == 0:
        print("Nenhum prompt foi avaliado")
        return 1

    print(f"Prompts avaliados: {evaluated_count}")
    print(f"Aprovados: {sum(1 for r in results_summary if r['passed'])}")
    print(f"Reprovados: {sum(1 for r in results_summary if not r['passed'])}\n")

    if all_passed:
        print("Todos os prompts atingiram todas as métricas >= 0.8!")
        print(f"\nConfira os resultados em:")
        print(f"  https://smith.langchain.com/projects/{project_name}")
        print("\nPróximos passos:")
        print("1. Documente o processo no README.md")
        print("2. Capture screenshots das avaliações")
        print("3. Faça commit e push para o GitHub")
        return 0
    else:
        print("Alguns prompts não atingiram todas as métricas >= 0.8")
        print("\nPróximos passos:")
        print("1. Refatore os prompts com score baixo")
        print("2. Faça push novamente: python src/push_prompts.py")
        print("3. Execute: python src/evaluate.py novamente")
        return 1

if __name__ == "__main__":
    sys.exit(main())
