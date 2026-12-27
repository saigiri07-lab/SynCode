from unittest.mock import MagicMock

from app.models import DocumentationSuggestionHistory
from app.services.documentation_history import (
    record_suggestion_event,
)


def test_record_suggestion_event_creates_correct_history():

    db = MagicMock()

    event = record_suggestion_event(
        db=db,
        suggestion_id=15,
        event_type="documentation_saved",
        actor_id=10,
        previous_content="Old documentation",
        new_content="Updated documentation",
        details="Saved README.md. Backup: README.md.syncode.bak",
    )

    assert isinstance(event, DocumentationSuggestionHistory)

    assert event.suggestion_id == 15
    assert event.actor_id == 10
    assert event.event_type == "documentation_saved"
    assert event.previous_content == "Old documentation"
    assert event.new_content == "Updated documentation"
    assert "README.md.syncode.bak" in event.details

    db.add.assert_called_once_with(event)


def test_record_suggestion_event_supports_optional_fields():

    db = MagicMock()

    event = record_suggestion_event(
        db=db,
        suggestion_id=20,
        event_type="rejected",
    )

    assert event.suggestion_id == 20
    assert event.actor_id is None
    assert event.previous_content is None
    assert event.new_content is None
    assert event.details is None

    db.add.assert_called_once_with(event)