
import pytest

from types import SimpleNamespace
from google.genai.errors import APIError

from app.ai import suggestion_generator


VALID_RESPONSE = {
    "code_analysis": {
        "summary": "An add function was identified.",
        "changed_components": [],
    },
    "documentation_analysis": {
        "summary": "Documentation was examined.",
        "outdated_documentation": [],
        "missing_documentation": [],
    },
    "suggested_updates": [],
    "limitations": [],
}


def _fake_client(response):
    return SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kwargs: response
        )
    )


def _patch_success(monkeypatch, response):
    monkeypatch.setattr(
        suggestion_generator,
        "create_gemini_client",
        lambda: _fake_client(response),
    )
    monkeypatch.setattr(
        suggestion_generator,
        "get_gemini_model",
        lambda: "test-model",
    )


def test_validate_valid_response():
    result = suggestion_generator.validate_analysis_response(
        VALID_RESPONSE
    )

    assert result == VALID_RESPONSE


def test_validate_missing_section():
    invalid_response = VALID_RESPONSE.copy()
    invalid_response.pop("limitations")

    with pytest.raises(ValueError):
        suggestion_generator.validate_analysis_response(
            invalid_response
        )


def test_validate_invalid_section_type():
    invalid_response = VALID_RESPONSE.copy()
    invalid_response["suggested_updates"] = {}

    with pytest.raises(ValueError):
        suggestion_generator.validate_analysis_response(
            invalid_response
        )


def test_generate_success(monkeypatch):
    import json

    fake_response = SimpleNamespace(
        text=json.dumps(VALID_RESPONSE)
    )

    _patch_success(monkeypatch, fake_response)

    result = suggestion_generator.generate_documentation_suggestions(
        "def add(a, b): return a + b",
        "The project contains an add function.",
    )

    assert result == VALID_RESPONSE


def test_generate_invalid_json(monkeypatch):
    fake_response = SimpleNamespace(
        text="not valid json"
    )

    _patch_success(monkeypatch, fake_response)

    with pytest.raises(
        suggestion_generator.GeminiGenerationError,
        match="invalid JSON",
    ):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_generate_empty_response(monkeypatch):
    fake_response = SimpleNamespace(text=None)

    _patch_success(monkeypatch, fake_response)

    with pytest.raises(
        suggestion_generator.GeminiGenerationError,
        match="empty response",
    ):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_generate_missing_api_key(monkeypatch):
    monkeypatch.setattr(
        suggestion_generator,
        "create_gemini_client",
        lambda: (_ for _ in ()).throw(
            ValueError("GEMINI_API_KEY is not configured")
        ),
    )

    with pytest.raises(
        suggestion_generator.GeminiGenerationError
    ):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_generate_missing_model(monkeypatch):
    monkeypatch.setattr(
        suggestion_generator,
        "create_gemini_client",
        lambda: _fake_client(
            SimpleNamespace(text="{}")
        ),
    )

    monkeypatch.setattr(
        suggestion_generator,
        "get_gemini_model",
        lambda: (_ for _ in ()).throw(
            ValueError("GEMINI_MODEL is not configured")
        ),
    )

    with pytest.raises(
        suggestion_generator.GeminiGenerationError
    ):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_generate_connection_failure(monkeypatch):
    monkeypatch.setattr(
        suggestion_generator,
        "create_gemini_client",
        lambda: SimpleNamespace(
            models=SimpleNamespace(
                generate_content=lambda **kwargs: (
                    (_ for _ in ()).throw(
                        ConnectionError("Network unavailable")
                    )
                )
            )
        ),
    )

    monkeypatch.setattr(
        suggestion_generator,
        "get_gemini_model",
        lambda: "test-model",
    )

    with pytest.raises(
        suggestion_generator.GeminiGenerationError,
        match="could not be reached",
    ):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_generate_timeout(monkeypatch):
    monkeypatch.setattr(
        suggestion_generator,
        "create_gemini_client",
        lambda: SimpleNamespace(
            models=SimpleNamespace(
                generate_content=lambda **kwargs: (
                    (_ for _ in ()).throw(
                        TimeoutError("Request timed out")
                    )
                )
            )
        ),
    )

    monkeypatch.setattr(
        suggestion_generator,
        "get_gemini_model",
        lambda: "test-model",
    )

    with pytest.raises(
        suggestion_generator.GeminiGenerationError
    ):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_generate_api_error(monkeypatch):
    monkeypatch.setattr(
        suggestion_generator,
        "create_gemini_client",
        lambda: SimpleNamespace(
            models=SimpleNamespace(
                generate_content=lambda **kwargs: (
                    (_ for _ in ()).throw(
                        APIError(503, {"message": "Unavailable"})
                    )
                )
            )
        ),
    )

    monkeypatch.setattr(
        suggestion_generator,
        "get_gemini_model",
        lambda: "test-model",
    )

    with pytest.raises(
        suggestion_generator.GeminiGenerationError,
        match="API request failed",
    ):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_generate_malformed_response_schema(monkeypatch):
    fake_response = SimpleNamespace(
        text='{"code_analysis": {}, "suggested_updates": []}'
    )

    _patch_success(monkeypatch, fake_response)

    with pytest.raises(
        suggestion_generator.GeminiGenerationError,
        match="malformed analysis response",
    ):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            "Documentation",
        )


