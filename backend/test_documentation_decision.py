
from unittest.mock import MagicMock

import pytest

from app.services.documentation_decision import decide_suggestion


def test_approve_suggestion():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.status = "pending"
    suggestion.validation_status = "verified"

    result = decide_suggestion(
        db,
        suggestion,
        "approved"
    )

    assert result.status == "approved"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(suggestion)


def test_reject_suggestion():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.status = "pending"

    result = decide_suggestion(
        db,
        suggestion,
        "rejected"
    )

    assert result.status == "rejected"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(suggestion)


def test_invalid_decision():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.status = "pending"

    with pytest.raises(ValueError):
        decide_suggestion(
            db,
            suggestion,
            "edited"
        )

    db.commit.assert_not_called()


def test_already_decided_suggestion():
    db = MagicMock()
    suggestion = MagicMock()
    suggestion.status = "approved"

    with pytest.raises(ValueError):
        decide_suggestion(
            db,
            suggestion,
            "rejected"
        )

    db.commit.assert_not_called()
