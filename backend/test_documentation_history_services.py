import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base
from app.models import (
    User,
    Project,
    ProjectVersion,
    DocumentationReview,
    DocumentationSuggestion,
)
from app.services.documentation_editing import edit_suggestion
from app.services.documentation_decision import decide_suggestion
from app.services.documentation_history import get_suggestion_history


@pytest.fixture
def history_setup():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(bind=engine)
    db = TestingSession()

    user = User(
        username="servicehistory",
        email="servicehistory@test.com",
        hashed_password="test",
        is_active=True,
    )
    db.add(user)
    db.commit()

    project = Project(
        name="History Service Project",
        description="History service tests",
        source_type="zip",
        owner_id=user.id,
    )
    db.add(project)
    db.commit()

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="service-history-upload",
        source_type="zip",
        storage_path="service/history",
    )
    db.add(version)
    db.commit()

    review = DocumentationReview(
        project_version_id=version.id,
        created_by_id=user.id,
        title="History Service Review",
        status="pending",
    )
    db.add(review)
    db.commit()

    suggestion = DocumentationSuggestion(
        review_id=review.id,
        documentation_file="README.md",
        proposed_content="Original content",
        reason="Testing history",
        status="pending",
        validation_status="not_checked",
    )
    db.add(suggestion)
    db.commit()

    yield {
        "db": db,
        "user": user,
        "suggestion": suggestion,
    }

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_edit_records_previous_and_new_content(history_setup):
    db = history_setup["db"]
    user = history_setup["user"]
    suggestion = history_setup["suggestion"]

    edit_suggestion(
        db,
        suggestion,
        "Updated content",
        actor_id=user.id,
    )

    events = get_suggestion_history(db, suggestion.id)

    assert suggestion.proposed_content == "Updated content"
    assert suggestion.validation_status == "not_checked"
    assert len(events) == 1
    assert events[0].event_type == "edited"
    assert events[0].previous_content == "Original content"
    assert events[0].new_content == "Updated content"
    assert events[0].actor_id == user.id


def test_approving_records_history(history_setup):
    db = history_setup["db"]
    user = history_setup["user"]
    suggestion = history_setup["suggestion"]

    suggestion.validation_status = "verified"
    db.commit()

    decide_suggestion(
        db,
        suggestion,
        "approved",
        actor_id=user.id,
    )

    events = get_suggestion_history(db, suggestion.id)

    assert suggestion.status == "approved"
    assert len(events) == 1
    assert events[0].event_type == "approved"
    assert events[0].actor_id == user.id


def test_rejecting_records_history(history_setup):
    db = history_setup["db"]
    user = history_setup["user"]
    suggestion = history_setup["suggestion"]

    decide_suggestion(
        db,
        suggestion,
        "rejected",
        actor_id=user.id,
    )

    events = get_suggestion_history(db, suggestion.id)

    assert suggestion.status == "rejected"
    assert len(events) == 1
    assert events[0].event_type == "rejected"


def test_editing_same_content_does_not_create_event(history_setup):
    db = history_setup["db"]
    suggestion = history_setup["suggestion"]

    edit_suggestion(
        db,
        suggestion,
        "Original content",
    )

    assert get_suggestion_history(db, suggestion.id) == []


def test_decided_suggestion_cannot_be_edited(history_setup):
    db = history_setup["db"]
    suggestion = history_setup["suggestion"]

    suggestion.validation_status = "verified"
    db.commit()

    decide_suggestion(db, suggestion, "approved")

    with pytest.raises(ValueError):
        edit_suggestion(
            db,
            suggestion,
            "Another version",
        )


def test_suggestion_cannot_be_decided_twice(history_setup):
    db = history_setup["db"]
    suggestion = history_setup["suggestion"]

    suggestion.validation_status = "verified"
    db.commit()

    decide_suggestion(db, suggestion, "approved")

    with pytest.raises(ValueError):
        decide_suggestion(db, suggestion, "rejected")

    events = get_suggestion_history(db, suggestion.id)

    assert len(events) == 1
    assert events[0].event_type == "approved"