def test_generate_rejects_empty_code_changes():
    with pytest.raises(
        ValueError,
        match="Code changes cannot be empty",
    ):
        suggestion_generator.generate_documentation_suggestions(
            "",
            "Documentation",
        )


def test_generate_rejects_invalid_code_input():
    with pytest.raises(TypeError):
        suggestion_generator.generate_documentation_suggestions(
            None,
            "Documentation",
        )


def test_generate_rejects_invalid_documentation_input():
    with pytest.raises(TypeError):
        suggestion_generator.generate_documentation_suggestions(
            "def add(a, b): return a + b",
            None,
        )


def test_regeneration_approved_proposal_does_not_resolve_entire_topic():
    previous_suggestions = [
        {
            "documentation_file": "docs/architecture.md",
            "related_code_component": "OrderController",
            "existing_content": "The controller handles requests.",
            "proposed_content": (
                "OrderController handles order creation and catches "
                "AtlasFlowError exceptions."
            ),
            "status": "approved",
            "reason": "Document controller error handling.",
        }
    ]

    prompt = suggestion_generator._build_generation_prompt(
        code_changes=(
            "class AtlasFlowError(Exception): pass\n"
            "class InventoryError(AtlasFlowError): pass\n"
            "class PaymentError(AtlasFlowError): pass"
        ),
        existing_documentation=(
            "The architecture documentation describes "
            "OrderController."
        ),
        previous_suggestions=previous_suggestions,
    )

    assert "status" in prompt
    assert "approved" in prompt
    assert "AtlasFlowError" in prompt
    assert "InventoryError" in prompt
    assert "PaymentError" in prompt
    assert (
        "does NOT automatically document the AtlasFlowError class hierarchy"
        in prompt
    )


def test_regeneration_allows_distinct_gap_in_same_documentation_file():
    previous_suggestions = [
        {
            "documentation_file": "docs/architecture.md",
            "related_code_component": "OrderController",
            "existing_content": "The controller handles requests.",
            "proposed_content": (
                "OrderController handles order creation and catches "
                "AtlasFlowError exceptions."
            ),
            "status": "approved",
            "reason": "Document controller error handling.",
        }
    ]

    prompt = suggestion_generator._build_generation_prompt(
        code_changes="class InventoryError(AtlasFlowError): pass",
        existing_documentation="OrderController handles requests.",
        previous_suggestions=previous_suggestions,
    )

    assert (
        "same documentation file, topic, or related code component"
        in prompt
    )
    assert "genuinely different and still-uncovered factual claim" in prompt
    assert "meaningful information" in prompt


def test_regeneration_prevents_duplicate_and_wording_only_proposals():
    previous_suggestions = [
        {
            "documentation_file": "docs/architecture.md",
            "related_code_component": "OrderController",
            "existing_content": "The controller handles requests.",
            "proposed_content": (
                "OrderController catches AtlasFlowError exceptions."
            ),
            "status": "approved",
            "reason": "Document controller error handling.",
        }
    ]

    prompt = suggestion_generator._build_generation_prompt(
        code_changes="class OrderController: pass",
        existing_documentation="The controller handles requests.",
        previous_suggestions=previous_suggestions,
    )

    assert "Do not create a duplicate" in prompt
    assert "wording-only variation" in prompt
    assert "factual scope" in prompt
