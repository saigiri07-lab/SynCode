
import os
import tempfile
import traceback

from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models import (
    Project,
    ProjectVersion,
    DocumentationReview,
    DocumentationSuggestion,
    User,
)
from app.security.authentication import get_current_user
from app.services.documentation_history import record_suggestion_event


router = APIRouter(
    prefix="/documentation",
    tags=["Documentation Publishing"],
)


def get_owned_suggestion(suggestion_id, db, current_user):
    return (
        db.query(DocumentationSuggestion)
        .join(
            DocumentationReview,
            DocumentationSuggestion.review_id == DocumentationReview.id,
        )
        .join(
            ProjectVersion,
            DocumentationReview.project_version_id == ProjectVersion.id,
        )
        .join(
            Project,
            ProjectVersion.project_id == Project.id,
        )
        .filter(
            DocumentationSuggestion.id == suggestion_id,
            Project.owner_id == current_user.id,
        )
        .first()
    )


def _normalize_newlines(value):
    return value.replace("\r\n", "\n").replace("\r", "\n")


def _write_atomically(target: Path, content: str, suffix: str):
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=suffix,
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, target)
        temporary_path = None

    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


@router.post("/suggestions/{suggestion_id}/save-documentation")
def save_approved_documentation(
    suggestion_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suggestion = get_owned_suggestion(
        suggestion_id,
        db,
        current_user,
    )

    if suggestion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Documentation suggestion not found.",
        )

    if suggestion.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Approve this suggestion before saving documentation.",
        )

    review = suggestion.review
    version = review.project_version if review else None

    if version is None or not version.storage_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project repository storage path is unavailable.",
        )

    repository = Path(version.storage_path).resolve()

    if not repository.exists() or not repository.is_dir():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored project repository could not be found.",
        )

    documentation_file = suggestion.documentation_file

    if not isinstance(documentation_file, str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid documentation file path.",
        )

    if not documentation_file.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Documentation file path cannot be empty.",
        )

    relative_path = Path(documentation_file)

    if (
        relative_path.is_absolute()
        or relative_path.drive
        or not relative_path.parts
        or ".." in relative_path.parts
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid documentation file path.",
        )

    target = (repository / relative_path).resolve()

    try:
        target.relative_to(repository)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Documentation path is outside the project repository.",
        )

    if not target.exists() or not target.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The target documentation file does not exist.",
        )

    existing_content = suggestion.existing_content
    proposed_content = suggestion.proposed_content

    if not isinstance(existing_content, str) or not existing_content.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "This suggestion has no exact existing documentation "
                "block to replace. It cannot be safely published."
            ),
        )

    if not isinstance(proposed_content, str) or not proposed_content.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Proposed documentation is empty.",
        )

    try:
        # newline="" prevents Python from silently normalizing
        # the repository file's original line endings.
        with target.open(
            "r",
            encoding="utf-8",
            newline="",
        ) as source_file:
            previous_content = source_file.read()

        # Compare normalized text so CRLF and LF differences
        # do not cause an otherwise exact anchor to fail.
        normalized_file = _normalize_newlines(previous_content)
        normalized_anchor = _normalize_newlines(existing_content)
        normalized_replacement = _normalize_newlines(proposed_content)

        occurrences = normalized_file.count(normalized_anchor)

        if occurrences == 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The original documentation block no longer matches "
                    "the repository file. Generate or review the suggestion "
                    "again before publishing."
                ),
            )

        if occurrences != 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The documentation block occurs more than once. "
                    "Publishing was stopped because the target section "
                    "cannot be identified unambiguously."
                ),
            )

        # Preserve the file's predominant newline convention.
        newline = "\r\n" if "\r\n" in previous_content else "\n"

        updated_normalized = normalized_file.replace(
            normalized_anchor,
            normalized_replacement,
            1,
        )

        updated_content = (
            updated_normalized.replace("\n", newline)
            if newline == "\r\n"
            else updated_normalized
        )

        if updated_content == normalized_file:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The proposed documentation does not change the file.",
            )

        timestamp = datetime.now(timezone.utc).strftime(
            "%Y%m%dT%H%M%S%fZ"
        )

        backup_path = target.with_name(
            f"{target.name}.syncode.{timestamp}.bak"
        )

        # Preserve the exact original file before changing it.
        with backup_path.open(
            "x",
            encoding="utf-8",
            newline="",
        ) as backup_file:
            backup_file.write(previous_content)
            backup_file.flush()
            os.fsync(backup_file.fileno())

        # Replace the repository file atomically.
        _write_atomically(
            target,
            updated_content,
            ".tmp",
        )

        try:
            record_suggestion_event(
                db=db,
                suggestion_id=suggestion.id,
                event_type="documentation_saved",
                actor_id=current_user.id,
                previous_content=previous_content,
                new_content=updated_content,
                details=(
                    "Approved documentation section was replaced in "
                    f"{relative_path.as_posix()}. "
                    f"Backup: {backup_path.name}."
                ),
            )

            db.commit()

        except Exception:
            db.rollback()

            # Restore the original file if history persistence fails.
            _write_atomically(
                target,
                previous_content,
                ".restore",
            )

            raise

        return {
            "message": "Documentation section saved successfully.",
            "suggestion_id": suggestion.id,
            "documentation_file": relative_path.as_posix(),
            "backup_file": backup_path.name,
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save documentation to the project repository.",
        )
