
from pathlib import Path
import os
import shutil
import stat

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models import Project, ProjectVersion, User
from app.schemas import (
    ProjectCreate,
    ProjectResponse,
    ProjectVersionResponse
)
from app.security.authentication import get_current_user


router = APIRouter(
    prefix="/projects",
    tags=["Projects"]
)

# Keep this consistent with the storage location in uploads.py.
BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / "storage" / "projects"


def _handle_readonly_error(function, path, exc_info):
    """
    Make a read-only file or directory writable, then retry
    the failed filesystem operation.
    """
    error = exc_info[1]

    if not isinstance(error, PermissionError):
        raise error

    os.chmod(path, stat.S_IWRITE)
    function(path)


def _remove_storage_directory(directory: Path):
    """
    Remove a storage directory, including read-only files
    and directories on Windows.
    """
    if directory.exists():
        shutil.rmtree(
            directory,
            onerror=_handle_readonly_error
        )


def _is_inside_storage_root(path: Path) -> bool:
    """
    Ensure a resolved path is inside STORAGE_DIR and is not
    STORAGE_DIR itself.
    """
    storage_root = STORAGE_DIR.resolve()
    resolved_path = path.resolve()

    if resolved_path == storage_root:
        return False

    try:
        resolved_path.relative_to(storage_root)
        return True
    except ValueError:
        return False


def _remove_empty_project_directory(project_id: int) -> bool:
    """
    Remove the project's parent storage directory only when
    it is empty. Never remove STORAGE_DIR itself.
    """
    storage_root = STORAGE_DIR.resolve()
    project_directory = (STORAGE_DIR / str(project_id)).resolve()

    try:
        project_directory.relative_to(storage_root)
    except ValueError:
        return False

    if project_directory == storage_root:
        return False

    if not project_directory.is_dir():
        return False

    try:
        project_directory.rmdir()
        return True
    except OSError:
        # Keep the directory if it still contains files or folders.
        return False


# CREATE PROJECT
@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED
)
def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if (
        project_data.source_type == "github"
        and not project_data.repository_url
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub projects require a repository URL"
        )

    if (
        project_data.source_type == "zip"
        and project_data.repository_url
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ZIP projects should not have a repository URL"
        )

    new_project = Project(
        name=project_data.name,
        description=project_data.description,
        source_type=project_data.source_type,
        repository_url=(
            str(project_data.repository_url)
            if project_data.repository_url
            else None
        ),
        owner_id=current_user.id
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    return new_project


# GET ALL PROJECTS
@router.get(
    "/",
    response_model=list[ProjectResponse]
)
def get_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Project).filter(
        Project.owner_id == current_user.id
    ).all()


