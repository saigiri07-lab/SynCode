
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models import (
    DocumentationReview,
    DocumentationPublication,
    DocumentationPublicationFile,
    ProjectVersion,
    Project,
    User,
)
from app.security.authentication import get_current_user


router = APIRouter(
    prefix="/github-publication-history",
    tags=["GitHub Publication History"],
)


def serialize_publication_file(publication_file):
    return {
        "id": publication_file.id,
        "file_path": publication_file.file_path,
        "status": publication_file.status,
        "action": publication_file.action,
        "file_sha": publication_file.file_sha,
        "commit_sha": publication_file.commit_sha,
        "commit_url": publication_file.commit_url,
        "error_details": publication_file.error_details,
        "created_at": (
            publication_file.created_at.isoformat()
            if publication_file.created_at
            else None
        ),
    }


def serialize_publication(publication, files):
    return {
        "id": publication.id,
        "review_id": publication.review_id,
        "actor_id": publication.actor_id,
        "repository": publication.repository,
        "branch": publication.branch,
        "status": publication.status,
        "total_files": publication.total_files,
        "successful_files": publication.successful_files,
        "failed_files": publication.failed_files,
        "error_details": publication.error_details,
        "created_at": (
            publication.created_at.isoformat()
            if publication.created_at
            else None
        ),
        "completed_at": (
            publication.completed_at.isoformat()
            if publication.completed_at
            else None
        ),
        "files": [
            serialize_publication_file(file_record)
            for file_record in files
        ],
    }


@router.get("/reviews/{review_id}")
def get_review_publication_history(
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

    publications = (
        db.query(DocumentationPublication)
        .filter(
            DocumentationPublication.review_id == review.id
        )
        .order_by(
            DocumentationPublication.created_at.desc(),
            DocumentationPublication.id.desc(),
        )
        .all()
    )

    publication_history = []

    for publication in publications:
        files = (
            db.query(DocumentationPublicationFile)
            .filter(
                DocumentationPublicationFile.publication_id
                == publication.id
            )
            .order_by(DocumentationPublicationFile.id.asc())
            .all()
        )

        publication_history.append(
            serialize_publication(publication, files)
        )

    return {
        "review_id": review.id,
        "total_publications": len(publication_history),
        "publications": publication_history,
    }
