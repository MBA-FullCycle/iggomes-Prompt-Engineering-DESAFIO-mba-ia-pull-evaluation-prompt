"""
Testes automatizados para validação de prompts.
"""
import pytest
import yaml
import sys
from pathlib import Path

# Adicionar src ao path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from utils import validate_prompt_structure

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "bug_to_user_story_v2.yml"


def load_prompts(file_path: str):
    """Carrega prompts do arquivo YAML."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


class TestPrompts:
    @classmethod
    def setup_class(cls):
        prompts = load_prompts(str(PROMPT_PATH))
        cls.prompt_data = prompts["bug_to_user_story_v2"]

    def test_prompt_has_system_prompt(self):
        """Verifica se o campo 'system_prompt' existe e não está vazio."""
        assert "system_prompt" in self.prompt_data
        assert self.prompt_data["system_prompt"].strip() != ""

    def test_prompt_has_role_definition(self):
        """Verifica se o prompt define uma persona (ex: "Você é um Product Manager")."""
        system_prompt = self.prompt_data["system_prompt"].lower()
        role_markers = ["você é", "voce e", "product manager", "business analyst"]
        assert any(marker in system_prompt for marker in role_markers), (
            "system_prompt não define uma persona/papel claro "
            "(ex: 'Você é um Product Manager')"
        )

    def test_prompt_mentions_format(self):
        """Verifica se o prompt exige formato Markdown ou User Story padrão."""
        system_prompt = self.prompt_data["system_prompt"].lower()
        assert "markdown" in system_prompt, (
            "system_prompt não menciona o formato Markdown exigido"
        )
        assert "user story" in system_prompt or "como um" in system_prompt, (
            "system_prompt não referencia o formato padrão de User Story "
            "('Como um... eu quero... para que...')"
        )

    def test_prompt_has_few_shot_examples(self):
        """Verifica se o prompt contém exemplos de entrada/saída (técnica Few-shot)."""
        system_prompt = self.prompt_data["system_prompt"].lower()
        assert "exemplo" in system_prompt, (
            "system_prompt não contém nenhum exemplo few-shot"
        )
        assert "relato de bug" in system_prompt, (
            "exemplos few-shot devem mostrar um relato de bug de entrada"
        )

    def test_prompt_no_todos(self):
        """Garante que você não esqueceu nenhum `[TODO]` no texto."""
        assert "TODO" not in self.prompt_data.get("system_prompt", "")
        assert "TODO" not in self.prompt_data.get("user_prompt", "")

    def test_minimum_techniques(self):
        """Verifica (através dos metadados do yaml) se pelo menos 2 técnicas foram listadas."""
        is_valid, errors = validate_prompt_structure(self.prompt_data)
        techniques = self.prompt_data.get("techniques_applied", [])

        assert len(techniques) >= 2, (
            f"Mínimo de 2 técnicas requeridas, encontradas: {len(techniques)}"
        )
        assert not any("técnicas requeridas" in error for error in errors), errors


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
