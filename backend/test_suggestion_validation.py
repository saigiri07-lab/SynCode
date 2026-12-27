
import pytest

from app.ai.suggestion_generator import (
    generate_documentation_suggestions,
)


def test_code_changes_must_be_string():
    with pytest.raises(TypeError):
        generate_documentation_suggestions(None, "docs")


def test_code_changes_cannot_be_empty():
    with pytest.raises(ValueError):
        generate_documentation_suggestions("", "docs")


def test_documentation_must_be_string():
    with pytest.raises(TypeError):
        generate_documentation_suggestions("code", None)
