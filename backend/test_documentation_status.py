
from unittest.mock import MagicMock

from app.services.documentation_status import update_review_status


def test_empty_review():
    db = MagicMock()
    review = MagicMock()
    review.suggestions = []

    result = update_review_status(db, review)

    assert result.status == "pending"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(review)


def test_pending_review():
    db = MagicMock()
    review = MagicMock()

    suggestion = MagicMock()
    suggestion.status = "pending"

    review.suggestions = [suggestion]

    result = update_review_status(db, review)

    assert result.status == "pending"


def test_all_approved():
    db = MagicMock()
    review = MagicMock()

    suggestion1 = MagicMock()
    suggestion1.status = "approved"

    suggestion2 = MagicMock()
    suggestion2.status = "approved"

    review.suggestions = [suggestion1, suggestion2]

    result = update_review_status(db, review)

    assert result.status == "approved"


def test_all_rejected():
    db = MagicMock()
    review = MagicMock()

    suggestion1 = MagicMock()
    suggestion1.status = "rejected"

    suggestion2 = MagicMock()
    suggestion2.status = "rejected"

    review.suggestions = [suggestion1, suggestion2]

    result = update_review_status(db, review)

    assert result.status == "rejected"


def test_partially_approved():
    db = MagicMock()
    review = MagicMock()

    suggestion1 = MagicMock()
    suggestion1.status = "approved"

    suggestion2 = MagicMock()
    suggestion2.status = "rejected"

    review.suggestions = [suggestion1, suggestion2]

    result = update_review_status(db, review)

    assert result.status == "partially_approved"


def test_pending_suggestion_keeps_review_pending():
    db = MagicMock()
    review = MagicMock()

    suggestion1 = MagicMock()
    suggestion1.status = "approved"

    suggestion2 = MagicMock()
    suggestion2.status = "pending"

    suggestion3 = MagicMock()
    suggestion3.status = "rejected"

    review.suggestions = [
        suggestion1,
        suggestion2,
        suggestion3,
    ]

    result = update_review_status(db, review)

    assert result.status == "pending"


def test_commit_false_does_not_commit_or_refresh():
    db = MagicMock()
    review = MagicMock()

    suggestion = MagicMock()
    suggestion.status = "approved"

    review.suggestions = [suggestion]

    result = update_review_status(
        db,
        review,
        commit=False,
    )

    assert result.status == "approved"
    db.commit.assert_not_called()
    db.refresh.assert_not_called()


def test_commit_true_commits_and_refreshes():
    db = MagicMock()
    review = MagicMock()

    suggestion = MagicMock()
    suggestion.status = "rejected"

    review.suggestions = [suggestion]

    result = update_review_status(
        db,
        review,
        commit=True,
    )

    assert result.status == "rejected"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(review)
