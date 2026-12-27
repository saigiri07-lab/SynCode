
import io
import stat
import zipfile

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base, get_db
from app.main import app
from app.models import User, Project, ProjectVersion
from app.security.authentication import get_current_user
from app.api import uploads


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


def create_zip(files):
    buffer = io.BytesIO()

    with zipfile.ZipFile(
        buffer,
        "w",
        zipfile.ZIP_DEFLATED,
    ) as archive:
        for filename, content in files.items():
            archive.writestr(filename, content)

    buffer.seek(0)
    return buffer


def create_special_zip(filename, mode, content="content"):
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        entry = zipfile.ZipInfo(filename)
        entry.create_system = 3
        entry.external_attr = mode << 16
        archive.writestr(entry, content)

    buffer.seek(0)
    return buffer


@pytest.fixture
def uploads_api_setup(tmp_path, monkeypatch):
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="uploaduser1",
        email="uploaduser1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="uploaduser2",
        email="uploaduser2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

    zip_project = Project(
        name="ZIP Project",
        source_type="zip",
        owner_id=user1.id,
    )

    github_project = Project(
        name="GitHub Project",
        source_type="github",
        repository_url="https://github.com/example/repository",
        owner_id=user1.id,
    )

    db.add_all([zip_project, github_project])
    db.commit()

    db.refresh(zip_project)
    db.refresh(github_project)

    current_user = {"user": user1}

    def override_get_db():
        yield db

    def override_get_current_user():
        return current_user["user"]

    monkeypatch.setattr(
        uploads,
        "STORAGE_DIR",
        tmp_path / "projects",
    )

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
        "zip_project": zip_project,
        "github_project": github_project,
        "current_user": current_user,
        "storage_dir": tmp_path / "projects",
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_upload_valid_zip(uploads_api_setup):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_zip({
        "main.py": "print('Hello World')",
        "README.md": "# Test Project",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["project_id"] == project.id
    assert data["version_number"] == 1
    assert data["source_type"] == "zip"

    storage_path = uploads_api_setup["storage_dir"]

    assert (storage_path / str(project.id)).exists()

    extracted_files = list(storage_path.rglob("main.py"))

    assert len(extracted_files) == 1
    assert extracted_files[0].read_text() == "print('Hello World')"


def test_upload_creates_next_version(uploads_api_setup):
    client = uploads_api_setup["client"]
    db = uploads_api_setup["db"]
    project = uploads_api_setup["zip_project"]

    db.add(
        ProjectVersion(
            project_id=project.id,
            version_number=1,
            upload_id="previous-upload",
            source_type="zip",
            storage_path="previous/storage",
        )
    )

    db.commit()

    archive = create_zip({
        "main.py": "print('Version 2')",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 201
    assert response.json()["version_number"] == 2


def test_upload_rejects_non_zip_file(uploads_api_setup):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.txt",
                b"Not a ZIP file",
                "text/plain",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_invalid_zip_archive(uploads_api_setup):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                b"This is not a ZIP archive",
                "application/zip",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_github_project(uploads_api_setup):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["github_project"]

    archive = create_zip({
        "main.py": "print('Hello')",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_another_users_project(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    uploads_api_setup["current_user"]["user"] = (
        uploads_api_setup["user2"]
    )

    archive = create_zip({
        "main.py": "print('Hello')",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 404


def test_upload_rejects_nonexistent_project(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]

    archive = create_zip({
        "main.py": "print('Hello')",
    })

    response = client.post(
        "/uploads/9999/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 404


def test_upload_rejects_unsafe_zip_path(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_zip({
        "../outside.txt": "unsafe content",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400

    assert not (
        uploads_api_setup["storage_dir"].parent
        / "outside.txt"
    ).exists()


def test_upload_rejects_excessive_file_count(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_zip({
        f"file_{i}.txt": "content"
        for i in range(uploads.MAX_FILES + 1)
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 413


def test_upload_rejects_windows_path_traversal(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_zip({
        r"..\..\outside.txt": "unsafe content",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_absolute_path(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_zip({
        "/outside.txt": "unsafe content",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_duplicate_paths(
    uploads_api_setup,
):
    import warnings

    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    buffer = io.BytesIO()

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)

        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("main.py", "first")
            archive.writestr("main.py", "second")

    buffer.seek(0)

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                buffer,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400

def test_upload_rejects_case_insensitive_duplicate_paths(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Main.py", "first")
        archive.writestr("main.py", "second")

    buffer.seek(0)

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                buffer,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_file_directory_conflict(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("source", "this is a file")
        archive.writestr("source/main.py", "print('hello')")

    buffer.seek(0)

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                buffer,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_symbolic_link(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_special_zip(
        "link",
        stat.S_IFLNK | 0o777,
        "outside.txt",
    )

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_special_file_entry(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_special_zip(
        "device",
        stat.S_IFCHR | 0o600,
    )

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400


def test_failed_upload_cleans_temporary_files(
    uploads_api_setup,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_zip({
        "../outside.txt": "unsafe content",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 400

    project_dir = (
        uploads_api_setup["storage_dir"]
        / str(project.id)
    )

    assert not project_dir.exists() or not list(project_dir.iterdir())


def test_upload_rejects_excessive_declared_extraction_size(
    uploads_api_setup,
    monkeypatch,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    monkeypatch.setattr(
        uploads,
        "MAX_EXTRACTED_SIZE",
        5,
    )

    archive = create_zip({
        "large.bin": "123456",
    })

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 413


def test_upload_cleans_extracted_files_when_database_commit_fails(
    uploads_api_setup,
    monkeypatch,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]
    db = uploads_api_setup["db"]

    archive = create_zip({
        "main.py": "print('Hello')",
        "src/app.py": "print('App')",
    })

    def failing_commit():
        raise RuntimeError("Simulated database commit failure")

    monkeypatch.setattr(db, "commit", failing_commit)

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 500

    project_dir = (
        uploads_api_setup["storage_dir"]
        / str(project.id)
    )

    assert not project_dir.exists() or not list(
        project_dir.iterdir()
    )


def test_upload_cleans_partial_extraction_after_failure(
    uploads_api_setup,
    monkeypatch,
):
    client = uploads_api_setup["client"]
    project = uploads_api_setup["zip_project"]

    archive = create_zip({
        "first.py": "print('First')",
        "second.py": "print('Second')",
    })

    original_extract = uploads._extract_archive

    def failing_extract(archive, entries, upload_dir):
        original_extract(
            archive,
            entries[:1],
            upload_dir,
        )
        raise RuntimeError("Simulated extraction failure")

    monkeypatch.setattr(
        uploads,
        "_extract_archive",
        failing_extract,
    )

    response = client.post(
        f"/uploads/{project.id}/zip",
        files={
            "file": (
                "project.zip",
                archive,
                "application/zip",
            )
        },
    )

    assert response.status_code == 500

    project_dir = (
        uploads_api_setup["storage_dir"]
        / str(project.id)
    )

    assert not project_dir.exists() or not list(
        project_dir.iterdir()
    )

    assert uploads_api_setup["db"].query(
        ProjectVersion
    ).filter(
        ProjectVersion.project_id == project.id
    ).count() == 0
