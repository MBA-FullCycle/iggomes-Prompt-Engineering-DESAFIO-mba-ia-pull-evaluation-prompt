"""
Script para fazer pull de prompts do LangSmith Prompt Hub.

Este script:
1. Conecta ao LangSmith usando credenciais do .env
2. Faz pull dos prompts do Hub
3. Salva localmente em prompts/bug_to_user_story_v1.yml

SIMPLIFICADO: Usa serialização nativa do LangChain para extrair prompts.
"""

import sys
from dotenv import load_dotenv
from langchain import hub
from langsmith import Client
from utils import save_yaml, check_env_vars, print_section_header

load_dotenv()

PROMPT_NAME = "bug_to_user_story_v1"
OUTPUT_PATH = "prompts/bug_to_user_story_v1.yml"


def _extract_system_and_user_prompt(prompt_template) -> tuple[str, str]:
    """
    Extrai os textos de system e user prompt de um ChatPromptTemplate
    puxado do Hub (mensagens SystemMessagePromptTemplate / HumanMessagePromptTemplate).
    """
    system_prompt = ""
    user_prompt = ""

    for message in getattr(prompt_template, "messages", []):
        template_text = getattr(getattr(message, "prompt", None), "template", "")
        class_name = message.__class__.__name__

        if "System" in class_name:
            system_prompt = template_text
        elif "Human" in class_name:
            user_prompt = template_text

    return system_prompt, user_prompt


def pull_prompts_from_langsmith() -> bool:
    """
    Faz pull do prompt base do LangSmith Hub e salva localmente como YAML.

    Returns:
        True se sucesso, False caso contrário
    """
    try:
        print(f"   Puxando prompt do LangSmith Hub: {PROMPT_NAME}")
        prompt_template = hub.pull(PROMPT_NAME)
        system_prompt, user_prompt = _extract_system_and_user_prompt(prompt_template)

        client = Client()
        repo_metadata = client.get_prompt(PROMPT_NAME)

        description = (
            repo_metadata.description
            if repo_metadata and repo_metadata.description
            else "Prompt para converter relatos de bugs de usuários em User Stories"
        )
        tags = list(repo_metadata.tags) if repo_metadata and repo_metadata.tags else []
        created_at = (
            repo_metadata.created_at.date().isoformat()
            if repo_metadata and repo_metadata.created_at
            else None
        )

        prompt_entry = {
            "description": description,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "version": "v1",
        }
        if created_at:
            prompt_entry["created_at"] = created_at
        if tags:
            prompt_entry["tags"] = tags

        prompt_data = {"bug_to_user_story_v1": prompt_entry}

        success = save_yaml(prompt_data, OUTPUT_PATH)

        if success:
            print(f"   Prompt salvo em: {OUTPUT_PATH}")

        return success

    except Exception as e:
        error_msg = str(e).lower()

        print(f"\n{'=' * 70}")
        print(f"ERRO: Não foi possível puxar o prompt '{PROMPT_NAME}' do LangSmith Hub")
        print(f"{'=' * 70}\n")

        if "not found" in error_msg or "404" in error_msg:
            print("O prompt não foi encontrado no LangSmith Hub.\n")
            print(f"Verifique se o nome do prompt está correto: '{PROMPT_NAME}'")
        else:
            print(f"Erro técnico: {e}\n")
            print("Verifique:")
            print("- LANGSMITH_API_KEY está configurada corretamente no .env")
            print("- Você tem acesso ao workspace do LangSmith")
            print("- Sua conexão com a internet está funcionando")

        print(f"\n{'=' * 70}\n")
        return False


def main():
    """Função principal"""
    print_section_header("PULL DE PROMPTS DO LANGSMITH HUB")

    if not check_env_vars(["LANGSMITH_API_KEY"]):
        return 1

    success = pull_prompts_from_langsmith()

    if success:
        print("\nPull concluído com sucesso!")
        return 0

    print("\nFalha ao puxar o prompt. Veja os detalhes acima.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
