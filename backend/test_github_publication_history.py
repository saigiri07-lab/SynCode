
import pytest

from app.models import (
    DocumentationPublication,
    DocumentationPublicationFile,
    DocumentationSuggestion,
)

import app.api.github_publish as publishing_api

from test_github_publishing import (
    publishing_setup,
    mock_github_access,
)


def get_publication(db):
    return (
        db.query(DocumentationPublication)
        .order_by(DocumentationPublication.id.desc())
        .first()
    )


def test_successful_publication_history(
    publishing_setup,
    monkeypatch,
):
    mock_github_access(monkeypatch)

    monkeypatch.setattr(
        publishing_api,
        "publish_documentation_file",
        lambda **kwargs: {
            "file_path": "docs/syncode/README.md",
            "action": "created",
            "file_sha": "file-sha-123",
            "commit_sha": "commit-sha-123",
            "commit_url": "https://github.com/test-owner/test-repo/commit/123",
        },
    )

    client = publishing_setup["client"]
    db = publishing_setup["db"]
    review = publishing_setup["review"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["publication_id"] is not None
    assert data["publication_status"] == "published"

    publication = get_publication(db)

    assert publication is not None
    assert publication.id == data["publication_id"]
    assert publication.review_id == review.id
    assert publication.actor_id == publishing_setup["user1"].id
    assert publication.repository == "test-owner/test-repo"
    assert publication.branch == "main"
    assert publication.status == "published"
    assert publication.total_files == 1
    assert publication.successful_files == 1
    assert publication.failed_files == 0
    assert publication.completed_at is not None

    files = (
        db.query(DocumentationPublicationFile)
        .filter(
            DocumentationPublicationFile.publication_id
            == publication.id
        )
        .all()
    )

    assert len(files) == 1
    assert files[0].file_path == "docs/syncode/README.md"
    assert files[0].status == "success"
    assert files[0].action == "created"
    assert files[0].file_sha == "file-sha-123"
    assert files[0].commit_sha == "commit-sha-123"
    assert files[0].commit_url.endswith("/123")


def test_failed_publication_history(
    publishing_setup,
    monkeypatch,
):
    mock_github_access(monkeypatch)

    def fail_publication(**kwargs):
        raise RuntimeError("GitHub rejected the file")

    monkeypatch.setattr(
        publishing_api,
        "publish_documentation_file",
        fail_publication,
    )

    client = publishing_setup["client"]
    db = publishing_setup["db"]
    review = publishing_setup["review"]

    response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["publication_status"] == "failed"
    assert data["successful_files"] == 0
    assert data["failed_files"] == 1

    publication = get_publication(db)

    assert publication is not None
    assert publication.status == "failed"
    assert publication.total_files == 1
    assert publication.successful_files == 0
    assert publication.failed_files == 1
    assert publication.completed_at is not None

    file_record = (
        db.query(DocumentationPublicationFile)
        .filter(
            DocumentationPublicationFile.publication_id
            == publication.id
        )
        .one()
    )

    assert file_record.status == "failed"
    assert "GitHub rejected the file" in file_record.error_details


def test_partial_publication_history(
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
                "file_sha": "success-sha",
                "commit_sha": "success-commit",
            }

        raise RuntimeError("GitHub rejected API documentation")

    monkeypatch.setattr(
        publishing_api,
        "publish_documentation_file",
        publish_file,
    )

    response = publishing_setup["client"].post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["publication_status"] == "partially_published"
    assert data["successful_files"] == 1
    assert data["failed_files"] == 1

    publication = get_publication(db)

    assert publication is not None
    assert publication.status == "partially_published"
    assert publication.total_files == 2
    assert publication.successful_files == 1
    assert publication.failed_files == 1
    assert publication.completed_at is not None

    files = (
        db.query(DocumentationPublicationFile)
        .filter(
            DocumentationPublicationFile.publication_id
            == publication.id
        )
        .order_by(DocumentationPublicationFile.id)
        .all()
    )

    assert len(files) == 2
    assert files[0].status == "success"
    assert files[0].file_sha == "success-sha"
    assert files[1].status == "failed"
    assert "GitHub rejected API documentation" in files[1].error_details
