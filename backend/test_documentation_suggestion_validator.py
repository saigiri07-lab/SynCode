
from pathlib import Path

import pytest

from app.analysis.documentation_suggestion_validator import (
    SourceValidationError,
    validate_documentation_suggestion,
)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    source = tmp_path / "services" / "billing.py"
    source.parent.mkdir(parents=True)

    source.write_text(
        """
class BillingService:
    def calculate_total(self, amount, tax):
        total = amount + tax
        return total
""",
        encoding="utf-8",
    )

    return tmp_path


def test_verified_component_and_exact_evidence(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "BillingService.calculate_total",
            "code_evidence": "total = amount + tax",
        },
    )

    assert result["validation_status"] == "verified"
    assert any(
        path.endswith("billing.py")
        for path in result["matched_source_files"]
    )
    assert "exactly matches" in result["validation_details"]


def test_component_exists_but_evidence_does_not_match(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "BillingService.calculate_total",
            "code_evidence": "total = amount * tax",
        },
    )

    assert result["validation_status"] == "partially_supported"
    assert "does not exactly match" in result["validation_details"]


def test_component_without_evidence(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "BillingService.calculate_total",
            "code_evidence": None,
        },
    )

    assert result["validation_status"] == "partially_supported"
    assert "no code evidence" in result["validation_details"]


def test_missing_component_is_unsupported(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "UnknownService.calculate",
            "code_evidence": "return 100",
        },
    )

    assert result["validation_status"] == "unsupported"


def test_missing_component_reference_is_unverifiable(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": None,
            "code_evidence": "return 100",
        },
    )

    assert result["validation_status"] == "unverifiable"


def test_nonexistent_repository_raises_error(tmp_path):
    missing = tmp_path / "missing"

    with pytest.raises(SourceValidationError):
        validate_documentation_suggestion(
            str(missing),
            {
                "related_code_component": "BillingService",
                "code_evidence": "return 100",
            },
        )


def test_source_file_hint_limits_component_search(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "BillingService.calculate_total",
            "source_file": "services/billing.py",
            "code_evidence": "total = amount + tax",
        },
    )

    assert result["validation_status"] == "verified"


def test_path_traversal_source_hint_does_not_escape_repository(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "BillingService.calculate_total",
            "source_file": "../outside.py",
            "code_evidence": "total = amount + tax",
        },
    )

    assert result["validation_status"] == "verified"


def test_ambiguous_component_name_is_unverifiable(repository):
    another_source = repository / "services" / "payments.py"

    another_source.write_text(
        """
class PaymentService:
    def calculate_total(self, amount, tax):
        return amount + tax
""",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "calculate_total",
            "code_evidence": "return amount + tax",
        },
    )

    assert result["validation_status"] == "unverifiable"


def test_invalid_python_source_causes_unverifiable_result(repository):
    invalid_source = repository / "services" / "broken.py"

    invalid_source.write_text(
        """
class BrokenService
    def calculate(self):
        return 100
""",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "UnknownService.calculate",
            "code_evidence": "return 100",
        },
    )

    assert result["validation_status"] == "unverifiable"


def test_valid_source_hint_with_missing_component_is_unverifiable(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "UnknownService.calculate",
            "source_file": "services/billing.py",
            "code_evidence": "return 100",
        },
    )

    assert result["validation_status"] == "unverifiable"


def test_qualified_component_reference_is_supported(repository):
    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": (
                "services/billing.py::BillingService.calculate_total"
            ),
            "code_evidence": "total = amount + tax",
        },
    )

    assert result["validation_status"] == "verified"
    assert any(
        path.endswith("billing.py")
        for path in result["matched_source_files"]
    )


def test_python_files_inside_excluded_directories_are_ignored(repository):
    excluded_source = (
        repository / "venv" / "lib" / "ignored_service.py"
    )
    excluded_source.parent.mkdir(parents=True)

    excluded_source.write_text(
        """
class IgnoredService:
    def calculate(self):
        return 100
""",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(repository),
        {
            "related_code_component": "IgnoredService.calculate",
            "code_evidence": "return 100",
        },
    )

    assert result["validation_status"] == "unsupported"