# GET ONE PROJECT
@router.get(
    "/{project_id}",
    response_model=ProjectResponse
)
def get_project(
    project_id: int,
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

    return project


# LIST PROJECT VERSIONS
@router.get(
    "/{project_id}/versions",
    response_model=list[ProjectVersionResponse]
)
def get_project_versions(
    project_id: int,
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

    versions = db.query(ProjectVersion).filter(
        ProjectVersion.project_id == project_id
    ).order_by(
        ProjectVersion.version_number.asc()
    ).all()

    return versions


# GET ONE PROJECT VERSION
@router.get(
    "/{project_id}/versions/{version_id}",
    response_model=ProjectVersionResponse
)
def get_project_version(
    project_id: int,
    version_id: int,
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

    version = db.query(ProjectVersion).filter(
        ProjectVersion.id == version_id,
        ProjectVersion.project_id == project_id
    ).first()

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project version not found"
        )

    return version


# DELETE ONE PROJECT VERSION
@router.delete(
    "/{project_id}/versions/{version_id}",
    status_code=status.HTTP_200_OK
)
def delete_project_version(
    project_id: int,
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify that the project belongs to the logged-in user.
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.owner_id == current_user.id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Verify that the version belongs to this project.
    version = db.query(ProjectVersion).filter(
        ProjectVersion.id == version_id,
        ProjectVersion.project_id == project_id
    ).first()

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project version not found"
        )

    storage_path = version.storage_path

    # Check whether another version references the same directory.
    shared_storage = False

    if storage_path:
        shared_storage = db.query(ProjectVersion).filter(
            ProjectVersion.storage_path == storage_path,
            ProjectVersion.id != version_id
        ).first() is not None

    # Delete the database record first.
    db.delete(version)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete project version from database"
        )

    # Remove files only after the database transaction succeeds.
    cleanup_status = "not_required"

    if storage_path and not shared_storage:
        try:
            version_storage = Path(storage_path).resolve()

            if not _is_inside_storage_root(version_storage):
                cleanup_status = "skipped_unsafe_path"
            else:
                _remove_storage_directory(version_storage)

                # Delete the corresponding temporary directory.
                temp_storage = Path(
                    str(version_storage) + "_temp"
                )

                if _is_inside_storage_root(temp_storage):
                    _remove_storage_directory(temp_storage)

                cleanup_status = "completed"

        except Exception as error:
            cleanup_status = (
                f"failed: {type(error).__name__}: {error}"
            )

    elif shared_storage:
        cleanup_status = "skipped_shared_storage"

    return {
        "message": "Project version deleted successfully",
        "storage_cleanup": cleanup_status
    }


# UPDATE PROJECT
@router.put(
    "/{project_id}",
    response_model=ProjectResponse
)
def update_project(
    project_id: int,
    project_data: ProjectCreate,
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

    if (
        project_data.source_type == "github"
        and not project_data.repository_url
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub projects require a repository URL"
        )

    if (
        project_data.source_type == "zip"
        and project_data.repository_url
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ZIP projects should not have a repository URL"
        )

    project.name = project_data.name
    project.description = project_data.description
    project.source_type = project_data.source_type
    project.repository_url = (
        str(project_data.repository_url)
        if project_data.repository_url
        else None
    )

    db.commit()
    db.refresh(project)

    return project


# DELETE PROJECT
@router.delete(
    "/{project_id}",
    status_code=status.HTTP_200_OK
)
def delete_project(
    project_id: int,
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

    # Capture version storage paths before deleting database records.
    versions = db.query(ProjectVersion).filter(
        ProjectVersion.project_id == project_id
    ).all()

    storage_paths = {
        version.storage_path
        for version in versions
        if version.storage_path
    }

    # Identify paths that are also referenced by versions
    # belonging to other projects. Those must not be deleted.
    shared_paths = set()

    for storage_path in storage_paths:
        external_reference = db.query(ProjectVersion).filter(
            ProjectVersion.storage_path == storage_path,
            ProjectVersion.project_id != project_id
        ).first()

        if external_reference is not None:
            shared_paths.add(storage_path)

    # Use a bulk delete so SQLAlchemy does not try to set
    # non-nullable foreign keys to NULL. Database ON DELETE
    # CASCADE constraints handle the dependent records.
    try:
        db.query(Project).filter(
            Project.id == project_id,
            Project.owner_id == current_user.id
        ).delete(synchronize_session=False)

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete project from database"
        )

    # The database deletion has succeeded. Now clean up storage.
    cleanup_errors = []
    cleaned_directories = 0

    for storage_path in storage_paths:
        if storage_path in shared_paths:
            continue

        try:
            version_storage = Path(storage_path).resolve()

            if not _is_inside_storage_root(version_storage):
                cleanup_errors.append(
                    f"Skipped unsafe storage path: {storage_path}"
                )
                continue

            _remove_storage_directory(version_storage)
            cleaned_directories += 1

            # Remove the temporary extraction directory too.
            temp_storage = Path(
                str(version_storage) + "_temp"
            )

            if _is_inside_storage_root(temp_storage):
                _remove_storage_directory(temp_storage)

        except Exception as error:
            cleanup_errors.append(
                f"{storage_path}: {type(error).__name__}: {error}"
            )

    # Remove the project-specific parent directory only if empty.
    project_directory_removed = False

    try:
        project_directory_removed = (
            _remove_empty_project_directory(project_id)
        )
    except Exception as error:
        cleanup_errors.append(
            "Project directory cleanup: "
            f"{type(error).__name__}: {error}"
        )

    return {
        "message": "Project deleted successfully",
        "storage_cleanup": (
            "completed" if not cleanup_errors else "partial"
        ),
        "cleaned_directories": cleaned_directories,
        "shared_directories_preserved": len(shared_paths),
        "project_directory_removed": project_directory_removed,
        "cleanup_errors": cleanup_errors
    }
