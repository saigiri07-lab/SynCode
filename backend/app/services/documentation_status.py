
from sqlalchemy.orm import Session

from app.models import DocumentationReview


def update_review_status(
    db: Session,
    review: DocumentationReview,
    commit: bool = True,
) -> DocumentationReview:

    suggestions = review.suggestions

    if not suggestions:
        review.status = "pending"

    else:
        statuses = {
            suggestion.status
            for suggestion in suggestions
        }

        if "pending" in statuses:
            review.status = "pending"

        elif statuses == {"approved"}:
            review.status = "approved"

        elif statuses == {"rejected"}:
            review.status = "rejected"

        else:
            review.status = "partially_approved"

    if commit:
        db.commit()
        db.refresh(review)

    return review
