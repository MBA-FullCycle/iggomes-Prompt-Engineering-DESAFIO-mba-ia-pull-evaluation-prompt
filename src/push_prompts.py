"""
Script para fazer push de prompts otimizados ao LangSmith Prompt Hub.

Este script:
1. Lê os prompts otimizados de prompts/bug_to_user_story_v2.yml
2. Valida os prompts
3. Faz push PÚBLICO para o LangSmith Hub
4. Adiciona metadados (tags, descrição, técnicas utilizadas)

SIMPLIFICADO: Código mais limpo e direto ao ponto.
"""

import os
import sys
from dotenv import load_dotenv
from langchain import hub
from langchain_core.prompts import ChatPromptTemplate
from utils import load_yaml, check_env_vars, print_section_header, validate_prompt_structure

load_dotenv()

PROMPT_KEY = "bug_to_user_story_v2"
LOCAL_YAML_PATH = "prompts/bug_to_user_story_v2.yml"


def push_prompt_to_langsmith(prompt_name: str, prompt_data: dict) -> bool:
    """
    Faz push do prompt otimizado para o LangSmith Hub (PÚBLICO).

    Args:
        prompt_name: Nome do prompt
        prompt_data: Dados do prompt

    Returns:
        True se sucesso, False caso contrário
    """
    try:
        chat_prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", prompt_data["system_prompt"]),
                ("human", prompt_data["user_prompt"]),
            ]
        )

        tags = list(prompt_data.get("tags", [])) + list(prompt_data.get("techniques_applied", []))
        tags = sorted(set(tags))

        url = hub.push(
            prompt_name,
            chat_prompt_template,
            new_repo_is_public=True,
            new_repo_description=prompt_data.get("description", ""),
            tags=tags,
        )

        print(f"   Prompt publicado com sucesso em: {url}")
        return True

    except Exception as e:
        print(f"\n{'=' * 70}")
        print(f"ERRO: Não foi possível publicar o prompt '{prompt_name}' no LangSmith Hub")
        print(f"{'=' * 70}\n")
        print(f"Erro técnico: {e}\n")
        print("Verifique:")
        print("- LANGSMITH_API_KEY está configurada corretamente no .env")
        print("- USERNAME_LANGSMITH_HUB corresponde ao seu usuário no LangSmith Hub")
        print("- Sua conexão com a internet está funcionando")
        print(f"\n{'=' * 70}\n")
        return False


def validate_prompt(prompt_data: dict) -> tuple[bool, list]:
    """
    Valida estrutura básica de um prompt (versão simplificada).

    Reaproveita a única fonte de verdade de validação estrutural do projeto
    (utils.validate_prompt_structure) em vez de reimplementar regras aqui.

    Args:
        prompt_data: Dados do prompt

    Returns:
        (is_valid, errors) - Tupla com status e lista de erros
    """
    return validate_prompt_structure(prompt_data)


def main():
    """Função principal"""
    print_section_header("PUSH DE PROMPTS OTIMIZADOS PARA O LANGSMITH HUB")

    if not check_env_vars(["LANGSMITH_API_KEY", "USERNAME_LANGSMITH_HUB"]):
        return 1

    prompts = load_yaml(LOCAL_YAML_PATH)
    if prompts is None or PROMPT_KEY not in prompts:
        print(f"Não foi possível carregar '{PROMPT_KEY}' de {LOCAL_YAML_PATH}")
        return 1

    prompt_data = prompts[PROMPT_KEY]

    is_valid, errors = validate_prompt(prompt_data)
    if not is_valid:
        print("Prompt inválido. Publicação cancelada. Erros encontrados:")
        for error in errors:
            print(f"   - {error}")
        return 1

    print("   Prompt validado com sucesso, nenhum problema estrutural encontrado.")

    username = os.getenv("USERNAME_LANGSMITH_HUB")
    prompt_name = f"{username}/{PROMPT_KEY}"

    success = push_prompt_to_langsmith(prompt_name, prompt_data)

    if success:
        print("\nPush concluído com sucesso!")
        print(f"Confira em: https://smith.langchain.com/prompts")
        return 0

    print("\nFalha ao publicar o prompt. Veja os detalhes acima.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
