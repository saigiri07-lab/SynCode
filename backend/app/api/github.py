
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models import Project, ProjectVersion, User
from app.schemas import ProjectVersionResponse
from app.security.authentication import get_current_user
from app.ingestion.github import download_github_repository


router = APIRouter(
    prefix="/github",
    tags=["GitHub Ingestion"]
)


class GitHubRepositoryRequest(BaseModel):
    repository_url: HttpUrl


@router.post(
    "/{project_id}/import",
    response_model=ProjectVersionResponse,
    status_code=status.HTTP_201_CREATED
)
def import_github_repository(
    project_id: int,
    repository_data: GitHubRepositoryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    if project.source_type != "github":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This project is not configured for GitHub ingestion"
        )

    try:
        result = download_github_repository(
            repository_url=str(repository_data.repository_url),
            project_id=project_id
        )

        latest_version = db.query(ProjectVersion).filter(
            ProjectVersion.project_id == project_id
        ).order_by(
            ProjectVersion.version_number.desc()
        ).first()

        next_version = (
            latest_version.version_number + 1
            if latest_version else 1
        )

        new_version = ProjectVersion(
            project_id=project_id,
            version_number=next_version,
            upload_id=result["upload_id"],
            source_type="github",
            storage_path=result["storage_path"]
        )

        project.repository_url = str(repository_data.repository_url)

        db.add(new_version)
        db.commit()
        db.refresh(new_version)

        return new_version

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to import GitHub repository"
        )
