from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

import app.api.documentation_publish as publishing


def setup_repository(tmp_path, monkeypatch, content):
    repository = tmp_path / "repository"
    repository.mkdir()

    documentation = repository / "README.md"
    documentation.write_bytes(content)

    suggestion = SimpleNamespace(
        id=100,
        status="approved",
        documentation_file="README.md",
        existing_content="Old documentation",
        proposed_content="Updated documentation",
        review=SimpleNamespace(
            project_version=SimpleNamespace(
                storage_path=str(repository)
            )
        ),
    )

    user = SimpleNamespace(id=10)
    db = MagicMock()

    monkeypatch.setattr(
        publishing,
        "get_owned_suggestion",
        lambda suggestion_id, db, current_user: suggestion,
    )

    return repository, documentation, suggestion, db, user


def test_section_replacement_preserves_other_content(
    tmp_path,
    monkeypatch,
):
    original = (
        b"# Project\r\n"
        b"\r\n"
        b"Old documentation\r\n"
        b"\r\n"
        b"Other content must remain unchanged.\r\n"
    )

    repository, documentation, suggestion, db, user = (
        setup_repository(tmp_path, monkeypatch, original)
    )

    result = publishing.save_approved_documentation(
        100,
        db,
        user,
    )

    updated = documentation.read_bytes()

    assert b"Updated documentation" in updated
    assert b"Old documentation" not in updated
    assert b"Other content must remain unchanged." in updated

    # Confirm CRLF line endings were preserved.
    assert b"\r\n" in updated
    assert b"\n" not in updated.replace(b"\r\n", b"")

    backup = repository / result["backup_file"]

    assert backup.read_bytes() == original


def test_path_traversal_is_rejected(
    tmp_path,
    monkeypatch,
):
    original = b"Old documentation"

    repository, documentation, suggestion, db, user = (
        setup_repository(tmp_path, monkeypatch, original)
    )

    suggestion.documentation_file = "../outside.md"

    with pytest.raises(HTTPException) as error:
        publishing.save_approved_documentation(
            100,
            db,
            user,
        )

    assert error.value.status_code == 400
    assert documentation.read_bytes() == original

    db.commit.assert_not_called()