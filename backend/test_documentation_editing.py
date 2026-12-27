
from unittest.mock import MagicMock

import pytest

from app.services.documentation_editing import edit_suggestion


def test_edit_pending_suggestion():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.id = 1
    suggestion.status = "pending"
    suggestion.proposed_content = "Old documentation"
    suggestion.validation_status = "verified"
    suggestion.validation_details = "Previous validation passed."

    result = edit_suggestion(
        db,
        suggestion,
        "Updated documentation"
    )

    assert result.proposed_content == "Updated documentation"
    assert result.validation_status == "not_checked"
    assert "Fresh source validation is required." in (
        result.validation_details
    )

    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(suggestion)


def test_edit_resets_previous_validation_status():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.id = 2
    suggestion.status = "pending"
    suggestion.proposed_content = "Original documentation"
    suggestion.validation_status = "partially_supported"
    suggestion.validation_details = "Some evidence was missing."

    edit_suggestion(
        db,
        suggestion,
        "Revised documentation"
    )

    assert suggestion.validation_status == "not_checked"
    assert "no longer applicable" in (
        suggestion.validation_details
    )


def test_edit_unchanged_content_does_not_create_transaction():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.id = 3
    suggestion.status = "pending"
    suggestion.proposed_content = "Existing documentation"
    suggestion.validation_status = "verified"

    result = edit_suggestion(
        db,
        suggestion,
        "Existing documentation"
    )

    assert result.proposed_content == "Existing documentation"
    assert result.validation_status == "verified"

    db.commit.assert_not_called()
    db.refresh.assert_not_called()
    db.rollback.assert_not_called()


def test_cannot_edit_approved_suggestion():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.status = "approved"

    with pytest.raises(ValueError):
        edit_suggestion(
            db,
            suggestion,
            "Updated documentation"
        )

    db.commit.assert_not_called()


def test_cannot_edit_rejected_suggestion():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.status = "rejected"

    with pytest.raises(ValueError):
        edit_suggestion(
            db,
            suggestion,
            "Updated documentation"
        )

    db.commit.assert_not_called()


def test_empty_content():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.status = "pending"

    with pytest.raises(ValueError):
        edit_suggestion(
            db,
            suggestion,
            "   "
        )

    db.commit.assert_not_called()


def test_invalid_content_type():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.status = "pending"

    with pytest.raises(ValueError):
        edit_suggestion(
            db,
            suggestion,
            None
        )

    db.commit.assert_not_called()


def test_failed_commit_rolls_back():
    db = MagicMock()
    db.commit.side_effect = RuntimeError("Database commit failed")

    suggestion = MagicMock()
    suggestion.id = 4
    suggestion.status = "pending"
    suggestion.proposed_content = "Old documentation"
    suggestion.validation_status = "verified"

    with pytest.raises(RuntimeError):
        edit_suggestion(
            db,
            suggestion,
            "Updated documentation"
        )

    db.commit.assert_called_once()
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()
