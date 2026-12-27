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
    GitHubConnection,
)
from app.security.authentication import get_current_user

import app.api.github_publish as publishing_api


SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture
def publishing_setup():

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="publisher1",
        email="publisher1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="publisher2",
        email="publisher2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

    project = Project(
        name="GitHub Test Project",
        description="Publishing test repository",
        source_type="github",
        repository_url="https://github.com/test-owner/test-repo",
        owner_id=user1.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="github-test-upload",
        source_type="github",
        storage_path="test/storage",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    review = DocumentationReview(
        project_version_id=version.id,
        created_by_id=user1.id,
        title="GitHub Publishing Review",
        analysis_summary="Documentation updates required.",
        status="approved",
    )

    db.add(review)
    db.commit()
    db.refresh(review)

    suggestion = DocumentationSuggestion(
        review_id=review.id,
        documentation_file="README.md",
        existing_content="Old documentation",
        proposed_content="Updated documentation",
        related_code_component="main",
        reason="Documentation needs updating.",
        code_evidence="def main(): pass",
        consequence_if_not_updated="Users may misunderstand the code.",
        status="approved",
    )

    db.add(suggestion)
    db.commit()
    db.refresh(suggestion)

    connection = GitHubConnection(
        user_id=user1.id,
        installation_id=123456,
        account_id=987654,
        account_login="test-owner",
        account_type="User",
        repository_selection="all",
    )

    db.add(connection)
    db.commit()
    db.refresh(connection)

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
        "review": review,
        "suggestion": suggestion,
        "connection": connection,
        "current_user": current_user,
    }

    client.close()
    app.dependency_overrides.clear()
    db.close()

    Base.metadata.drop_all(bind=engine)


def mock_github_access(monkeypatch):

    monkeypatch.setattr(
        publishing_api,
        "generate_installation_access_token",
        lambda installation_id: {
            "token": "test-access-token",
            "expires_at": "2099-01-01T00:00:00Z",
            "permissions": {
                "contents": "write",
                "metadata": "read",
            },
            "repositories": [],
        },
    )

    monkeypatch.setattr(
        publishing_api,
        "verify_installation_repository_access",
        lambda access_token, owner, repository: {
            "full_name": f"{owner}/{repository}",
            "default_branch": "main",
            "private": False,
        },
    )


def test_publish_success(publishing_setup, monkeypatch):

    mock_github_access(monkeypatch)

    monkeypatch.setattr(
        publishing_api,
        "publish_documentation_file",
        lambda **kwargs: {
            "file_path": "docs/syncode/README.md",
            "action": "created",
            "file_sha": "test-file-sha",
            "commit_sha": "test-commit-sha",
            "commit_url": "https://github.com/test-owner/test-repo/commit/test",
        },
    )

    client = publishing_setup["client"]
    review = publishing_setup["review"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["publication_status"] == "published"
    assert data["successful_files"] == 1
    assert data["failed_files"] == 0
    assert data["branch"] == "main"
    assert data["results"][0]["status"] == "success"


def test_prevent_publishing_another_users_review(
    publishing_setup,
):

    client = publishing_setup["client"]
    review = publishing_setup["review"]

    publishing_setup["current_user"]["user"] = (
        publishing_setup["user2"]
    )

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 404


def test_prevent_publishing_without_github_connection(
    publishing_setup,
):

    db = publishing_setup["db"]
    connection = publishing_setup["connection"]

    db.delete(connection)
    db.commit()

    client = publishing_setup["client"]
    review = publishing_setup["review"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 403


def test_prevent_publishing_without_approved_suggestions(
    publishing_setup,
):

    db = publishing_setup["db"]
    suggestion = publishing_setup["suggestion"]

    suggestion.status = "pending"
    db.commit()

    client = publishing_setup["client"]
    review = publishing_setup["review"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 400
    assert "No approved documentation" in response.json()["detail"]


def test_prevent_publishing_without_write_permission(
    publishing_setup,
    monkeypatch,
):

    monkeypatch.setattr(
        publishing_api,
        "generate_installation_access_token",
        lambda installation_id: {
            "token": "test-access-token",
            "expires_at": "2099-01-01T00:00:00Z",
            "permissions": {
                "contents": "read",
            },
        },
    )

    client = publishing_setup["client"]
    review = publishing_setup["review"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 403
    assert "Contents write permission" in response.json()["detail"]


def test_prevent_publishing_without_repository_access(
    publishing_setup,
    monkeypatch,
):

    monkeypatch.setattr(
        publishing_api,
        "generate_installation_access_token",
        lambda installation_id: {
            "token": "test-access-token",
            "expires_at": "2099-01-01T00:00:00Z",
            "permissions": {
                "contents": "write",
            },
        },
    )

    def deny_repository_access(**kwargs):
        raise RuntimeError("Repository access denied")

    monkeypatch.setattr(
        publishing_api,
        "verify_installation_repository_access",
        deny_repository_access,
    )

    client = publishing_setup["client"]
    review = publishing_setup["review"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 403
    assert "cannot access" in response.json()["detail"]


def test_partial_publication(
    publishing_setup,
    monkeypatch,
):

    db = publishing_setup["db"]
    review = publishing_setup["review"]

    second_suggestion = DocumentationSuggestion(
        review_id=review.id,
        documentation_file="API.md",
        existing_content="Old API",
        proposed_content="Updated API",
        related_code_component="api",
        reason="API documentation needs updating.",
        code_evidence="def api(): pass",
        consequence_if_not_updated="API usage may be unclear.",
        status="approved",
    )

    db.add(second_suggestion)
    db.commit()

    mock_github_access(monkeypatch)

    call_count = {"value": 0}

    def publish_file(**kwargs):

        call_count["value"] += 1

        if call_count["value"] == 1:
            return {
                "file_path": "docs/syncode/README.md",
                "action": "created",
            }

        raise RuntimeError("GitHub rejected the file")

    monkeypatch.setattr(
        publishing_api,
        "publish_documentation_file",
        publish_file,
    )

    client = publishing_setup["client"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["publication_status"] == "partially_published"
    assert data["successful_files"] == 1
    assert data["failed_files"] == 1


def test_invalid_repository_url(
    publishing_setup,
):

    project = publishing_setup["project"]
    db = publishing_setup["db"]

    project.repository_url = "https://example.com/test-owner/test-repo"
    db.commit()

    client = publishing_setup["client"]
    review = publishing_setup["review"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 400
    assert "Invalid GitHub repository URL" in response.json()["detail"]