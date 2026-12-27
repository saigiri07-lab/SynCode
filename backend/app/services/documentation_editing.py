
from sqlalchemy.orm import Session

from app.models import DocumentationSuggestion
from app.services.documentation_history import record_suggestion_event


def edit_suggestion(
    db: Session,
    suggestion: DocumentationSuggestion,
    updated_content: str,
    actor_id: int | None = None,
) -> DocumentationSuggestion:

    if suggestion.status != "pending":
        raise ValueError(
            "Only pending suggestions can be edited."
        )

    if not isinstance(updated_content, str):
        raise ValueError(
            "Updated documentation content must be a string."
        )

    if not updated_content.strip():
        raise ValueError(
            "Updated documentation content cannot be empty."
        )

    previous_content = suggestion.proposed_content

    if previous_content == updated_content:
        return suggestion

    previous_validation_status = suggestion.validation_status

    try:
        suggestion.proposed_content = updated_content

        # The previous validation result no longer applies because
        # the proposed documentation content has changed.
        suggestion.validation_status = "not_checked"
        suggestion.validation_details = (
            "Proposed documentation content was edited. "
            "The previous validation result is no longer applicable. "
            "Fresh source validation is required."
        )

        record_suggestion_event(
            db=db,
            suggestion_id=suggestion.id,
            event_type="edited",
            actor_id=actor_id,
            previous_content=previous_content,
            new_content=updated_content,
            details=(
                "Proposed documentation content was edited. "
                "Validation status reset from "
                f"'{previous_validation_status}' to 'not_checked'."
            ),
        )

        db.commit()
        db.refresh(suggestion)

    except Exception:
        db.rollback()
        raise

    return suggestion
