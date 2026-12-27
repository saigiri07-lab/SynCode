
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


def successful_publish_result(file_path, action="created"):
    normalized_path = f"docs/syncode/{file_path}"

    return {
        "file_path": normalized_path,
        "action": action,
        "file_sha": f"sha-{file_path}",
        "commit_sha": f"commit-{file_path}",
        "commit_url": (
            f"https://github.com/test-owner/test-repo/commit/{file_path}"
        ),
    }


def test_repeated_publication_attempts_create_separate_history(
    publishing_setup,
    monkeypatch,
):
    db = publishing_setup["db"]
    client = publishing_setup["client"]
    review = publishing_setup["review"]

    mock_github_access(monkeypatch)

    call_count = {"value": 0}

    def publish_file(**kwargs):
        call_count["value"] += 1

        action = "created" if call_count["value"] == 1 else "updated"

        return successful_publish_result(
            kwargs["file_path"],
            action,
        )

    monkeypatch.setattr(
        publishing_api,
        "publish_documentation_file",
        publish_file,
    )

    first_response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    second_response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["publication_status"] == "published"
    assert second_data["publication_status"] == "published"

    assert first_data["publication_id"] != second_data["publication_id"]

    publications = (
        db.query(DocumentationPublication)
        .filter(DocumentationPublication.review_id == review.id)
        .order_by(DocumentationPublication.id.asc())
        .all()
    )

    assert len(publications) == 2
    assert publications[0].id == first_data["publication_id"]
    assert publications[1].id == second_data["publication_id"]

    assert publications[0].status == "published"
    assert publications[1].status == "published"


def test_failed_file_can_be_published_successfully_on_retry(
    publishing_setup,
    monkeypatch,
):
    db = publishing_setup["db"]
    client = publishing_setup["client"]
    review = publishing_setup["review"]

    second_suggestion = DocumentationSuggestion(
        review_id=review.id,
        documentation_file="API.md",
        existing_content="Old API documentation",
        proposed_content="Updated API documentation",
        related_code_component="api",
        reason="API documentation needs updating.",
        code_evidence="def api(): pass",
        consequence_if_not_updated="API usage may be unclear.",
        status="approved",
    )

    db.add(second_suggestion)
    db.commit()

    mock_github_access(monkeypatch)

    api_attempts = {"value": 0}

    def publish_file(**kwargs):
        file_path = kwargs["file_path"]

        if file_path == "API.md":
            api_attempts["value"] += 1

            if api_attempts["value"] == 1:
                raise RuntimeError("Temporary GitHub publication failure")

        action = "created" if file_path == "README.md" else "updated"

        return successful_publish_result(file_path, action)

    monkeypatch.setattr(
        publishing_api,
        "publish_documentation_file",
        publish_file,
    )

    first_response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert first_response.status_code == 200

    first_data = first_response.json()

    assert first_data["publication_status"] == "partially_published"
    assert first_data["successful_files"] == 1
    assert first_data["failed_files"] == 1

    first_publication_id = first_data["publication_id"]

    first_history = (
        db.query(DocumentationPublication)
        .filter(DocumentationPublication.id == first_publication_id)
        .first()
    )

    assert first_history is not None
    assert first_history.status == "partially_published"

    first_api_file = (
        db.query(DocumentationPublicationFile)
        .filter(
            DocumentationPublicationFile.publication_id == first_publication_id,
            DocumentationPublicationFile.file_path == "docs/syncode/API.md",
        )
        .first()
    )

    assert first_api_file is not None
    assert first_api_file.status == "failed"
    assert "Temporary GitHub publication failure" in first_api_file.error_details

    second_response = client.post(
        f"/github-publishing/reviews/{review.id}/publish"
    )

    assert second_response.status_code == 200

    second_data = second_response.json()

    assert second_data["publication_status"] == "published"
    assert second_data["successful_files"] == 2
    assert second_data["failed_files"] == 0

    second_publication_id = second_data["publication_id"]

    assert second_publication_id != first_publication_id

    second_history = (
        db.query(DocumentationPublication)
        .filter(DocumentationPublication.id == second_publication_id)
        .first()
    )

    assert second_history is not None
    assert second_history.status == "published"

    second_api_file = (
        db.query(DocumentationPublicationFile)
        .filter(
            DocumentationPublicationFile.publication_id == second_publication_id,
            DocumentationPublicationFile.file_path == "docs/syncode/API.md",
        )
        .first()
    )

    assert second_api_file is not None
    assert second_api_file.status == "success"
    assert second_api_file.action == "updated"

    all_publications = (
        db.query(DocumentationPublication)
        .filter(DocumentationPublication.review_id == review.id)
        .all()
    )

    assert len(all_publications) == 2
