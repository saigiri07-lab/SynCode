import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base, get_db
from app.main import app

from app.models import (
    User,
    Project,
    ProjectVersion,
    DocumentationReview,
    DocumentationSuggestion,
)

from app.models.documentation_suggestion_history import (
    DocumentationSuggestionHistory,
)

from app.security.authentication import get_current_user


@pytest.fixture
def history_api_setup():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="history_user1",
        email="history_user1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="history_user2",
        email="history_user2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

    project = Project(
        name="History API Test Project",
        description="Testing documentation history API",
        source_type="zip",
        owner_id=user1.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="history-api-test",
        source_type="zip",
        storage_path="test/history",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    current_user = {
        "user": user1
    }

    def override_get_db():
        yield db

    def override_get_current_user():
        return current_user["user"]

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = (
        override_get_current_user
    )

    client = TestClient(app)

    yield {
        "client": client,
        "db": db,
        "user1": user1,
        "user2": user2,
        "version": version,
        "current_user": current_user,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_test_suggestion(db, version):
    review = DocumentationReview(
        project_version_id=version.id,
        title="History API Test",
        analysis_summary="Testing suggestion history",
        status="pending",
    )

    db.add(review)
    db.commit()
    db.refresh(review)

    suggestion = DocumentationSuggestion(
        review_id=review.id,
        documentation_file="README.md",
        proposed_content="Initial documentation",
        existing_content="Old documentation",
        related_code_component="calculate_total",
        reason="Documentation needs updating",
        status="pending",
        validation_status="verified",
    )

    db.add(suggestion)
    db.commit()
    db.refresh(suggestion)

    return suggestion


def test_edit_endpoint_records_authenticated_actor(
    history_api_setup,
):
    db = history_api_setup["db"]
    client = history_api_setup["client"]
    version = history_api_setup["version"]
    user = history_api_setup["user1"]

    suggestion = create_test_suggestion(db, version)

    response = client.patch(
        f"/documentation/suggestions/{suggestion.id}",
        json={
            "proposed_content": "Updated documentation"
        },
    )

    assert response.status_code == 200

    event = (
        db.query(DocumentationSuggestionHistory)
        .filter(
            DocumentationSuggestionHistory.suggestion_id
            == suggestion.id
        )
        .one()
    )

    assert event.event_type == "edited"
    assert event.actor_id == user.id
    assert event.previous_content == "Initial documentation"
    assert event.new_content == "Updated documentation"


def test_approval_endpoint_records_authenticated_actor(
    history_api_setup,
):
    db = history_api_setup["db"]
    client = history_api_setup["client"]
    version = history_api_setup["version"]
    user = history_api_setup["user1"]

    suggestion = create_test_suggestion(db, version)

    response = client.post(
        f"/documentation/suggestions/{suggestion.id}/approve"
    )

    assert response.status_code == 200

    event = (
        db.query(DocumentationSuggestionHistory)
        .filter(
            DocumentationSuggestionHistory.suggestion_id
            == suggestion.id
        )
        .one()
    )

    assert event.event_type == "approved"
    assert event.actor_id == user.id


def test_rejection_endpoint_records_authenticated_actor(
    history_api_setup,
):
    db = history_api_setup["db"]
    client = history_api_setup["client"]
    version = history_api_setup["version"]
    user = history_api_setup["user1"]

    suggestion = create_test_suggestion(db, version)

    response = client.post(
        f"/documentation/suggestions/{suggestion.id}/reject"
    )

    assert response.status_code == 200

    event = (
        db.query(DocumentationSuggestionHistory)
        .filter(
            DocumentationSuggestionHistory.suggestion_id
            == suggestion.id
        )
        .one()
    )

    assert event.event_type == "rejected"
    assert event.actor_id == user.id


def test_history_endpoint_returns_events_in_order(
    history_api_setup,
):
    db = history_api_setup["db"]
    client = history_api_setup["client"]
    version = history_api_setup["version"]

    suggestion = create_test_suggestion(db, version)

    first = DocumentationSuggestionHistory(
        suggestion_id=suggestion.id,
        actor_id=history_api_setup["user1"].id,
        event_type="created",
        new_content="Initial documentation",
        details="Suggestion created",
    )

    second = DocumentationSuggestionHistory(
        suggestion_id=suggestion.id,
        actor_id=history_api_setup["user1"].id,
        event_type="edited",
        previous_content="Initial documentation",
        new_content="Updated documentation",
        details="Suggestion edited",
    )

    db.add_all([first, second])
    db.commit()

    response = client.get(
        f"/documentation/suggestions/{suggestion.id}/history"
    )

    assert response.status_code == 200

    events = response.json()

    assert len(events) == 2
    assert events[0]["event_type"] == "created"
    assert events[1]["event_type"] == "edited"


def test_history_endpoint_rejects_other_users(
    history_api_setup,
):
    db = history_api_setup["db"]
    client = history_api_setup["client"]
    version = history_api_setup["version"]

    suggestion = create_test_suggestion(db, version)

    db.add(
        DocumentationSuggestionHistory(
            suggestion_id=suggestion.id,
            actor_id=history_api_setup["user1"].id,
            event_type="created",
            new_content="Initial documentation",
        )
    )

    db.commit()

    history_api_setup["current_user"]["user"] = (
        history_api_setup["user2"]
    )

    response = client.get(
        f"/documentation/suggestions/{suggestion.id}/history"
    )

    assert response.status_code == 404