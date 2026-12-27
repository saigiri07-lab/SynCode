
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models import (
    Project,
    ProjectVersion,
    DocumentationReview,
    DocumentationPublication,
    DocumentationPublicationFile,
    GitHubConnection,
    User,
)
from app.security.authentication import get_current_user
from app.security.github_installation import (
    generate_installation_access_token,
    verify_installation_repository_access,
)
from app.services.documentation_export import (
    get_approved_documentation,
)
from app.publishing.github_publisher import (
    publish_documentation_file,
    validate_branch_name,
    validate_documentation_path,
)


router = APIRouter(
    prefix="/github-publishing",
    tags=["GitHub Publishing"],
)


GITHUB_OWNER_PATTERN = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9_-]{0,37}[A-Za-z0-9_])?$"
)

GITHUB_REPOSITORY_PATTERN = re.compile(
    r"^[A-Za-z0-9_.-]{1,100}$"
)

VALID_PUBLISH_ACTIONS = {"created", "updated"}


def parse_github_repository_url(repository_url: str) -> tuple[str, str]:
    if not isinstance(repository_url, str) or not repository_url.strip():
        raise ValueError("Invalid GitHub repository URL")

    try:
        parsed_url = urlparse(repository_url.strip())
        hostname = parsed_url.hostname
        port = parsed_url.port
    except ValueError:
        raise ValueError("Invalid GitHub repository URL")

    if (
        parsed_url.scheme.lower() != "https"
        or hostname is None
        or hostname.lower() != "github.com"
        or port is not None
        or parsed_url.username is not None
        or parsed_url.password is not None
        or parsed_url.query
        or parsed_url.fragment
        or parsed_url.params
    ):
        raise ValueError("Invalid GitHub repository URL")

    path = parsed_url.path

    if not path.startswith("/"):
        raise ValueError("Invalid GitHub repository URL")

    path = path[1:]

    if path.endswith("/"):
        path = path[:-1]

    path_parts = path.split("/")

    if len(path_parts) != 2 or any(not part for part in path_parts):
        raise ValueError("Invalid GitHub repository URL")

    owner, repository = path_parts

    if repository.endswith(".git"):
        repository = repository[:-4]

    if (
        not GITHUB_OWNER_PATTERN.fullmatch(owner)
        or not GITHUB_REPOSITORY_PATTERN.fullmatch(repository)
        or repository in {".", ".."}
    ):
        raise ValueError("Invalid GitHub repository URL")

    return owner, repository


def _validate_approved_documentation(documents):
    if not isinstance(documents, list) or not documents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No approved documentation is available for publishing",
        )

    validated_documents = []
    normalized_paths = set()

    for document in documents:
        if not isinstance(document, dict):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid approved documentation data",
            )

        documentation_file = document.get("documentation_file")
        content = document.get("content")

        if not isinstance(documentation_file, str):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid documentation file path",
            )

        if not isinstance(content, str):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid documentation content",
            )

        try:
            normalized_path = validate_documentation_path(
                documentation_file
            )
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid documentation file path",
            )

        if not normalized_path:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid documentation file path",
            )

        path_key = normalized_path.casefold()

        if path_key in normalized_paths:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Duplicate documentation file paths found",
            )

        normalized_paths.add(path_key)

        validated_documents.append({
            "documentation_file": documentation_file,
            "normalized_path": normalized_path,
            "content": content,
        })

    return validated_documents


def _validate_publisher_result(result, expected_path):
    if not isinstance(result, dict):
        raise ValueError("GitHub publisher returned an invalid response")

    returned_path = result.get("file_path")
    action = result.get("action")

    if returned_path != expected_path:
        raise ValueError("GitHub publisher returned an unexpected file path")

    if action not in VALID_PUBLISH_ACTIONS:
        raise ValueError("GitHub publisher returned an invalid publish action")

    validated_result = {
        "file_path": returned_path,
        "action": action,
    }

    for optional_field in (
        "file_sha",
        "commit_sha",
        "commit_url",
    ):
        value = result.get(optional_field)

        if value is not None:
            if not isinstance(value, str):
                raise ValueError(
                    "GitHub publisher returned invalid result metadata"
                )

            validated_result[optional_field] = value

    return validated_result


def _commit_publication_state(db):
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save GitHub publication history",
        )


