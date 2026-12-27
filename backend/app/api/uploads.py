
import shutil
import uuid
import zipfile

from pathlib import Path, PurePosixPath

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models import Project, ProjectVersion, User
from app.schemas import ProjectVersionResponse
from app.security.authentication import get_current_user


router = APIRouter(
    prefix="/uploads",
    tags=["Repository Uploads"],
)

BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / "storage" / "projects"

MAX_UPLOAD_SIZE = 50 * 1024 * 1024
MAX_EXTRACTED_SIZE = 200 * 1024 * 1024
MAX_FILES = 5000
CHUNK_SIZE = 1024 * 1024


def _validate_zip_entry(entry: zipfile.ZipInfo) -> PurePosixPath:
    normalized_name = entry.filename.replace("\\", "/")

    if (
        not normalized_name
        or "\x00" in normalized_name
        or normalized_name.startswith("/")
        or normalized_name.startswith("//")
        or ":" in normalized_name
    ):
        raise HTTPException(
            status_code=400,
            detail="ZIP archive contains an unsafe file path",
        )

    zip_path = PurePosixPath(normalized_name)

    if (
        zip_path.is_absolute()
        or any(part in ("", ".", "..") for part in zip_path.parts)
    ):
        raise HTTPException(
            status_code=400,
            detail="ZIP archive contains an unsafe file path",
        )

    unix_mode = entry.external_attr >> 16
    file_type = unix_mode & 0o170000

    if file_type not in (0, 0o100000, 0o040000):
        raise HTTPException(
            status_code=400,
            detail="ZIP archive contains an unsupported file type",
        )

    if entry.is_dir() and file_type == 0o100000:
        raise HTTPException(
            status_code=400,
            detail="ZIP archive contains an invalid directory entry",
        )

    if entry.flag_bits & 0x1:
        raise HTTPException(
            status_code=400,
            detail="Encrypted ZIP entries are not supported",
        )

    return zip_path


def _validate_archive_entries(entries):
    if len(entries) > MAX_FILES:
        raise HTTPException(
            status_code=413,
            detail="ZIP archive contains too many files",
        )

    total_declared_size = 0
    seen_paths = {}
    file_paths = set()

    for entry in entries:
        zip_path = _validate_zip_entry(entry)
        normalized_path = "/".join(zip_path.parts).casefold()

        if normalized_path in seen_paths:
            raise HTTPException(
                status_code=400,
                detail="ZIP archive contains duplicate file paths",
            )

        seen_paths[normalized_path] = entry.is_dir()

        if not entry.is_dir():
            file_paths.add(normalized_path)

        total_declared_size += entry.file_size

        if total_declared_size > MAX_EXTRACTED_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Extracted files exceed the 200 MB limit",
            )

    for normalized_path in seen_paths:
        parts = normalized_path.split("/")

        for index in range(1, len(parts)):
            parent = "/".join(parts[:index])

            if parent in file_paths:
                raise HTTPException(
                    status_code=400,
                    detail="ZIP archive contains conflicting file paths",
                )

    return total_declared_size


def _extract_archive(archive, entries, upload_dir):
    total_extracted_size = 0

    for entry in entries:
        zip_path = _validate_zip_entry(entry)
        target_path = upload_dir.joinpath(*zip_path.parts)

        if entry.is_dir():
            target_path.mkdir(
                parents=True,
                exist_ok=True,
            )
            continue

        target_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with archive.open(entry, "r") as source:
            with target_path.open("xb") as destination:
                while True:
                    chunk = source.read(CHUNK_SIZE)

                    if not chunk:
                        break

                    total_extracted_size += len(chunk)

                    if total_extracted_size > MAX_EXTRACTED_SIZE:
                        raise HTTPException(
                            status_code=413,
                            detail=(
                                "Extracted files exceed the 200 MB limit"
                            ),
                        )

                    destination.write(chunk)

    return total_extracted_size


@router.post(
    "/{project_id}/zip",
    response_model=ProjectVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_zip(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
            status_code=404,
            detail="Project not found",
        )

    if project.source_type != "zip":
        raise HTTPException(
            status_code=400,
            detail="This project is not configured for ZIP uploads",
        )

    if (
        not file.filename
        or not file.filename.lower().endswith(".zip")
    ):
        raise HTTPException(
            status_code=400,
            detail="Only ZIP files are allowed",
        )

    upload_id = str(uuid.uuid4())

    project_dir = STORAGE_DIR / str(project_id)
    upload_dir = project_dir / upload_id

    temp_dir = project_dir / f"{upload_id}_temp"
    archive_path = temp_dir / "upload.zip"

    try:
        temp_dir.mkdir(
            parents=True,
            exist_ok=False,
        )

        total_upload_size = 0

        with archive_path.open("xb") as destination:
            while True:
                chunk = file.file.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_upload_size += len(chunk)

                if total_upload_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="ZIP file exceeds the 50 MB upload limit",
                    )

                destination.write(chunk)

        if not zipfile.is_zipfile(archive_path):
            raise HTTPException(
                status_code=400,
                detail="Invalid ZIP archive",
            )

        with zipfile.ZipFile(archive_path, "r") as archive:
            entries = archive.infolist()

            _validate_archive_entries(entries)

            upload_dir.mkdir(
                parents=True,
                exist_ok=False,
            )

            _extract_archive(
                archive=archive,
                entries=entries,
                upload_dir=upload_dir,
            )

        latest_version = (
            db.query(ProjectVersion)
            .filter(ProjectVersion.project_id == project_id)
            .order_by(
                ProjectVersion.version_number.desc(),
                ProjectVersion.id.desc(),
            )
            .first()
        )

        next_version = (
            latest_version.version_number + 1
            if latest_version
            else 1
        )

        new_version = ProjectVersion(
            project_id=project_id,
            version_number=next_version,
            upload_id=upload_id,
            source_type="zip",
            storage_path=str(upload_dir),
        )

        db.add(new_version)
        db.commit()
        db.refresh(new_version)

        return new_version

    except HTTPException:
        db.rollback()
        shutil.rmtree(temp_dir, ignore_errors=True)
        shutil.rmtree(upload_dir, ignore_errors=True)
        raise

    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError) as error:
        db.rollback()
        shutil.rmtree(temp_dir, ignore_errors=True)
        shutil.rmtree(upload_dir, ignore_errors=True)

        raise HTTPException(
            status_code=400,
            detail="ZIP archive is corrupted or cannot be extracted",
        ) from error

    except SQLAlchemyError as error:
        db.rollback()
        shutil.rmtree(temp_dir, ignore_errors=True)
        shutil.rmtree(upload_dir, ignore_errors=True)

        raise HTTPException(
            status_code=500,
            detail="Could not save uploaded project version",
        ) from error

    except Exception:
        db.rollback()
        shutil.rmtree(temp_dir, ignore_errors=True)
        shutil.rmtree(upload_dir, ignore_errors=True)

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during ZIP upload",
        )

    finally:
        file.file.close()
