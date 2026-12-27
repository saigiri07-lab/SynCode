
import shutil
import uuid
import zipfile

from pathlib import Path
from urllib.parse import urlparse

import requests


BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / "storage" / "projects"


def download_github_repository(repository_url: str, project_id: int):
    parsed_url = urlparse(repository_url)

    if (
        parsed_url.scheme != "https"
        or parsed_url.netloc.lower() != "github.com"
    ):
        raise ValueError(
            "Only HTTPS GitHub repository URLs are supported"
        )

    parts = parsed_url.path.strip("/").split("/")

    if len(parts) != 2:
        raise ValueError("Invalid GitHub repository URL")

    owner, repository = parts
    repository = repository.removesuffix(".git")

    if not owner or not repository:
        raise ValueError("Invalid GitHub repository URL")

    api_url = (
        f"https://api.github.com/repos/{owner}/{repository}"
    )

    response = requests.get(api_url, timeout=20)

    if response.status_code == 404:
        raise ValueError(
            "GitHub repository not found or not public"
        )

    response.raise_for_status()

    repository_data = response.json()
    default_branch = repository_data["default_branch"]

    if not isinstance(default_branch, str) or not default_branch:
        raise ValueError("GitHub returned invalid default branch metadata")

    archive_url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repository}/zipball/{default_branch}"
    )

    archive_response = requests.get(
        archive_url,
        timeout=60,
        stream=True,
    )

    upload_id = str(uuid.uuid4())

    project_dir = STORAGE_DIR / str(project_id)
    upload_dir = project_dir / upload_id
    temp_dir = project_dir / f"{upload_id}_temp"
    archive_path = temp_dir / "repository.zip"

    try:
        archive_response.raise_for_status()

        temp_dir.mkdir(parents=True, exist_ok=False)

        total_size = 0

        with archive_path.open("wb") as destination:
            for chunk in archive_response.iter_content(
                chunk_size=1024 * 1024
            ):
                if not chunk:
                    continue

                total_size += len(chunk)

                if total_size > 50 * 1024 * 1024:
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

            if len(entries) > 5000:
                raise ValueError(
                    "Repository contains too many files"
                )

            total_extracted_size = sum(
                entry.file_size for entry in entries
            )

            if total_extracted_size > 200 * 1024 * 1024:
                raise ValueError(
                    "Repository exceeds extraction size limit"
                )

            for entry in entries:
                path = Path(entry.filename)

                if path.is_absolute() or ".." in path.parts:
                    raise ValueError(
                        "Unsafe path found in repository"
                    )

                unix_mode = entry.external_attr >> 16

                if (unix_mode & 0o170000) == 0o120000:
                    raise ValueError(
                        "Symbolic links are not allowed"
                    )

            upload_dir.mkdir(
                parents=True,
                exist_ok=False,
            )

            for entry in entries:
                parts = Path(entry.filename).parts

                if len(parts) < 2:
                    continue

                relative_path = Path(*parts[1:])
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
                        shutil.copyfileobj(source, destination)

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
        archive_response.close()
