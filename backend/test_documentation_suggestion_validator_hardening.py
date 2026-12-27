from app.analysis.documentation_suggestion_validator import (
    validate_documentation_suggestion,
)


def make_suggestion(component, evidence=None, source_file=None):
    return {
        "related_code_component": component,
        "code_evidence": evidence,
        "source_file": source_file,
    }


def test_evidence_inside_referenced_function_is_verified(tmp_path):
    source = tmp_path / "service.py"
    source.write_text(
        "def calculate_total(price, tax):\n"
        "    return price + tax\n",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(tmp_path),
        make_suggestion(
            "calculate_total",
            "return price + tax",
        ),
    )

    assert result["validation_status"] == "verified"


def test_evidence_in_another_function_is_not_verified(tmp_path):
    source = tmp_path / "service.py"
    source.write_text(
        "def calculate_total(price, tax):\n"
        "    return price + tax\n\n"
        "def unrelated_function():\n"
        "    return 'unrelated evidence'\n",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(tmp_path),
        make_suggestion(
            "calculate_total",
            "return 'unrelated evidence'",
        ),
    )

    assert result["validation_status"] == "partially_supported"


def test_duplicate_short_names_are_unverifiable(tmp_path):
    first = tmp_path / "first.py"
    second = tmp_path / "second.py"

    first.write_text(
        "def process():\n"
        "    return 1\n",
        encoding="utf-8",
    )

    second.write_text(
        "def process():\n"
        "    return 2\n",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(tmp_path),
        make_suggestion("process", "return 1"),
    )

    assert result["validation_status"] == "unverifiable"
    assert "ambiguous" in result["validation_details"].lower()


def test_qualified_name_resolves_duplicate_short_names(tmp_path):
    first = tmp_path / "first.py"
    second = tmp_path / "second.py"

    first.write_text(
        "class First:\n"
        "    def process(self):\n"
        "        return 1\n",
        encoding="utf-8",
    )

    second.write_text(
        "class Second:\n"
        "    def process(self):\n"
        "        return 2\n",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(tmp_path),
        make_suggestion(
            "First.process",
            "return 1",
        ),
    )

    assert result["validation_status"] == "verified"
    assert result["matched_source_files"] == ["first.py"]


def test_async_function_is_supported(tmp_path):
    source = tmp_path / "worker.py"
    source.write_text(
        "async def fetch_data():\n"
        "    return 'data'\n",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(tmp_path),
        make_suggestion(
            "fetch_data",
            "return 'data'",
        ),
    )

    assert result["validation_status"] == "verified"


def test_source_file_hint_is_respected(tmp_path):
    first = tmp_path / "first.py"
    second = tmp_path / "second.py"

    first.write_text(
        "def target():\n"
        "    return 1\n",
        encoding="utf-8",
    )

    second.write_text(
        "def other():\n"
        "    return 2\n",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(tmp_path),
        make_suggestion(
            "target",
            "return 1",
            source_file="second.py",
        ),
    )

    assert result["validation_status"] == "unverifiable"
    assert "source_file hint" in result["validation_details"]


def test_nested_definition_uses_qualified_name(tmp_path):
    source = tmp_path / "nested.py"
    source.write_text(
        "def outer():\n"
        "    def inner():\n"
        "        return 'nested'\n"
        "    return inner()\n",
        encoding="utf-8",
    )

    result = validate_documentation_suggestion(
        str(tmp_path),
        make_suggestion(
            "outer.inner",
            "return 'nested'",
        ),
    )

    assert result["validation_status"] == "verified"