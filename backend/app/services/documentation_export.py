from sqlalchemy.orm import Session

from app.models import DocumentationSuggestion


def get_approved_documentation(
    db: Session,
    review_id: int,
) -> list[dict]:

    suggestions = (
        db.query(DocumentationSuggestion)
        .filter(
            DocumentationSuggestion.review_id == review_id,
            DocumentationSuggestion.status == "approved",
        )
        .order_by(DocumentationSuggestion.id)
        .all()
    )

    export_files = []

    for suggestion in suggestions:

        export_files.append({
            "suggestion_id": suggestion.id,
            "documentation_file": suggestion.documentation_file,
            "content": suggestion.proposed_content,
        })

    return export_files