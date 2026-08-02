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

load_dotenv()  # Carrega as variáveis definidas no arquivo .env para o ambiente do processo

PROMPT_NAME = "bug_to_user_story_v1"  # Nome do prompt de baixa qualidade a ser puxado do Hub
OUTPUT_PATH = "prompts/bug_to_user_story_v1.yml"  # Caminho local onde o prompt puxado será salvo


def _extract_system_and_user_prompt(prompt_template) -> tuple[str, str]:
    """
    Extrai os textos de system e user prompt de um ChatPromptTemplate
    puxado do Hub (mensagens SystemMessagePromptTemplate / HumanMessagePromptTemplate).
    """
    system_prompt = ""  # Acumulador para o texto do system prompt encontrado
    user_prompt = ""  # Acumulador para o texto do user prompt encontrado

    for message in getattr(prompt_template, "messages", []):  # Percorre as mensagens do template (ou lista vazia se não existir)
        template_text = getattr(getattr(message, "prompt", None), "template", "")  # Obtém o texto bruto do template da mensagem, com segurança contra atributos ausentes
        class_name = message.__class__.__name__  # Obtém o nome da classe da mensagem (ex.: SystemMessagePromptTemplate)

        if "System" in class_name:  # Verifica se a mensagem é do tipo "system"
            system_prompt = template_text  # Guarda o texto como o system prompt
        elif "Human" in class_name:  # Verifica se a mensagem é do tipo "human" (usuário)
            user_prompt = template_text  # Guarda o texto como o user prompt

    return system_prompt, user_prompt  # Retorna os dois textos extraídos


def pull_prompts_from_langsmith() -> bool:
    """
    Faz pull do prompt base do LangSmith Hub e salva localmente como YAML.

    Returns:
        True se sucesso, False caso contrário
    """
    try:
        print(f"   Puxando prompt do LangSmith Hub: {PROMPT_NAME}")  # Informa qual prompt será buscado
        prompt_template = hub.pull(PROMPT_NAME)  # Faz o download do template de prompt publicado no Hub
        system_prompt, user_prompt = _extract_system_and_user_prompt(prompt_template)  # Separa o template em texto de system e de user prompt

        client = Client()  # Cria um cliente autenticado da API do LangSmith (usa LANGSMITH_API_KEY do ambiente)
        repo_metadata = client.get_prompt(PROMPT_NAME)  # Busca os metadados do repositório do prompt (descrição, tags, data de criação)

        description = (  # Define a descrição do prompt local
            repo_metadata.description  # Usa a descrição vinda do Hub, se existir
            if repo_metadata and repo_metadata.description
            else "Prompt para converter relatos de bugs de usuários em User Stories"  # Caso contrário, usa uma descrição padrão
        )
        tags = list(repo_metadata.tags) if repo_metadata and repo_metadata.tags else []  # Copia as tags do Hub para uma lista, ou lista vazia se não houver
        created_at = (  # Define a data de criação do prompt, se disponível
            repo_metadata.created_at.date().isoformat()  # Formata a data de criação como string ISO (apenas data, sem hora)
            if repo_metadata and repo_metadata.created_at
            else None  # Caso não haja data de criação disponível
        )

        prompt_entry = {  # Monta o dicionário com os dados que serão salvos no YAML
            "description": description,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "version": "v1",
        }
        if created_at:  # Só inclui o campo created_at se ele tiver sido obtido
            prompt_entry["created_at"] = created_at  # Adiciona a data de criação à entrada do prompt
        if tags:  # Só inclui o campo tags se houver ao menos uma tag
            prompt_entry["tags"] = tags  # Adiciona a lista de tags à entrada do prompt

        prompt_data = {"bug_to_user_story_v1": prompt_entry}  # Envolve a entrada em um dicionário raiz chaveado pelo nome do prompt

        success = save_yaml(prompt_data, OUTPUT_PATH)  # Grava o dicionário no arquivo YAML de saída

        if success:  # Se a gravação foi bem-sucedida
            print(f"   Prompt salvo em: {OUTPUT_PATH}")  # Confirma o caminho onde o prompt foi salvo

        return success  # Retorna o resultado da gravação (True/False)

    except Exception as e:  # Captura qualquer erro ocorrido durante o pull, extração ou gravação
        error_msg = str(e).lower()  # Converte a mensagem de erro para minúsculas, facilitando a checagem de substrings

        print(f"\n{'=' * 70}")  # Imprime uma linha separadora
        print(f"ERRO: Não foi possível puxar o prompt '{PROMPT_NAME}' do LangSmith Hub")  # Anuncia o erro ao usuário
        print(f"{'=' * 70}\n")  # Imprime outra linha separadora

        if "not found" in error_msg or "404" in error_msg:  # Verifica se o erro indica que o prompt não existe no Hub
            print("O prompt não foi encontrado no LangSmith Hub.\n")  # Explica a causa provável do erro
            print(f"Verifique se o nome do prompt está correto: '{PROMPT_NAME}'")  # Sugere verificar o nome do prompt
        else:  # Para qualquer outro tipo de erro (autenticação, rede, etc.)
            print(f"Erro técnico: {e}\n")  # Exibe a mensagem de erro original
            print("Verifique:")  # Lista possíveis causas para o usuário investigar
            print("- LANGSMITH_API_KEY está configurada corretamente no .env")
            print("- Você tem acesso ao workspace do LangSmith")
            print("- Sua conexão com a internet está funcionando")

        print(f"\n{'=' * 70}\n")  # Imprime uma linha separadora final
        return False  # Indica que a operação falhou


def main():
    """Função principal"""
    print_section_header("PULL DE PROMPTS DO LANGSMITH HUB")  # Imprime o cabeçalho de seção no terminal

    if not check_env_vars(["LANGSMITH_API_KEY"]):  # Verifica se a chave de API do LangSmith está configurada
        return 1  # Encerra com código de erro se a variável obrigatória estiver faltando

    success = pull_prompts_from_langsmith()  # Executa o pull do prompt e a gravação local

    if success:  # Se o pull foi concluído com sucesso
        print("\nPull concluído com sucesso!")  # Confirma o sucesso ao usuário
        return 0  # Encerra com código de sucesso

    print("\nFalha ao puxar o prompt. Veja os detalhes acima.")  # Informa que houve falha, remetendo aos logs anteriores
    return 1  # Encerra com código de erro


if __name__ == "__main__":
    sys.exit(main())  # Executa main() e usa seu valor de retorno como código de saída do processo
