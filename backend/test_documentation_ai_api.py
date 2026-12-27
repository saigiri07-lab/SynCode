
import pytest

from unittest.mock import patch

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
from app.security.authentication import get_current_user
from app.ai.suggestion_generator import GeminiGenerationError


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


@pytest.fixture
def ai_api_setup():

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="aiuser1",
        email="aiuser1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="aiuser2",
        email="aiuser2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

    project = Project(
        name="AI Test Project",
        description="AI integration test",
        source_type="zip",
        owner_id=user1.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="ai-test-upload",
        source_type="zip",
        storage_path="test/storage",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    current_user = {"user": user1}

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


@pytest.fixture
def fake_gemini_analysis():

    return {
        "code_analysis": {
            "summary": "An add function was added.",
            "changed_components": [],
        },
        "documentation_analysis": {
            "summary": "README requires an update.",
            "outdated_documentation": [],
            "missing_documentation": [],
        },
        "suggested_updates": [
            {
                "documentation_file": "README.md",
                "existing_content": "Old content",
                "proposed_content": "The add function returns a sum.",
                "related_code_component": "add",
                "reason": "The function needs documentation.",
                "code_evidence": "def add(a, b): return a + b",
                "consequence_if_not_updated": (
                    "Users may not understand the function."
                ),
            }
        ],
        "limitations": [],
    }


def test_ai_analysis_and_persistence(
    ai_api_setup,
    fake_gemini_analysis,
):

    client = ai_api_setup["client"]
    version = ai_api_setup["version"]

    with patch(
        "app.api.documentation.generate_documentation_suggestions",
        return_value=fake_gemini_analysis,
    ) as mock_gemini:

        response = client.post(
            f"/documentation/versions/{version.id}/analyze",
            json={
                "code_changes": "def add(a, b): return a + b",
                "existing_documentation": "Old README",
            },
        )

    assert response.status_code == 201

    data = response.json()

    assert data["message"] == (
        "Documentation analysis completed successfully"
    )

    assert data["review"]["project_version_id"] == version.id
    assert data["review"]["status"] == "pending"

    assert len(data["suggestions"]) == 1

    assert (
        data["suggestions"][0]["documentation_file"]
        == "README.md"
    )

    mock_gemini.assert_called_once()


def test_ai_analysis_rejects_another_users_version(
    ai_api_setup,
):

    client = ai_api_setup["client"]
    version = ai_api_setup["version"]

    ai_api_setup["current_user"]["user"] = (
        ai_api_setup["user2"]
    )

    with patch(
        "app.api.documentation.generate_documentation_suggestions"
    ) as mock_gemini:

        response = client.post(
            f"/documentation/versions/{version.id}/analyze",
            json={
                "code_changes": "def add(a, b): return a + b",
                "existing_documentation": "Old README",
            },
        )

    assert response.status_code == 404
    mock_gemini.assert_not_called()


def test_ai_analysis_rejects_missing_version(
    ai_api_setup,
):

    client = ai_api_setup["client"]

    with patch(
        "app.api.documentation.generate_documentation_suggestions"
    ) as mock_gemini:

        response = client.post(
            "/documentation/versions/9999/analyze",
            json={
                "code_changes": "def add(a, b): return a + b",
                "existing_documentation": "Old README",
            },
        )

    assert response.status_code == 404
    mock_gemini.assert_not_called()


def test_gemini_api_failure(
    ai_api_setup,
):

    client = ai_api_setup["client"]
    version = ai_api_setup["version"]

    with patch(
        "app.api.documentation.generate_documentation_suggestions",
        side_effect=GeminiGenerationError(
            "Gemini API request failed"
        ),
    ):

        response = client.post(
            f"/documentation/versions/{version.id}/analyze",
            json={
                "code_changes": "def add(a, b): return a + b",
                "existing_documentation": "Old README",
            },
        )

    assert response.status_code == 502

    assert (
        ai_api_setup["db"].query(DocumentationReview).count()
        == 0
    )

    assert (
        ai_api_setup["db"].query(DocumentationSuggestion).count()
        == 0
    )


def test_gemini_invalid_json(
    ai_api_setup,
):

    client = ai_api_setup["client"]
    version = ai_api_setup["version"]

    with patch(
        "app.api.documentation.generate_documentation_suggestions",
        side_effect=ValueError(
            "Gemini returned invalid JSON"
        ),
    ):

        response = client.post(
            f"/documentation/versions/{version.id}/analyze",
            json={
                "code_changes": "def add(a, b): return a + b",
                "existing_documentation": "Old README",
            },
        )

    assert response.status_code == 502

    assert (
        ai_api_setup["db"].query(DocumentationReview).count()
        == 0
    )


def test_gemini_malformed_response(
    ai_api_setup,
):

    client = ai_api_setup["client"]
    version = ai_api_setup["version"]

    with patch(
        "app.api.documentation.generate_documentation_suggestions",
        side_effect=ValueError(
            "Missing response section: suggested_updates"
        ),
    ):

        response = client.post(
            f"/documentation/versions/{version.id}/analyze",
            json={
                "code_changes": "def add(a, b): return a + b",
                "existing_documentation": "Old README",
            },
        )

    assert response.status_code == 502

    assert (
        ai_api_setup["db"].query(DocumentationReview).count()
        == 0
    )

    assert (
        ai_api_setup["db"].query(DocumentationSuggestion).count()
        == 0
    )
