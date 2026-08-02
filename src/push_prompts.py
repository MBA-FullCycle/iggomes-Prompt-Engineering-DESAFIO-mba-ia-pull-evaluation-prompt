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

load_dotenv()  # Carrega as variáveis definidas no arquivo .env para o ambiente do processo

PROMPT_KEY = "bug_to_user_story_v2"  # Chave do prompt otimizado dentro do arquivo YAML local
LOCAL_YAML_PATH = "prompts/bug_to_user_story_v2.yml"  # Caminho do arquivo YAML com o prompt otimizado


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
        chat_prompt_template = ChatPromptTemplate.from_messages(  # Monta um ChatPromptTemplate combinando system e user prompt
            [
                ("system", prompt_data["system_prompt"]),  # Define a mensagem de sistema com o texto otimizado
                ("human", prompt_data["user_prompt"]),  # Define a mensagem do usuário com o texto otimizado
            ]
        )

        tags = list(prompt_data.get("tags", [])) + list(prompt_data.get("techniques_applied", []))  # Combina tags manuais com as técnicas aplicadas em uma única lista
        tags = sorted(set(tags))  # Remove duplicatas e ordena as tags alfabeticamente

        url = hub.push(  # Publica o template de prompt no LangSmith Hub
            prompt_name,
            chat_prompt_template,
            new_repo_is_public=True,  # Define o repositório do prompt como público
            new_repo_description=prompt_data.get("description", ""),  # Usa a descrição do YAML como descrição do repositório
            tags=tags,  # Anexa as tags combinadas ao repositório publicado
        )

        print(f"   Prompt publicado com sucesso em: {url}")  # Confirma a URL onde o prompt foi publicado
        return True  # Indica que o push foi concluído com sucesso

    except Exception as e:  # Captura qualquer erro ocorrido durante a montagem do template ou o push
        print(f"\n{'=' * 70}")  # Imprime uma linha separadora
        print(f"ERRO: Não foi possível publicar o prompt '{prompt_name}' no LangSmith Hub")  # Anuncia o erro ao usuário
        print(f"{'=' * 70}\n")  # Imprime outra linha separadora
        print(f"Erro técnico: {e}\n")  # Exibe a mensagem de erro original
        print("Verifique:")  # Lista possíveis causas para o usuário investigar
        print("- LANGSMITH_API_KEY está configurada corretamente no .env")
        print("- USERNAME_LANGSMITH_HUB corresponde ao seu usuário no LangSmith Hub")
        print("- Sua conexão com a internet está funcionando")
        print(f"\n{'=' * 70}\n")  # Imprime uma linha separadora final
        return False  # Indica que a operação falhou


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
    return validate_prompt_structure(prompt_data)  # Delega toda a validação para a função central de utils.py


def main():
    """Função principal"""
    print_section_header("PUSH DE PROMPTS OTIMIZADOS PARA O LANGSMITH HUB")  # Imprime o cabeçalho de seção no terminal

    if not check_env_vars(["LANGSMITH_API_KEY", "USERNAME_LANGSMITH_HUB"]):  # Verifica se as variáveis obrigatórias estão configuradas
        return 1  # Encerra com código de erro se alguma variável obrigatória estiver faltando

    prompts = load_yaml(LOCAL_YAML_PATH)  # Carrega o conteúdo do arquivo YAML com os prompts otimizados
    if prompts is None or PROMPT_KEY not in prompts:  # Verifica se o arquivo foi carregado e contém a chave esperada
        print(f"Não foi possível carregar '{PROMPT_KEY}' de {LOCAL_YAML_PATH}")  # Informa o motivo da falha
        return 1  # Encerra com código de erro

    prompt_data = prompts[PROMPT_KEY]  # Extrai apenas os dados do prompt v2 do dicionário carregado

    is_valid, errors = validate_prompt(prompt_data)  # Executa a validação estrutural do prompt
    if not is_valid:  # Se a validação encontrou algum problema
        print("Prompt inválido. Publicação cancelada. Erros encontrados:")  # Avisa que a publicação foi abortada
        for error in errors:  # Percorre cada erro encontrado
            print(f"   - {error}")  # Imprime a descrição de cada erro
        return 1  # Encerra com código de erro sem publicar

    print("   Prompt validado com sucesso, nenhum problema estrutural encontrado.")  # Confirma que a validação passou

    username = os.getenv("USERNAME_LANGSMITH_HUB")  # Lê o nome de usuário do LangSmith Hub a partir do .env
    prompt_name = f"{username}/{PROMPT_KEY}"  # Monta o identificador completo do prompt no Hub (usuário/nome)

    success = push_prompt_to_langsmith(prompt_name, prompt_data)  # Publica o prompt no Hub usando o nome completo montado

    if success:  # Se a publicação foi concluída com sucesso
        print("\nPush concluído com sucesso!")  # Confirma o sucesso ao usuário
        print(f"Confira em: https://smith.langchain.com/prompts")  # Fornece o link para conferir o prompt publicado
        return 0  # Encerra com código de sucesso

    print("\nFalha ao publicar o prompt. Veja os detalhes acima.")  # Informa que houve falha, remetendo aos logs anteriores
    return 1  # Encerra com código de erro


if __name__ == "__main__":
    sys.exit(main())  # Executa main() e usa seu valor de retorno como código de saída do processo
