import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base, get_db
from app.main import app
from app.models import User, Project, ProjectVersion
from app.security.authentication import get_current_user
from app.api import github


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
def github_api_setup(monkeypatch):

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="githubuser1",
        email="githubuser1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="githubuser2",
        email="githubuser2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

    github_project = Project(
        name="GitHub Project",
        source_type="github",
        repository_url="https://github.com/example/old-repository",
        owner_id=user1.id,
    )

    zip_project = Project(
        name="ZIP Project",
        source_type="zip",
        owner_id=user1.id,
    )

    db.add_all([github_project, zip_project])
    db.commit()

    db.refresh(github_project)
    db.refresh(zip_project)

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
        "github_project": github_project,
        "zip_project": zip_project,
        "current_user": current_user,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_import_github_repository_success(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]
    project = github_api_setup["github_project"]

    def mock_download(repository_url, project_id):
        return {
            "upload_id": "github-upload-1",
            "storage_path": "storage/projects/1/github-upload-1",
        }

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/new-repository",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["project_id"] == project.id
    assert data["version_number"] == 1
    assert data["source_type"] == "github"
    assert data["upload_id"] == "github-upload-1"


def test_import_updates_project_repository_url(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]
    db = github_api_setup["db"]
    project = github_api_setup["github_project"]

    def mock_download(repository_url, project_id):
        return {
            "upload_id": "github-upload-2",
            "storage_path": "storage/projects/1/github-upload-2",
        }

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    new_url = "https://github.com/example/new-repository"

    response = client.post(
        f"/github/{project.id}/import",
        json={"repository_url": new_url},
    )

    assert response.status_code == 201

    db.refresh(project)

    assert project.repository_url.rstrip("/") == new_url.rstrip("/")


def test_import_creates_next_version(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]
    db = github_api_setup["db"]
    project = github_api_setup["github_project"]

    db.add(
        ProjectVersion(
            project_id=project.id,
            version_number=1,
            upload_id="previous-upload",
            source_type="github",
            storage_path="previous/storage",
        )
    )

    db.commit()

    def mock_download(repository_url, project_id):
        return {
            "upload_id": "github-upload-2",
            "storage_path": "storage/projects/1/github-upload-2",
        }

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 201
    assert response.json()["version_number"] == 2


def test_import_rejects_zip_project(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]
    project = github_api_setup["zip_project"]

    def mock_download(repository_url, project_id):
        pytest.fail("Repository downloader should not be called")

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 400


def test_import_rejects_another_users_project(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]
    project = github_api_setup["github_project"]

    github_api_setup["current_user"]["user"] = (
        github_api_setup["user2"]
    )

    def mock_download(repository_url, project_id):
        pytest.fail("Repository downloader should not be called")

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 404


def test_import_rejects_nonexistent_project(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]

    def mock_download(repository_url, project_id):
        pytest.fail("Repository downloader should not be called")

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    response = client.post(
        "/github/9999/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 404


def test_import_rejects_invalid_repository_url(
    github_api_setup,
):

    client = github_api_setup["client"]
    project = github_api_setup["github_project"]

    response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "not-a-valid-url",
        },
    )

    assert response.status_code == 422


def test_import_handles_value_error(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]
    project = github_api_setup["github_project"]

    def mock_download(repository_url, project_id):
        raise ValueError("Invalid repository")

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid repository"


def test_import_handles_download_failure(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]
    project = github_api_setup["github_project"]

    def mock_download(repository_url, project_id):
        raise RuntimeError("Download failed")

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Unable to import GitHub repository"
    )


def test_failed_import_does_not_create_version(
    github_api_setup,
    monkeypatch,
):

    client = github_api_setup["client"]
    db = github_api_setup["db"]
    project = github_api_setup["github_project"]

    def mock_download(repository_url, project_id):
        raise RuntimeError("Download failed")

    monkeypatch.setattr(
        github,
        "download_github_repository",
        mock_download,
    )

    response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert response.status_code == 502

    versions = db.query(ProjectVersion).filter(
        ProjectVersion.project_id == project.id
    ).all()

    assert len(versions) == 0