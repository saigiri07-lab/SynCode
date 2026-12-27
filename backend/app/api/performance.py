from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models import Project, User
from app.security.authentication import get_current_user

from app.services.performance_history_comparison import (
    get_project_performance_history,
)

from app.services.performance_regression_tracker import (
    track_project_performance_regressions,
)


router = APIRouter(
    prefix="/performance",
    tags=["Performance History"],
)


def get_owned_project(
    project_id: int,
    db: Session,
    current_user: User,
):
    project = (
        db.query(Project)
        .filter(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
        .first()
    )

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return project


@router.get("/projects/{project_id}/history")
def get_performance_history(
    project_id: int,
    regression_threshold_percent: float = 10.0,
    improvement_threshold_percent: float = 10.0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_project(
        project_id=project_id,
        db=db,
        current_user=current_user,
    )

    try:
        return get_project_performance_history(
            db=db,
            project_id=project_id,
            regression_threshold_percent=(
                regression_threshold_percent
            ),
            improvement_threshold_percent=(
                improvement_threshold_percent
            ),
        )

    except ValueError as error:
        if str(error) == "No project versions found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(error),
            ) from error

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.get("/projects/{project_id}/regressions")
def get_performance_regressions(
    project_id: int,
    regression_threshold_percent: float = 10.0,
    improvement_threshold_percent: float = 10.0,
    medium_threshold_percent: float = 20.0,
    high_threshold_percent: float = 30.0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_project(
        project_id=project_id,
        db=db,
        current_user=current_user,
    )

    try:
        return track_project_performance_regressions(
            db=db,
            project_id=project_id,
            regression_threshold_percent=(
                regression_threshold_percent
            ),
            improvement_threshold_percent=(
                improvement_threshold_percent
            ),
            medium_threshold_percent=(
                medium_threshold_percent
            ),
            high_threshold_percent=(
                high_threshold_percent
            ),
        )

    except ValueError as error:
        if str(error) == "No project versions found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(error),
            ) from error

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error