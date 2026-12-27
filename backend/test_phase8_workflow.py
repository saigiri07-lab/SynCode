
import json
from types import SimpleNamespace

import pytest

from app.ai import suggestion_generator


def test_complete_ai_analysis_workflow(monkeypatch):

    expected_response = {
        "code_analysis": {
            "summary": "An add function was identified.",
            "changed_components": [
                {
                    "name": "add",
                    "type": "function",
                    "file_path": "calculator.py",
                    "change_description": "Added an add function.",
                }
            ],
        },
        "documentation_analysis": {
            "summary": "Documentation needs an update.",
            "outdated_documentation": [],
            "missing_documentation": [],
        },
        "suggested_updates": [
            {
                "documentation_file": "README.md",
                "existing_content": "",
                "proposed_content": "The add function returns the sum.",
                "related_code_component": "add",
                "reason": "The function is not documented.",
                "code_evidence": "def add(a, b): return a + b",
                "consequence_if_not_updated": (
                    "Users may not understand the function."
                ),
            }
        ],
        "limitations": [],
    }

    captured_request = {}

    def fake_generate_content(**kwargs):
        captured_request.update(kwargs)

        return SimpleNamespace(
            text=json.dumps(expected_response)
        )

    fake_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=fake_generate_content
        )
    )

    monkeypatch.setattr(
        suggestion_generator,
        "create_gemini_client",
        lambda: fake_client,
    )

    monkeypatch.setattr(
        suggestion_generator,
        "get_gemini_model",
        lambda: "test-model",
    )

    result = suggestion_generator.generate_documentation_suggestions(
        code_changes="def add(a, b): return a + b",
        existing_documentation="The project contains an add function.",
    )

    assert result == expected_response

    assert captured_request["model"] == "test-model"

    assert "def add(a, b)" in captured_request["contents"]

    assert (
        "The project contains an add function."
        in captured_request["contents"]
    )

    assert (
        captured_request["config"].response_mime_type
        == "application/json"
    )

    assert len(result["suggested_updates"]) == 1


def test_workflow_rejects_invalid_response(monkeypatch):

    fake_response = SimpleNamespace(
        text=json.dumps({
            "code_analysis": {},
            "documentation_analysis": {},
            "suggested_updates": "invalid",
            "limitations": [],
        })
    )

    fake_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kwargs: fake_response
        )
    )

    monkeypatch.setattr(
        suggestion_generator,
        "create_gemini_client",
        lambda: fake_client,
    )

    monkeypatch.setattr(
        suggestion_generator,
        "get_gemini_model",
        lambda: "test-model",
    )

    with pytest.raises(ValueError, match="Invalid type"):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_workflow_rejects_empty_code():

    with pytest.raises(ValueError, match="cannot be empty"):
        suggestion_generator.generate_documentation_suggestions(
            "",
            "Documentation",
        )
