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
    DocumentationSuggestionHistory,
)


def test_history_table_is_registered():
    assert (
        "documentation_suggestion_history"
        in Base.metadata.tables
    )


def test_history_record_can_be_persisted():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(bind=engine)
    db = TestingSession()

    user = User(
        username="historyuser",
        email="history@test.com",
        hashed_password="test",
        is_active=True,
    )
    db.add(user)
    db.commit()

    project = Project(
        name="History Test",
        description="Testing history",
        source_type="zip",
        owner_id=user.id,
    )
    db.add(project)
    db.commit()

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="history-upload",
        source_type="zip",
        storage_path="history/path",
    )
    db.add(version)
    db.commit()

    review = DocumentationReview(
        project_version_id=version.id,
        created_by_id=user.id,
        title="Test Review",
        status="pending",
    )
    db.add(review)
    db.commit()

    suggestion = DocumentationSuggestion(
        review_id=review.id,
        documentation_file="README.md",
        proposed_content="New documentation",
        reason="Test reason",
        status="pending",
        validation_status="not_checked",
    )
    db.add(suggestion)
    db.commit()

    history = DocumentationSuggestionHistory(
        suggestion_id=suggestion.id,
        actor_id=user.id,
        event_type="created",
        new_content="New documentation",
        details="Suggestion created.",
    )

    db.add(history)
    db.commit()

    saved = (
        db.query(DocumentationSuggestionHistory)
        .filter_by(suggestion_id=suggestion.id)
        .first()
    )

    assert saved is not None
    assert saved.event_type == "created"
    assert saved.new_content == "New documentation"
    assert saved.actor_id == user.id

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()