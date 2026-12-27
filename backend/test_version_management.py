import io
import zipfile

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base, get_db
from app.main import app
from app.models import User, Project
from app.security.authentication import get_current_user
from app.api import github, uploads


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


def create_zip():

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "repository/main.py",
            "print('Hello')",
        )

    buffer.seek(0)
    return buffer


@pytest.fixture
def version_setup(tmp_path, monkeypatch):

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user = User(
        username="versionuser",
        email="versionuser@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="Version Test Project",
        source_type="github",
        repository_url="https://github.com/example/repository",
        owner_id=user.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    monkeypatch.setattr(
        github,
        "download_github_repository",
        lambda repository_url, project_id: {
            "upload_id": "github-upload",
            "storage_path": "github/storage",
        },
    )

    monkeypatch.setattr(
        uploads,
        "STORAGE_DIR",
        tmp_path / "projects",
    )

    def override_get_db():
        yield db

    def override_get_current_user():
        return user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = (
        override_get_current_user
    )

    client = TestClient(app)

    yield {
        "client": client,
        "db": db,
        "project": project,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def update_project_source(client, project_id, source_type):

    repository_url = (
        "https://github.com/example/repository"
        if source_type == "github"
        else None
    )

    return client.put(
        f"/projects/{project_id}",
        json={
            "name": "Version Test Project",
            "source_type": source_type,
            "repository_url": repository_url,
        },
    )


def test_github_then_zip_version_sequence(version_setup):

    client = version_setup["client"]
    project = version_setup["project"]

    github_response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert github_response.status_code == 201
    assert github_response.json()["version_number"] == 1

    update_response = update_project_source(
        client,
        project.id,
        "zip",
    )

    assert update_response.status_code == 200

    zip_response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "repository.zip",
                create_zip(),
                "application/zip",
            )
        },
    )

    assert zip_response.status_code == 201
    assert zip_response.json()["version_number"] == 2


def test_zip_then_github_version_sequence(version_setup):

    client = version_setup["client"]
    project = version_setup["project"]

    update_response = update_project_source(
        client,
        project.id,
        "zip",
    )

    assert update_response.status_code == 200

    zip_response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "repository.zip",
                create_zip(),
                "application/zip",
            )
        },
    )

    assert zip_response.status_code == 201
    assert zip_response.json()["version_number"] == 1

    update_response = update_project_source(
        client,
        project.id,
        "github",
    )

    assert update_response.status_code == 200

    github_response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    assert github_response.status_code == 201
    assert github_response.json()["version_number"] == 2


def test_version_history_contains_both_sources(version_setup):

    client = version_setup["client"]
    project = version_setup["project"]

    client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    update_project_source(client, project.id, "zip")

    client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "repository.zip",
                create_zip(),
                "application/zip",
            )
        },
    )

    response = client.get(
        f"/projects/{project.id}/versions"
    )

    assert response.status_code == 200

    versions = response.json()

    assert len(versions) == 2
    assert [v["version_number"] for v in versions] == [1, 2]
    assert [v["source_type"] for v in versions] == [
        "github",
        "zip",
    ]


def test_version_retrieval_returns_correct_version(version_setup):

    client = version_setup["client"]
    project = version_setup["project"]

    first_response = client.post(
        f"/github/{project.id}/import",
        json={
            "repository_url": "https://github.com/example/repository",
        },
    )

    first_version_id = first_response.json()["id"]

    update_project_source(client, project.id, "zip")

    client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "repository.zip",
                create_zip(),
                "application/zip",
            )
        },
    )

    response = client.get(
        f"/projects/{project.id}/versions/{first_version_id}"
    )

    assert response.status_code == 200
    assert response.json()["version_number"] == 1
    assert response.json()["source_type"] == "github"