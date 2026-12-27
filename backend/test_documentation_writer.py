
import pytest

from pathlib import Path

from app.publishing import documentation_writer


def test_generate_documentation_files(tmp_path, monkeypatch):

    monkeypatch.setattr(
        documentation_writer,
        "EXPORT_DIR",
        tmp_path
    )

    documents = [
        {
            "documentation_file": "README.md",
            "content": "# Project Documentation"
        },
        {
            "documentation_file": "docs/architecture.md",
            "content": "# Architecture"
        }
    ]

    generated = documentation_writer.generate_documentation_files(
        "test-export",
        documents
    )

    assert len(generated) == 2

    assert (
        tmp_path / "test-export" / "README.md"
    ).read_text(encoding="utf-8") == "# Project Documentation"

    assert (
        tmp_path / "test-export" / "docs" / "architecture.md"
    ).read_text(encoding="utf-8") == "# Architecture"


def test_reject_unsafe_path(tmp_path, monkeypatch):

    monkeypatch.setattr(
        documentation_writer,
        "EXPORT_DIR",
        tmp_path
    )

    documents = [
        {
            "documentation_file": "../outside.md",
            "content": "Unsafe content"
        }
    ]

    with pytest.raises(ValueError):
        documentation_writer.generate_documentation_files(
            "test-export",
            documents
        )

    assert not (tmp_path.parent / "outside.md").exists()


def test_reject_duplicate_paths(tmp_path, monkeypatch):

    monkeypatch.setattr(
        documentation_writer,
        "EXPORT_DIR",
        tmp_path
    )

    documents = [
        {
            "documentation_file": "README.md",
            "content": "First"
        },
        {
            "documentation_file": "README.md",
            "content": "Second"
        }
    ]

    with pytest.raises(ValueError):
        documentation_writer.generate_documentation_files(
            "test-export",
            documents
        )

    assert not (tmp_path / "test-export").exists()


def test_reject_existing_export_directory(tmp_path, monkeypatch):

    monkeypatch.setattr(
        documentation_writer,
        "EXPORT_DIR",
        tmp_path
    )

    (tmp_path / "test-export").mkdir()

    with pytest.raises(FileExistsError):
        documentation_writer.generate_documentation_files(
            "test-export",
            []
        )
