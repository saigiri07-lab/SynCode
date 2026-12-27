
from app.analysis.documentation_extractor import extract_documentation

import pytest


def test_extract_content(tmp_path):

    file_path = tmp_path / "README.md"

    file_path.write_text(
        "# Project\n\nThis is a demo project.",
        encoding="utf-8"
    )

    result = extract_documentation(str(file_path))

    assert result["success"] is True
    assert "This is a demo project." in result["content"]


def test_extract_headings(tmp_path):

    file_path = tmp_path / "README.md"

    file_path.write_text(
        "# Introduction\n\n## Installation\n\n### Usage",
        encoding="utf-8"
    )

    result = extract_documentation(str(file_path))

    assert len(result["headings"]) == 3
    assert result["headings"][0]["text"] == "Introduction"
    assert result["headings"][1]["level"] == 2
    assert result["headings"][2]["level"] == 3


def test_extract_paragraphs(tmp_path):

    file_path = tmp_path / "README.md"

    file_path.write_text(
        "# Project\n\nFirst paragraph.\n\nSecond paragraph.",
        encoding="utf-8"
    )

    result = extract_documentation(str(file_path))

    assert len(result["paragraphs"]) == 3


def test_unsupported_file(tmp_path):

    file_path = tmp_path / "image.png"

    file_path.write_text("sample", encoding="utf-8")

    with pytest.raises(ValueError):
        extract_documentation(str(file_path))


def test_nonexistent_file(tmp_path):

    file_path = tmp_path / "missing.md"

    result = extract_documentation(str(file_path))

    assert result["success"] is False
    assert result["error"] is not None


def test_empty_documentation(tmp_path):

    file_path = tmp_path / "README.md"

    file_path.write_text("", encoding="utf-8")

    result = extract_documentation(str(file_path))

    assert result["success"] is True
    assert result["content"] == ""
    assert result["headings"] == []
    assert result["paragraphs"] == []
