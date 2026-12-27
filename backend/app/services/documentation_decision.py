from sqlalchemy.orm import Session

from app.services.documentation_history import record_suggestion_event


VALID_DECISIONS = {"approved", "rejected"}


def decide_suggestion(
    db: Session,
    suggestion,
    decision: str,
    actor_id: int | None = None,
    commit: bool = True,
):
    """
    Approve or reject a documentation suggestion.

    Rules:
    - Approved suggestions are permanently locked.
    - Pending suggestions can be approved or rejected.
    - Rejected suggestions can be reconsidered.
    - Approval requires verified source validation.
    - Every decision is recorded in suggestion history.
    """

    decision = str(decision).strip().lower()

    if decision not in VALID_DECISIONS:
        raise ValueError(
            "Decision must be either 'approved' or 'rejected'."
        )

    current_status = str(
        getattr(suggestion, "status", "pending") or "pending"
    ).strip().lower()

    # Approval is permanent.
    if current_status == "approved":
        raise ValueError(
            "This suggestion has already been approved and is permanently locked."
        )

    # Only pending and rejected suggestions can be reconsidered.
    if current_status not in {"pending", "rejected"}:
        raise ValueError(
            f"Cannot change a suggestion with status '{current_status}'."
        )

    # Approval requires successful source verification.
    validation_status = str(
        getattr(suggestion, "validation_status", "unverifiable") or ""
    ).strip().lower()

    if decision == "approved" and validation_status != "verified":
        raise ValueError(
            "Only source-verified suggestions can be approved. "
            "Current validation status: "
            f"{validation_status or 'unverifiable'}."
        )

    previous_status = current_status
    previous_content = getattr(
        suggestion,
        "proposed_content",
        None,
    )

    suggestion.status = decision

    record_suggestion_event(
        db=db,
        suggestion_id=suggestion.id,
        event_type=decision,
        actor_id=actor_id,
        previous_content=previous_content,
        new_content=previous_content,
        details=(
            f"Suggestion status changed from "
            f"'{previous_status}' to '{decision}'."
        ),
    )

    db.add(suggestion)

    if commit:
        db.commit()
        db.refresh(suggestion)
    else:
        db.flush()

    return suggestion


def reuse_rejected_suggestion(
    db: Session,
    suggestion,
    actor_id: int | None = None,
    commit: bool = True,
):
    """
    Reopen a rejected suggestion for reconsideration.

    Approved suggestions can never be reopened.
    """

    current_status = str(
        getattr(suggestion, "status", "pending") or "pending"
    ).strip().lower()

    if current_status == "approved":
        raise ValueError(
            "Approved suggestions are permanently locked."
        )

    if current_status != "rejected":
        raise ValueError(
            "Only rejected suggestions can be reopened."
        )

    suggestion.status = "pending"

    record_suggestion_event(
        db=db,
        suggestion_id=suggestion.id,
        event_type="reopened",
        actor_id=actor_id,
        previous_content=suggestion.proposed_content,
        new_content=suggestion.proposed_content,
        details="Rejected suggestion reopened for reconsideration.",
    )

    db.add(suggestion)

    if commit:
        db.commit()
        db.refresh(suggestion)
    else:
        db.flush()

    return suggestion