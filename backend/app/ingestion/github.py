
import re
import shutil
import uuid
import zipfile

from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

import requests


BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / "storage" / "projects"

MAX_ARCHIVE_SIZE = 50 * 1024 * 1024
MAX_EXTRACTED_SIZE = 200 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 5000

OWNER_PATTERN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
REPOSITORY_PATTERN = re.compile(
    r"^[A-Za-z0-9._-]+$"
)


def _validate_repository_url(repository_url: str):
    if not isinstance(repository_url, str) or not repository_url:
        raise ValueError("Invalid GitHub repository URL")

    parsed_url = urlparse(repository_url)

    if (
        parsed_url.scheme.lower() != "https"
        or parsed_url.netloc.lower() != "github.com"
        or parsed_url.query
        or parsed_url.fragment
        or parsed_url.username is not None
        or parsed_url.password is not None
        or parsed_url.port is not None
        or "%" in parsed_url.path
    ):
        raise ValueError(
            "Only valid HTTPS GitHub repository URLs are supported"
        )

    parts = parsed_url.path.strip("/").split("/")

    if len(parts) != 2:
        raise ValueError("Invalid GitHub repository URL")

    owner, repository = parts
    repository = repository.removesuffix(".git")

    if (
        not OWNER_PATTERN.fullmatch(owner)
        or not REPOSITORY_PATTERN.fullmatch(repository)
        or repository in {".", ".."}
        or repository.startswith(".")
        or repository.endswith(".")
    ):
        raise ValueError("Invalid GitHub repository URL")

    return owner, repository


def _validate_default_branch(repository_data):
    if not isinstance(repository_data, dict):
        raise ValueError(
            "GitHub returned invalid repository metadata"
        )

    default_branch = repository_data.get("default_branch")

    if (
        not isinstance(default_branch, str)
        or not default_branch
        or len(default_branch) > 255
        or default_branch.startswith("/")
        or default_branch.endswith("/")
        or default_branch.endswith(".")
        or "//" in default_branch
        or ".." in default_branch
        or "@{" in default_branch
        or any(
            character in default_branch
            for character in (" ", "~", "^", ":", "?", "*", "[", "\\")
        )
        or any(ord(character) < 32 or ord(character) == 127
               for character in default_branch)
        or any(
            segment.startswith(".") or segment.endswith(".lock")
            for segment in default_branch.split("/")
        )
    ):
        raise ValueError(
            "GitHub returned invalid default branch metadata"
        )

    return default_branch


def _validate_archive_entry(entry):
    filename = entry.filename

    if not isinstance(filename, str) or not filename:
        raise ValueError("Unsafe path found in repository")

    # ZIP entries should use forward slashes. Normalize backslashes
    # before checking so Windows-style traversal cannot bypass checks.
    normalized = filename.replace("\\", "/")
    path = PurePosixPath(normalized)

    if (
        path.is_absolute()
        or normalized.startswith("/")
        or ".." in path.parts
        or any(part in {"", ".", ".."} for part in path.parts)
        or (path.parts and ":" in path.parts[0])
    ):
        raise ValueError("Unsafe path found in repository")

    unix_mode = entry.external_attr >> 16

    if (unix_mode & 0o170000) == 0o120000:
        raise ValueError("Symbolic links are not allowed")

    return path


def download_github_repository(repository_url: str, project_id: int):
    owner, repository = _validate_repository_url(repository_url)

    api_url = (
        f"https://api.github.com/repos/{owner}/{repository}"
    )

    metadata_response = None
    archive_response = None

    upload_id = str(uuid.uuid4())

    project_dir = STORAGE_DIR / str(project_id)
    upload_dir = project_dir / upload_id
    temp_dir = project_dir / f"{upload_id}_temp"
    archive_path = temp_dir / "repository.zip"

    try:
        metadata_response = requests.get(
            api_url,
            timeout=20,
        )

        if metadata_response.status_code == 404:
            raise ValueError(
                "GitHub repository not found or not public"
            )

        metadata_response.raise_for_status()

        try:
            repository_data = metadata_response.json()
        except (ValueError, requests.exceptions.JSONDecodeError) as exc:
            raise ValueError(
                "GitHub returned invalid repository metadata"
            ) from exc

        default_branch = _validate_default_branch(repository_data)

        archive_url = (
            f"https://api.github.com/repos/"
            f"{owner}/{repository}/zipball/{default_branch}"
        )

        archive_response = requests.get(
            archive_url,
            timeout=60,
            stream=True,
        )

        archive_response.raise_for_status()

        temp_dir.mkdir(
            parents=True,
            exist_ok=False,
        )

        total_size = 0

        with archive_path.open("wb") as destination:
            for chunk in archive_response.iter_content(
                chunk_size=1024 * 1024
            ):
                if not chunk:
                    continue

                total_size += len(chunk)

                if total_size > MAX_ARCHIVE_SIZE:
                    raise ValueError(
                        "Repository archive exceeds 50 MB"
                    )

                destination.write(chunk)

        if not zipfile.is_zipfile(archive_path):
            raise ValueError(
                "GitHub returned an invalid ZIP archive"
            )

        with zipfile.ZipFile(archive_path, "r") as archive:
            entries = archive.infolist()

            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise ValueError(
                    "Repository contains too many files"
                )

            total_extracted_size = sum(
                entry.file_size for entry in entries
            )

            if total_extracted_size > MAX_EXTRACTED_SIZE:
                raise ValueError(
                    "Repository exceeds extraction size limit"
                )

            validated_entries = [
                (entry, _validate_archive_entry(entry))
                for entry in entries
            ]

            upload_dir.mkdir(
                parents=True,
                exist_ok=False,
            )

            for entry, path in validated_entries:
                if len(path.parts) < 2:
                    continue

                relative_path = Path(*path.parts[1:])
                target_path = upload_dir / relative_path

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

                with archive.open(entry) as source:
                    with target_path.open("wb") as destination:
                        shutil.copyfileobj(
                            source,
                            destination,
                        )

        return {
            "upload_id": upload_id,
            "repository": f"{owner}/{repository}",
            "branch": default_branch,
            "storage_path": str(upload_dir),
        }

    except Exception:
        shutil.rmtree(upload_dir, ignore_errors=True)
        raise

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

        if archive_response is not None:
            archive_response.close()

        if metadata_response is not None:
            metadata_response.close()
