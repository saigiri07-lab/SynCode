
from datetime import datetime, timezone

from app.models import (
    DocumentationPublication,
    DocumentationPublicationFile,
)

from test_github_publishing import publishing_setup


def test_empty_publication_history(publishing_setup):
    client = publishing_setup["client"]
    review = publishing_setup["review"]

    response = client.get(
        f"/github-publication-history/reviews/{review.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["review_id"] == review.id
    assert data["total_publications"] == 0
    assert data["publications"] == []


def test_publication_history_includes_file_details(publishing_setup):
    db = publishing_setup["db"]
    client = publishing_setup["client"]
    review = publishing_setup["review"]
    user = publishing_setup["user1"]

    publication = DocumentationPublication(
        review_id=review.id,
        actor_id=user.id,
        repository="test-owner/test-repo",
        branch="main",
        status="partially_published",
        total_files=2,
        successful_files=1,
        failed_files=1,
        error_details="One file could not be published.",
    )

    db.add(publication)
    db.commit()
    db.refresh(publication)

    successful_file = DocumentationPublicationFile(
        publication_id=publication.id,
        file_path="docs/syncode/README.md",
        status="success",
        action="created",
        file_sha="file-sha-123",
        commit_sha="commit-sha-123",
        commit_url="https://github.com/test-owner/test-repo/commit/123",
    )

    failed_file = DocumentationPublicationFile(
        publication_id=publication.id,
        file_path="docs/syncode/API.md",
        status="failed",
        error_details="GitHub rejected the file.",
    )

    db.add_all([successful_file, failed_file])
    db.commit()

    response = client.get(
        f"/github-publication-history/reviews/{review.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["review_id"] == review.id
    assert data["total_publications"] == 1

    result = data["publications"][0]

    assert result["id"] == publication.id
    assert result["repository"] == "test-owner/test-repo"
    assert result["branch"] == "main"
    assert result["status"] == "partially_published"
    assert result["total_files"] == 2
    assert result["successful_files"] == 1
    assert result["failed_files"] == 1
    assert len(result["files"]) == 2

    first_file = result["files"][0]
    second_file = result["files"][1]

    assert first_file["file_path"] == "docs/syncode/README.md"
    assert first_file["status"] == "success"
    assert first_file["action"] == "created"
    assert first_file["file_sha"] == "file-sha-123"
    assert first_file["commit_sha"] == "commit-sha-123"
    assert first_file["commit_url"].endswith("/commit/123")

    assert second_file["file_path"] == "docs/syncode/API.md"
    assert second_file["status"] == "failed"
    assert second_file["error_details"] == "GitHub rejected the file."


def test_publication_history_is_newest_first(publishing_setup):
    db = publishing_setup["db"]
    client = publishing_setup["client"]
    review = publishing_setup["review"]
    user = publishing_setup["user1"]

    older_publication = DocumentationPublication(
        review_id=review.id,
        actor_id=user.id,
        repository="test-owner/test-repo",
        branch="main",
        status="published",
        total_files=1,
        successful_files=1,
        failed_files=0,
        created_at=datetime(2026, 12, 20, tzinfo=timezone.utc),
    )

    newer_publication = DocumentationPublication(
        review_id=review.id,
        actor_id=user.id,
        repository="test-owner/test-repo",
        branch="main",
        status="partially_published",
        total_files=2,
        successful_files=1,
        failed_files=1,
        created_at=datetime(2026, 12, 25, tzinfo=timezone.utc),
    )

    db.add_all([older_publication, newer_publication])
    db.commit()
    db.refresh(older_publication)
    db.refresh(newer_publication)

    response = client.get(
        f"/github-publication-history/reviews/{review.id}"
    )

    assert response.status_code == 200

    publications = response.json()["publications"]

    assert len(publications) == 2
    assert publications[0]["id"] == newer_publication.id
    assert publications[1]["id"] == older_publication.id


def test_prevent_access_to_another_users_publication_history(
    publishing_setup,
):
    client = publishing_setup["client"]
    review = publishing_setup["review"]

    publishing_setup["current_user"]["user"] = (
        publishing_setup["user2"]
    )

    response = client.get(
        f"/github-publication-history/reviews/{review.id}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Documentation review not found"


def test_publication_history_for_nonexistent_review(publishing_setup):
    client = publishing_setup["client"]

    response = client.get(
        "/github-publication-history/reviews/999999"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Documentation review not found"
