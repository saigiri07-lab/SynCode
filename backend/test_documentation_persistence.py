
import pytest
from unittest.mock import MagicMock

from app.services.documentation_persistence import (
    save_documentation_analysis,
)


@pytest.fixture
def sample_analysis():

    return {
        "code_analysis": {
            "summary": "An add function was identified.",
            "changed_components": [],
        },
        "documentation_analysis": {
            "summary": "Documentation needs an update.",
            "outdated_documentation": [],
            "missing_documentation": [],
        },
        "suggested_updates": [
            {
                "documentation_file": "README.md",
                "existing_content": "Old content",
                "proposed_content": "The add function returns the sum.",
                "related_code_component": "add",
                "reason": "The function is not documented.",
                "code_evidence": "def add(a, b): return a + b",
                "consequence_if_not_updated": (
                    "Users may not understand the function."
                ),
            }
        ],
        "limitations": [],
    }



def test_save_documentation_analysis(sample_analysis):

    db = MagicMock()

    def assign_review_id():
        for call in db.add.call_args_list:
            obj = call.args[0]

            if obj.__class__.__name__ == "DocumentationReview":
                obj.id = 10

    db.flush.side_effect = assign_review_id

    result = save_documentation_analysis(
        db,
        sample_analysis,
        project_version_id=5,
        created_by_id=2,
    )

    assert result.id == 10
    assert result.project_version_id == 5
    assert result.created_by_id == 2
    assert result.status == "pending"

    added_objects = [
        call.args[0]
        for call in db.add.call_args_list
    ]

    reviews = [
        obj for obj in added_objects
        if obj.__class__.__name__ == "DocumentationReview"
    ]

    suggestions = [
        obj for obj in added_objects
        if obj.__class__.__name__ == "DocumentationSuggestion"
    ]

    assert len(reviews) == 1
    assert len(suggestions) == 1

    suggestion = suggestions[0]

    assert suggestion.review_id == 10
    assert suggestion.documentation_file == "README.md"
    assert suggestion.proposed_content == (
        "The add function returns the sum."
    )
    assert suggestion.status == "pending"

    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_reject_invalid_analysis():

    db = MagicMock()

    with pytest.raises(
        ValueError,
        match="Analysis must be a dictionary"
    ):
        save_documentation_analysis(
            db,
            "invalid",
            project_version_id=5,
            created_by_id=2,
        )

    db.commit.assert_not_called()


def test_reject_missing_suggestions():

    db = MagicMock()

    with pytest.raises(
        ValueError,
        match="Suggested updates section is missing"
    ):
        save_documentation_analysis(
            db,
            {
                "documentation_analysis": {
                    "summary": "Test"
                }
            },
            project_version_id=5,
            created_by_id=2,
        )

    db.commit.assert_not_called()


def test_reject_invalid_suggestion():

    db = MagicMock()

    analysis = {
        "documentation_analysis": {
            "summary": "Test"
        },
        "suggested_updates": [
            {
                "documentation_file": "README.md",
                "reason": "Missing proposed content",
            }
        ],
    }

    with pytest.raises(
        ValueError,
        match="Missing required suggestion field: proposed_content"
    ):
        save_documentation_analysis(
            db,
            analysis,
            project_version_id=5,
            created_by_id=2,
        )

    db.commit.assert_not_called()
