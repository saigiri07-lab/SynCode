from unittest.mock import MagicMock

from app.services.documentation_editing import edit_suggestion
from app.services.documentation_decision import decide_suggestion
from app.services.documentation_status import update_review_status


def test_complete_documentation_review_workflow():

    db = MagicMock()

    review = MagicMock()
    review.status = "pending"

    suggestion1 = MagicMock()
    suggestion1.id = 1
    suggestion1.status = "pending"
    suggestion1.proposed_content = "Old documentation"
    suggestion1.validation_status = "verified"

    suggestion2 = MagicMock()
    suggestion2.id = 2
    suggestion2.status = "pending"
    suggestion2.proposed_content = "Another documentation update"
    suggestion2.validation_status = "verified"

    review.suggestions = [suggestion1, suggestion2]

    # STEP 1: Edit the first suggestion

    edited = edit_suggestion(
        db,
        suggestion1,
        "Updated documentation"
    )

    assert edited.proposed_content == "Updated documentation"
    assert edited.status == "pending"

    # Editing must invalidate previous validation.

    assert edited.validation_status == "not_checked"

    # STEP 2: Simulate successful revalidation.
    # In the complete application, the source validator performs this step.

    suggestion1.validation_status = "verified"

    # STEP 3: Approve the first suggestion

    approved = decide_suggestion(
        db,
        suggestion1,
        "approved"
    )

    assert approved.status == "approved"

    # STEP 4: Reject the second suggestion

    rejected = decide_suggestion(
        db,
        suggestion2,
        "rejected"
    )

    assert rejected.status == "rejected"

    # STEP 5: Update the overall review status

    updated_review = update_review_status(
        db,
        review,
        commit=False
    )

    assert updated_review.status == "partially_approved"

    # STEP 6: Verify database interactions

    assert db.commit.call_count >= 2