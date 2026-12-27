from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

import app.api.documentation_publish as publishing


def create_test_environment(tmp_path):
    repository = tmp_path / "repository"
    repository.mkdir()

    documentation = repository / "README.md"
    documentation.write_text(
        "# Project\n\nOld documentation\n\nOther content\n",
        encoding="utf-8",
    )

    version = SimpleNamespace(storage_path=str(repository))
    review = SimpleNamespace(project_version=version)

    suggestion = SimpleNamespace(
        id=1,
        status="approved",
        documentation_file="README.md",
        existing_content="Old documentation",
        proposed_content="Updated documentation",
        review=review,
    )

    db = MagicMock()
    current_user = SimpleNamespace(id=10)

    return repository, documentation, suggestion, db, current_user


def configure_suggestion_lookup(monkeypatch, suggestion):
    monkeypatch.setattr(
        publishing,
        "get_owned_suggestion",
        lambda suggestion_id, db, current_user: suggestion,
    )


def test_approved_suggestion_is_saved_and_backed_up(
    tmp_path,
    monkeypatch,
):
    repository, documentation, suggestion, db, user = (
        create_test_environment(tmp_path)
    )

    configure_suggestion_lookup(monkeypatch, suggestion)

    result = publishing.save_approved_documentation(
        1,
        db,
        user,
    )

    updated_content = documentation.read_text(encoding="utf-8")

    assert "Updated documentation" in updated_content
    assert "Old documentation" not in updated_content

    backup_path = repository / result["backup_file"]

    assert backup_path.exists()
    assert backup_path.read_text(encoding="utf-8") == (
        "# Project\n\nOld documentation\n\nOther content\n"
    )

    assert result["message"] == "Documentation section saved successfully."
    assert result["documentation_file"] == "README.md"

    db.commit.assert_called_once()


def test_unapproved_suggestion_cannot_be_saved(
    tmp_path,
    monkeypatch,
):
    repository, documentation, suggestion, db, user = (
        create_test_environment(tmp_path)
    )

    suggestion.status = "pending"

    configure_suggestion_lookup(monkeypatch, suggestion)

    with pytest.raises(HTTPException) as error:
        publishing.save_approved_documentation(
            1,
            db,
            user,
        )

    assert error.value.status_code == 400

    assert documentation.read_text(encoding="utf-8") == (
        "# Project\n\nOld documentation\n\nOther content\n"
    )

    db.commit.assert_not_called()


def test_missing_original_content_is_rejected(
    tmp_path,
    monkeypatch,
):
    repository, documentation, suggestion, db, user = (
        create_test_environment(tmp_path)
    )

    suggestion.existing_content = "Text that does not exist"

    configure_suggestion_lookup(monkeypatch, suggestion)

    with pytest.raises(HTTPException) as error:
        publishing.save_approved_documentation(
            1,
            db,
            user,
        )

    assert error.value.status_code == 409

    assert documentation.read_text(encoding="utf-8") == (
        "# Project\n\nOld documentation\n\nOther content\n"
    )

    db.commit.assert_not_called()


def test_duplicate_original_content_is_rejected(
    tmp_path,
    monkeypatch,
):
    repository, documentation, suggestion, db, user = (
        create_test_environment(tmp_path)
    )

    documentation.write_text(
        "Old documentation\n\nOld documentation\n",
        encoding="utf-8",
    )

    configure_suggestion_lookup(monkeypatch, suggestion)

    with pytest.raises(HTTPException) as error:
        publishing.save_approved_documentation(
            1,
            db,
            user,
        )

    assert error.value.status_code == 409

    assert documentation.read_text(encoding="utf-8") == (
        "Old documentation\n\nOld documentation\n"
    )

    db.commit.assert_not_called()


def test_database_failure_restores_original_file(
    tmp_path,
    monkeypatch,
):
    repository, documentation, suggestion, db, user = (
        create_test_environment(tmp_path)
    )

    configure_suggestion_lookup(monkeypatch, suggestion)

    def fail_history_recording(**kwargs):
        raise RuntimeError("Simulated history database failure")

    monkeypatch.setattr(
        publishing,
        "record_suggestion_event",
        fail_history_recording,
    )

    with pytest.raises(HTTPException) as error:
        publishing.save_approved_documentation(
            1,
            db,
            user,
        )

    assert error.value.status_code == 500

    # The original repository file must be restored.
    assert documentation.read_text(encoding="utf-8") == (
        "# Project\n\nOld documentation\n\nOther content\n"
    )

    db.rollback.assert_called()