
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
def impact_api_setup(tmp_path):

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="impactuser1",
        email="impactuser1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="impactuser2",
        email="impactuser2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

    project = Project(
        name="Impact Test Project",
        description="Repository impact integration test",
        source_type="zip",
        owner_id=user1.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    repository_path = tmp_path / "repository"
    repository_path.mkdir()

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="impact-test-upload",
        source_type="zip",
        storage_path=str(repository_path),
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
        "project": project,
        "version": version,
        "current_user": current_user,
        "repository_path": repository_path,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def fake_repository_analysis():

    return {
        "analysis": {
            "code_analysis": {
                "summary": "The add function was modified.",
                "changed_components": [
                    {
                        "name": "add",
                        "change_type": "modified",
                    }
                ],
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
                    "proposed_content": (
                        "The add function returns the sum of two values."
                    ),
                    "related_code_component": "add",
                    "reason": "The function behaviour changed.",
                    "code_evidence": "def add(a, b): return a + b",
                    "consequence_if_not_updated": (
                        "Users may misunderstand the function."
                    ),
                }
            ],
            "limitations": [],
        },
        "changed_components": [
            {
                "file_path": "calculator.py",
                "name": "add",
                "change_type": "modified",
            }
        ],
        "impact_analysis": {
            "success": True,
            "impacts": [],
            "affected_files": [],
            "summary": "One component was analysed.",
            "error": None,
        },
        "documentation_impact": {
            "success": True,
            "documentation_impacts": [],
            "unmatched_components": [],
            "summary": "Documentation impact analysis completed.",
        },
    }


def test_initial_repository_analysis(
    impact_api_setup,
    fake_repository_analysis,
):

    client = impact_api_setup["client"]
    version = impact_api_setup["version"]

    with patch(
        "app.api.documentation.analyze_repository_documentation",
        return_value=fake_repository_analysis,
    ) as mock_analysis:

        response = client.post(
            f"/documentation/versions/{version.id}/analyze-repository"
        )

    assert response.status_code == 201

    data = response.json()

    assert data["analysis_mode"] == "initial_analysis"
    assert data["version_id"] == version.id
    assert data["previous_version_id"] is None

    assert data["changed_components"] == (
        fake_repository_analysis["changed_components"]
    )

    assert data["impact_analysis"] == (
        fake_repository_analysis["impact_analysis"]
    )

    assert data["documentation_impact"] == (
        fake_repository_analysis["documentation_impact"]
    )

    assert data["review"]["project_version_id"] == version.id
    assert data["review"]["status"] == "pending"

    assert len(data["suggestions"]) == 1
    assert data["suggestions"][0]["documentation_file"] == "README.md"

    mock_analysis.assert_called_once_with(
        version.storage_path,
        None,
    )

    assert (
        impact_api_setup["db"].query(DocumentationReview).count()
        == 1
    )

    assert (
        impact_api_setup["db"].query(DocumentationSuggestion).count()
        == 1
    )


def test_version_comparison_analysis(
    impact_api_setup,
    fake_repository_analysis,
    tmp_path,
):

    client = impact_api_setup["client"]
    version = impact_api_setup["version"]

    previous_repository = tmp_path / "previous_repository"
    previous_repository.mkdir()

    previous_version = ProjectVersion(
        project_id=impact_api_setup["project"].id,
        version_number=version.version_number - 1,
        upload_id="previous-upload",
        source_type="zip",
        storage_path=str(previous_repository),
    )

    impact_api_setup["db"].add(previous_version)
    impact_api_setup["db"].commit()
    impact_api_setup["db"].refresh(previous_version)

    with patch(
        "app.api.documentation.analyze_repository_documentation",
        return_value=fake_repository_analysis,
    ) as mock_analysis:

        response = client.post(
            f"/documentation/versions/{version.id}/analyze-repository"
        )

    assert response.status_code == 201

    data = response.json()

    assert data["analysis_mode"] == "version_comparison"
    assert data["previous_version_id"] == previous_version.id

    mock_analysis.assert_called_once_with(
        version.storage_path,
        previous_version.storage_path,
    )


def test_repository_analysis_rejects_another_users_version(
    impact_api_setup,
):

    client = impact_api_setup["client"]
    version = impact_api_setup["version"]

    impact_api_setup["current_user"]["user"] = (
        impact_api_setup["user2"]
    )

    with patch(
        "app.api.documentation.analyze_repository_documentation"
    ) as mock_analysis:

        response = client.post(
            f"/documentation/versions/{version.id}/analyze-repository"
        )

    assert response.status_code == 404
    mock_analysis.assert_not_called()


def test_repository_analysis_rejects_missing_version(
    impact_api_setup,
):

    client = impact_api_setup["client"]

    with patch(
        "app.api.documentation.analyze_repository_documentation"
    ) as mock_analysis:

        response = client.post(
            "/documentation/versions/9999/analyze-repository"
        )

    assert response.status_code == 404
    mock_analysis.assert_not_called()


def test_repository_analysis_rejects_missing_storage_path(
    impact_api_setup,
):

    client = impact_api_setup["client"]
    version = impact_api_setup["version"]

    version.storage_path = ""
    impact_api_setup["db"].commit()

    with patch(
        "app.api.documentation.analyze_repository_documentation"
    ) as mock_analysis:

        response = client.post(
            f"/documentation/versions/{version.id}/analyze-repository"
        )

    assert response.status_code == 400
    mock_analysis.assert_not_called()


def test_repository_analysis_handles_gemini_failure(
    impact_api_setup,
):

    client = impact_api_setup["client"]
    version = impact_api_setup["version"]

    with patch(
        "app.api.documentation.analyze_repository_documentation",
        side_effect=GeminiGenerationError(
            "Gemini API request failed"
        ),
    ):

        response = client.post(
            f"/documentation/versions/{version.id}/analyze-repository"
        )

    assert response.status_code == 502

    assert (
        impact_api_setup["db"].query(DocumentationReview).count()
        == 0
    )

    assert (
        impact_api_setup["db"].query(DocumentationSuggestion).count()
        == 0
    )


def test_repository_analysis_handles_persistence_failure(
    impact_api_setup,
    fake_repository_analysis,
):

    client = impact_api_setup["client"]
    version = impact_api_setup["version"]

    with patch(
        "app.api.documentation.analyze_repository_documentation",
        return_value=fake_repository_analysis,
    ), patch(
        "app.api.documentation.save_documentation_analysis",
        side_effect=RuntimeError("Database persistence failed"),
    ):

        response = client.post(
            f"/documentation/versions/{version.id}/analyze-repository"
        )

    assert response.status_code == 500

    assert (
        impact_api_setup["db"].query(DocumentationReview).count()
        == 0
    )

    assert (
        impact_api_setup["db"].query(DocumentationSuggestion).count()
        == 0
    )