@router.post("/reviews/{review_id}/publish")
def publish_approved_documentation(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    review = (
        db.query(DocumentationReview)
        .join(
            ProjectVersion,
            DocumentationReview.project_version_id == ProjectVersion.id,
        )
        .join(
            Project,
            ProjectVersion.project_id == Project.id,
        )
        .filter(
            DocumentationReview.id == review_id,
            Project.owner_id == current_user.id,
        )
        .first()
    )

    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Documentation review not found",
        )

    project = review.project_version.project

    if project.source_type != "github":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Documentation can only be published to GitHub projects",
        )

    if not project.repository_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub repository URL is not available",
        )

    try:
        owner, repository = parse_github_repository_url(
            project.repository_url
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    connection = (
        db.query(GitHubConnection)
        .filter(
            GitHubConnection.user_id == current_user.id,
            GitHubConnection.account_login.ilike(owner),
        )
        .first()
    )

    if connection is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "No connected GitHub installation found "
                "for this repository owner"
            ),
        )

    approved_documentation = get_approved_documentation(
        db=db,
        review_id=review.id,
    )

    validated_documents = _validate_approved_documentation(
        approved_documentation
    )

    try:
        token_data = generate_installation_access_token(
            installation_id=connection.installation_id,
        )
    except (RuntimeError, ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to obtain GitHub installation access",
        )

    if not isinstance(token_data, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="GitHub returned an invalid installation access response",
        )

    access_token = token_data.get("token")

    if not isinstance(access_token, str) or not access_token.strip():
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="GitHub returned an invalid installation access token",
        )

    permissions = token_data.get("permissions")

    if not isinstance(permissions, dict):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "GitHub installation does not have "
                "Contents write permission"
            ),
        )

    if permissions.get("contents") != "write":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "GitHub installation does not have "
                "Contents write permission"
            ),
        )

    try:
        repository_data = verify_installation_repository_access(
            access_token=access_token,
            owner=owner,
            repository=repository,
        )
    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="GitHub installation cannot access the target repository",
        )

    if not isinstance(repository_data, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="GitHub returned invalid repository information",
        )

    returned_full_name = repository_data.get("full_name")

    if returned_full_name is not None:
        expected_full_name = f"{owner}/{repository}"

        if (
            not isinstance(returned_full_name, str)
            or returned_full_name.casefold() != expected_full_name.casefold()
        ):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="GitHub returned information for an unexpected repository",
            )

    default_branch = repository_data.get("default_branch")

    if (
        not isinstance(default_branch, str)
        or not validate_branch_name(default_branch)
    ):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="GitHub did not return a valid repository default branch",
        )

    # Create the publication attempt before making any file changes on GitHub.
    publication = DocumentationPublication(
        review_id=review.id,
        actor_id=current_user.id,
        repository=f"{owner}/{repository}",
        branch=default_branch,
        status="in_progress",
        total_files=len(validated_documents),
        successful_files=0,
        failed_files=0,
    )

    db.add(publication)

    try:
        db.flush()

        publication_files = []

        for document in validated_documents:
            publication_file = DocumentationPublicationFile(
                publication_id=publication.id,
                file_path=document["normalized_path"],
                status="pending",
            )

            db.add(publication_file)
            publication_files.append(publication_file)

        db.commit()
        db.refresh(publication)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create GitHub publication history",
        )

    results = []

    for document, publication_file in zip(
        validated_documents,
        publication_files,
    ):
        original_path = document["documentation_file"]
        normalized_path = document["normalized_path"]

        try:
            publisher_result = publish_documentation_file(
                access_token=access_token,
                owner=owner,
                repository=repository,
                file_path=original_path,
                content=document["content"],
                branch=default_branch,
            )

            validated_result = _validate_publisher_result(
                publisher_result,
                normalized_path,
            )

            publication_file.status = "success"
            publication_file.action = validated_result["action"]
            publication_file.file_sha = validated_result.get("file_sha")
            publication_file.commit_sha = validated_result.get("commit_sha")
            publication_file.commit_url = validated_result.get("commit_url")
            publication_file.error_details = None

            results.append({
                **validated_result,
                "status": "success",
            })

        except (RuntimeError, ValueError, TypeError) as error:
            error_message = str(error)

            publication_file.status = "failed"
            publication_file.error_details = error_message

            results.append({
                "file_path": original_path,
                "status": "failed",
                "error": error_message,
            })

        except Exception:
            error_message = "Unexpected error while publishing this file"

            publication_file.status = "failed"
            publication_file.error_details = error_message

            results.append({
                "file_path": original_path,
                "status": "failed",
                "error": error_message,
            })

        # Persist each file result immediately, rather than waiting for
        # the entire publication attempt to finish.
        _commit_publication_state(db)

    successful_files = sum(
        result["status"] == "success"
        for result in results
    )

    failed_files = len(results) - successful_files

    if failed_files == 0:
        publication_status = "published"
    elif successful_files == 0:
        publication_status = "failed"
    else:
        publication_status = "partially_published"

    publication.status = publication_status
    publication.successful_files = successful_files
    publication.failed_files = failed_files
    publication.completed_at = datetime.now(timezone.utc)

    _commit_publication_state(db)

    return {
        "publication_id": publication.id,
        "review_id": review.id,
        "repository": f"{owner}/{repository}",
        "branch": default_branch,
        "publication_status": publication_status,
        "successful_files": successful_files,
        "failed_files": failed_files,
        "results": results,
    }
