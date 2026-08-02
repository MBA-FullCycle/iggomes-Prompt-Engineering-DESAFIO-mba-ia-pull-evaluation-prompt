"""
Funções auxiliares para o projeto de otimização de prompts.
"""

import os
import yaml
import json
from typing import Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()  # Carrega as variáveis definidas no arquivo .env para o ambiente do processo


def load_yaml(file_path: str) -> Optional[Dict[str, Any]]:
    """
    Carrega arquivo YAML.

    Args:
        file_path: Caminho do arquivo YAML

    Returns:
        Dicionário com conteúdo do YAML ou None se erro
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:  # Abre o arquivo em modo leitura, com codificação UTF-8
            data = yaml.safe_load(f)  # Faz o parse do conteúdo YAML e converte para dicionário Python
        return data  # Retorna o dicionário carregado com sucesso
    except FileNotFoundError:  # Caso o caminho informado não exista
        print(f"Arquivo não encontrado: {file_path}")  # Informa qual arquivo não foi localizado
        return None  # Indica falha retornando None
    except yaml.YAMLError as e:  # Caso o conteúdo do arquivo não seja um YAML válido
        print(f"Erro ao parsear YAML: {e}")  # Exibe o erro de parsing retornado pela biblioteca yaml
        return None  # Indica falha retornando None
    except Exception as e:  # Captura qualquer outro erro não previsto (permissão, IO, etc.)
        print(f"Erro ao carregar arquivo: {e}")  # Exibe a mensagem do erro genérico
        return None  # Indica falha retornando None


def save_yaml(data: Dict[str, Any], file_path: str) -> bool:
    """
    Salva dados em arquivo YAML.

    Args:
        data: Dados para salvar
        file_path: Caminho do arquivo de saída

    Returns:
        True se sucesso, False caso contrário
    """
    try:
        output_file = Path(file_path)  # Converte a string do caminho em um objeto Path
        output_file.parent.mkdir(parents=True, exist_ok=True)  # Cria os diretórios pais do arquivo, se ainda não existirem

        with open(output_file, 'w', encoding='utf-8') as f:  # Abre (ou cria) o arquivo em modo escrita, UTF-8
            yaml.dump(data, f, allow_unicode=True, sort_keys=False, indent=2)  # Serializa o dicionário para YAML e grava no arquivo

        return True  # Indica que a gravação foi concluída com sucesso
    except Exception as e:  # Captura qualquer erro durante a criação de diretório ou escrita do arquivo
        print(f"Erro ao salvar arquivo: {e}")  # Exibe a mensagem do erro ocorrido
        return False  # Indica falha na gravação


def check_env_vars(required_vars: list) -> bool:
    """
    Verifica se variáveis de ambiente obrigatórias estão configuradas.

    Args:
        required_vars: Lista de variáveis obrigatórias

    Returns:
        True se todas configuradas, False caso contrário
    """
    missing_vars = []  # Lista que vai acumular os nomes das variáveis não configuradas

    for var in required_vars:  # Percorre cada nome de variável obrigatória informado
        if not os.getenv(var):  # Verifica se a variável não existe ou está vazia no ambiente
            missing_vars.append(var)  # Adiciona o nome da variável faltante à lista

    if missing_vars:  # Se pelo menos uma variável obrigatória estiver faltando
        print("Variáveis de ambiente faltando:")  # Avisa o usuário que há variáveis pendentes
        for var in missing_vars:  # Percorre a lista de variáveis faltantes
            print(f"   - {var}")  # Imprime o nome de cada variável faltante
        print("\nConfigure-as no arquivo .env antes de continuar.")  # Instrui o usuário a configurar o .env
        return False  # Indica que a validação falhou

    return True  # Indica que todas as variáveis obrigatórias estão configuradas


def format_score(score: float, threshold: float = 0.8) -> str:
    """
    Formata score com indicador visual de aprovação.

    Args:
        score: Score entre 0.0 e 1.0
        threshold: Limite mínimo para aprovação

    Returns:
        String formatada com score e símbolo
    """
    symbol = "OK" if score >= threshold else "FAIL"  # Define o rótulo textual conforme o score atingir ou não o limite
    return f"{score:.2f} {symbol}"  # Retorna o score formatado com 2 casas decimais seguido do rótulo


def print_section_header(title: str, char: str = "=", width: int = 50):
    """
    Imprime cabeçalho de seção formatado.

    Args:
        title: Título da seção
        char: Caractere para a linha
        width: Largura da linha
    """
    print("\n" + char * width)  # Imprime uma linha em branco seguida de uma linha decorativa (ex.: "====")
    print(title)  # Imprime o título da seção
    print(char * width + "\n")  # Imprime outra linha decorativa seguida de uma linha em branco


def validate_prompt_structure(prompt_data: Dict[str, Any]) -> tuple[bool, list]:
    """
    Valida estrutura básica de um prompt.

    Args:
        prompt_data: Dados do prompt

    Returns:
        (is_valid, errors) - Tupla com status e lista de erros
    """
    errors = []  # Lista que vai acumular as mensagens de erro de validação

    required_fields = ['description', 'system_prompt', 'version']  # Campos que obrigatoriamente devem existir no prompt
    for field in required_fields:  # Percorre cada campo obrigatório
        if field not in prompt_data:  # Verifica se o campo não está presente no dicionário do prompt
            errors.append(f"Campo obrigatório faltando: {field}")  # Registra o erro de campo ausente

    system_prompt = prompt_data.get('system_prompt', '').strip()  # Obtém o system_prompt (ou string vazia) e remove espaços das bordas
    if not system_prompt:  # Verifica se o system_prompt ficou vazio após o strip
        errors.append("system_prompt está vazio")  # Registra o erro de conteúdo vazio

    if 'TODO' in system_prompt:  # Verifica se ainda restam marcadores de tarefa pendente no texto
        errors.append("system_prompt ainda contém TODOs")  # Registra o erro de TODO esquecido

    techniques = prompt_data.get('techniques_applied', [])  # Obtém a lista de técnicas aplicadas (ou lista vazia)
    if len(techniques) < 2:  # Verifica se menos de 2 técnicas foram declaradas
        errors.append(f"Mínimo de 2 técnicas requeridas, encontradas: {len(techniques)}")  # Registra o erro de técnicas insuficientes

    return (len(errors) == 0, errors)  # Retorna True se não há erros, junto com a lista de erros encontrados


def extract_json_from_response(response_text: str) -> Optional[Dict[str, Any]]:
    """
    Extrai JSON de uma resposta de LLM que pode conter texto adicional.

    Args:
        response_text: Texto da resposta do LLM

    Returns:
        Dicionário extraído ou None se não encontrar JSON válido
    """
    try:
        return json.loads(response_text)  # Tenta fazer o parse direto assumindo que a resposta é um JSON puro
    except json.JSONDecodeError:  # Caso a resposta não seja um JSON válido isoladamente
        start = response_text.find('{')  # Localiza a posição do primeiro "{" no texto
        end = response_text.rfind('}') + 1  # Localiza a posição logo após o último "}" no texto

        if start != -1 and end > start:  # Verifica se foi encontrado um bloco "{...}" coerente no texto
            try:
                json_str = response_text[start:end]  # Extrai apenas o trecho entre o primeiro "{" e o último "}"
                return json.loads(json_str)  # Tenta fazer o parse desse trecho como JSON
            except json.JSONDecodeError:  # Caso o trecho extraído também não seja um JSON válido
                pass  # Ignora o erro e segue para o retorno None ao final da função

    return None  # Retorna None quando nenhuma tentativa de extração de JSON teve sucesso


def get_llm(model: Optional[str] = None, temperature: float = 0.0):
    """
    Retorna uma instância de LLM configurada baseada no provider.

    Args:
        model: Nome do modelo (opcional, usa LLM_MODEL do .env por padrão)
        temperature: Temperatura para geração (padrão: 0.0 para determinístico)

    Returns:
        Instância de ChatOpenAI ou ChatGoogleGenerativeAI

    Raises:
        ValueError: Se provider não for suportado ou API key não configurada
    """
    provider = os.getenv('LLM_PROVIDER', 'openai').lower()  # Lê o provider configurado no .env (padrão "openai") e normaliza para minúsculas
    model_name = model or os.getenv('LLM_MODEL', 'gpt-4o-mini')  # Usa o modelo passado por parâmetro, ou o do .env, ou o padrão

    if provider == 'openai':  # Caminho de configuração quando o provider escolhido é a OpenAI
        from langchain_openai import ChatOpenAI  # Importa o wrapper da OpenAI somente quando necessário (import tardio)

        api_key = os.getenv('OPENAI_API_KEY')  # Lê a chave de API da OpenAI a partir do .env
        if not api_key:  # Verifica se a chave não foi configurada
            raise ValueError(  # Interrompe a execução com um erro claro sobre a chave ausente
                "OPENAI_API_KEY não configurada no .env\n"
                "Obtenha uma chave em: https://platform.openai.com/api-keys"
            )

        return ChatOpenAI(  # Instancia e retorna o cliente de chat da OpenAI já configurado
            model=model_name,
            temperature=temperature,
            api_key=api_key
        )

    elif provider == 'google':  # Caminho de configuração quando o provider escolhido é o Google (Gemini)
        from langchain_google_genai import ChatGoogleGenerativeAI  # Importa o wrapper do Gemini somente quando necessário

        api_key = os.getenv('GOOGLE_API_KEY')  # Lê a chave de API do Google a partir do .env
        if not api_key:  # Verifica se a chave não foi configurada
            raise ValueError(  # Interrompe a execução com um erro claro sobre a chave ausente
                "GOOGLE_API_KEY não configurada no .env\n"
                "Obtenha uma chave em: https://aistudio.google.com/app/apikey"
            )

        return ChatGoogleGenerativeAI(  # Instancia e retorna o cliente de chat do Gemini já configurado
            model=model_name,
            temperature=temperature,
            google_api_key=api_key
        )

    else:  # Caso o valor de LLM_PROVIDER não seja "openai" nem "google"
        raise ValueError(  # Interrompe a execução informando que o provider não é suportado
            f"Provider '{provider}' não suportado.\n"
            f"Use 'openai' ou 'google' na variável LLM_PROVIDER do .env"
        )


def get_eval_llm(temperature: float = 0.0):
    """
    Retorna LLM configurado especificamente para avaliação (usa EVAL_MODEL).

    Args:
        temperature: Temperatura para geração

    Returns:
        Instância de LLM configurada para avaliação
    """
    eval_model = os.getenv('EVAL_MODEL', 'gpt-4o')  # Lê o modelo de avaliação configurado no .env (padrão "gpt-4o")
    return get_llm(model=eval_model, temperature=temperature)  # Reaproveita get_llm() forçando o uso do modelo de avaliação
