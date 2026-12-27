from sqlalchemy.orm import Session

from app.models import DocumentationSuggestionHistory


def record_suggestion_event(
    db: Session,
    suggestion_id: int,
    event_type: str,
    actor_id: int | None = None,
    previous_content: str | None = None,
    new_content: str | None = None,
    details: str | None = None,
):
    event = DocumentationSuggestionHistory(
        suggestion_id=suggestion_id,
        actor_id=actor_id,
        event_type=event_type,
        previous_content=previous_content,
        new_content=new_content,
        details=details,
    )

    db.add(event)

    return event


def get_suggestion_history(
    db: Session,
    suggestion_id: int,
):
    return (
        db.query(DocumentationSuggestionHistory)
        .filter(
            DocumentationSuggestionHistory.suggestion_id
            == suggestion_id
        )
        .order_by(
            DocumentationSuggestionHistory.created_at.asc(),
            DocumentationSuggestionHistory.id.asc(),
        )
        .all()
    )