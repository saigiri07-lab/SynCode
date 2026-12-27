import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base, get_db
from app.main import app
from app.models import User, Project, ProjectVersion
from app.models.documentation_review import DocumentationReview
from app.models.documentation_suggestion import DocumentationSuggestion
from app.models.documentation_suggestion_history import (
    DocumentationSuggestionHistory,
)
from app.security.authentication import get_current_user


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture
def projects_api_setup():

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="projectuser1",
        email="projectuser1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="projectuser2",
        email="projectuser2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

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
        "current_user": current_user,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_create_zip_project(projects_api_setup):

    client = projects_api_setup["client"]

    response = client.post(
        "/projects/",
        json={
            "name": "Test Project",
            "description": "Project description",
            "source_type": "zip",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Test Project"
    assert data["source_type"] == "zip"
    assert data["repository_url"] is None
    assert data["owner_id"] == projects_api_setup["user1"].id


def test_create_github_project(projects_api_setup):

    client = projects_api_setup["client"]

    response = client.post(
        "/projects/",
        json={
            "name": "GitHub Project",
            "description": "GitHub repository",
            "source_type": "github",
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 201

    assert response.json()["source_type"] == "github"
    assert response.json()["repository_url"] == (
        "https://github.com/example/repository"
    )


def test_create_github_project_without_url(projects_api_setup):

    client = projects_api_setup["client"]

    response = client.post(
        "/projects/",
        json={
            "name": "Invalid Project",
            "source_type": "github",
        },
    )

    assert response.status_code == 400


def test_create_zip_project_with_url(projects_api_setup):

    client = projects_api_setup["client"]

    response = client.post(
        "/projects/",
        json={
            "name": "Invalid ZIP Project",
            "source_type": "zip",
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 400


def test_get_projects(projects_api_setup):

    client = projects_api_setup["client"]

    client.post(
        "/projects/",
        json={
            "name": "Project One",
            "source_type": "zip",
        },
    )

    client.post(
        "/projects/",
        json={
            "name": "Project Two",
            "source_type": "zip",
        },
    )

    response = client.get("/projects/")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_project(projects_api_setup):

    client = projects_api_setup["client"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Single Project",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Single Project"


def test_get_nonexistent_project(projects_api_setup):

    client = projects_api_setup["client"]

    response = client.get("/projects/9999")

    assert response.status_code == 404


def test_user_cannot_access_another_users_project(
    projects_api_setup,
):

    client = projects_api_setup["client"]
    current_user = projects_api_setup["current_user"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Private Project",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    current_user["user"] = projects_api_setup["user2"]

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 404


def test_update_project(projects_api_setup):

    client = projects_api_setup["client"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Old Name",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    response = client.put(
        f"/projects/{project_id}",
        json={
            "name": "Updated Name",
            "description": "Updated description",
            "source_type": "zip",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Name"
    assert response.json()["description"] == "Updated description"


def test_update_nonexistent_project(projects_api_setup):

    client = projects_api_setup["client"]

    response = client.put(
        "/projects/9999",
        json={
            "name": "Updated",
            "source_type": "zip",
        },
    )

    assert response.status_code == 404


def test_delete_project(projects_api_setup):

    client = projects_api_setup["client"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Delete Project",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    response = client.delete(f"/projects/{project_id}")

    assert response.status_code == 200
    assert response.json()["message"] == "Project deleted successfully"

    get_response = client.get(f"/projects/{project_id}")

    assert get_response.status_code == 404


def test_delete_another_users_project(projects_api_setup):

    client = projects_api_setup["client"]
    current_user = projects_api_setup["current_user"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Protected Project",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    current_user["user"] = projects_api_setup["user2"]

    response = client.delete(f"/projects/{project_id}")

    assert response.status_code == 404


def test_get_project_versions(projects_api_setup):

    client = projects_api_setup["client"]
    db = projects_api_setup["db"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Versioned Project",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    db.add_all([
        ProjectVersion(
            project_id=project_id,
            version_number=2,
            upload_id="upload-2",
            source_type="zip",
            storage_path="storage/version2",
        ),
        ProjectVersion(
            project_id=project_id,
            version_number=1,
            upload_id="upload-1",
            source_type="zip",
            storage_path="storage/version1",
        ),
    ])

    db.commit()

    response = client.get(
        f"/projects/{project_id}/versions"
    )

    assert response.status_code == 200

    versions = response.json()

    assert len(versions) == 2
    assert versions[0]["version_number"] == 1
    assert versions[1]["version_number"] == 2


def test_get_specific_project_version(projects_api_setup):

    client = projects_api_setup["client"]
    db = projects_api_setup["db"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Version Test",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    version = ProjectVersion(
        project_id=project_id,
        version_number=1,
        upload_id="version-upload",
        source_type="zip",
        storage_path="storage/version1",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    response = client.get(
        f"/projects/{project_id}/versions/{version.id}"
    )

    assert response.status_code == 200
    assert response.json()["version_number"] == 1


def test_get_nonexistent_project_version(projects_api_setup):

    client = projects_api_setup["client"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Version Test",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    response = client.get(
        f"/projects/{project_id}/versions/9999"
    )

    assert response.status_code == 404


def test_get_versions_of_another_users_project(
    projects_api_setup,
):

    client = projects_api_setup["client"]
    current_user = projects_api_setup["current_user"]

    create_response = client.post(
        "/projects/",
        json={
            "name": "Private Version Project",
            "source_type": "zip",
        },
    )

    project_id = create_response.json()["id"]

    current_user["user"] = projects_api_setup["user2"]

    response = client.get(
        f"/projects/{project_id}/versions"
    )

    assert response.status_code == 404


def test_delete_project_cascades_documentation_and_preserves_other_project(
    projects_api_setup,
):

    client = projects_api_setup["client"]
    db = projects_api_setup["db"]
    user = projects_api_setup["user1"]

    # Create two independent projects.
    project_ids = []

    for name in ["Project To Delete", "Project To Preserve"]:
        response = client.post(
            "/projects/",
            json={
                "name": name,
                "source_type": "zip",
            },
        )

        assert response.status_code == 201
        project_ids.append(response.json()["id"])

    delete_project_id, preserve_project_id = project_ids

    # Create one version for each project.
    versions = []

    for project_id, upload_id in [
        (delete_project_id, "delete-upload"),
        (preserve_project_id, "preserve-upload"),
    ]:
        version = ProjectVersion(
            project_id=project_id,
            version_number=1,
            upload_id=upload_id,
            source_type="zip",
            storage_path=f"storage/projects/{project_id}/version1",
        )

        db.add(version)
        versions.append(version)

    db.commit()

    for version in versions:
        db.refresh(version)

    # Create documentation review, suggestion and history.
    reviews = []
    suggestions = []
    histories = []

    for version in versions:
        review = DocumentationReview(
            project_version_id=version.id,
            title="Documentation review",
            created_by_id=user.id,
        )

        db.add(review)
        db.flush()

        suggestion = DocumentationSuggestion(
            review_id=review.id,
            documentation_file="README.md",
            existing_content="Old documentation",
            proposed_content="Updated documentation",
            reason="Code change requires documentation update",
        )

        db.add(suggestion)
        db.flush()

        history = DocumentationSuggestionHistory(
            suggestion_id=suggestion.id,
            actor_id=user.id,
            event_type="created",
            new_content="Updated documentation",
        )

        db.add(history)

        reviews.append(review)
        suggestions.append(suggestion)
        histories.append(history)

    db.commit()

    # Save IDs before deletion to avoid expired ORM objects.
    review_ids = [review.id for review in reviews]
    suggestion_ids = [suggestion.id for suggestion in suggestions]
    history_ids = [history.id for history in histories]

    # Delete the first project.
    response = client.delete(
        f"/projects/{delete_project_id}"
    )

    assert response.status_code == 200

    db.expire_all()

    # Documentation belonging to the deleted project must disappear.
    assert db.query(DocumentationReview).filter(
        DocumentationReview.id == review_ids[0]
    ).count() == 0

    assert db.query(DocumentationSuggestion).filter(
        DocumentationSuggestion.id == suggestion_ids[0]
    ).count() == 0

    assert db.query(DocumentationSuggestionHistory).filter(
        DocumentationSuggestionHistory.id == history_ids[0]
    ).count() == 0

    # Documentation belonging to the other project must remain.
    assert db.query(DocumentationReview).filter(
        DocumentationReview.id == review_ids[1]
    ).count() == 1

    assert db.query(DocumentationSuggestion).filter(
        DocumentationSuggestion.id == suggestion_ids[1]
    ).count() == 1

    assert db.query(DocumentationSuggestionHistory).filter(
        DocumentationSuggestionHistory.id == history_ids[1]
    ).count() == 1