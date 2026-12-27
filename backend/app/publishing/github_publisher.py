
import base64
import re
from urllib.parse import quote

import httpx


GITHUB_API_URL = "https://api.github.com"
GITHUB_API_VERSION = "2026-03-10"

PUBLISH_DIRECTORY = "docs/syncode"
REQUEST_TIMEOUT = 30.0
MAX_BRANCH_NAME_LENGTH = 255

OWNER_PATTERN = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$"
)

REPOSITORY_PATTERN = re.compile(
    r"^[A-Za-z0-9._-]{1,100}$"
)


def validate_branch_name(branch: str) -> bool:
    """
    Validate a Git branch name against Git ref-name restrictions.
    """

    if not isinstance(branch, str) or not branch:
        return False

    if (
        len(branch) > MAX_BRANCH_NAME_LENGTH
        or branch == "@"
        or branch.startswith("/")
        or branch.endswith("/")
        or branch.endswith(".")
        or "//" in branch
        or ".." in branch
        or "@{" in branch
        or any(
            character in branch
            for character in " ~^:?*[\\"
        )
        or any(
            ord(character) < 32 or ord(character) == 127
            for character in branch
        )
    ):
        return False

    parts = branch.split("/")

    if any(
        not part
        or part.startswith(".")
        or part.endswith(".lock")
        for part in parts
    ):
        return False

    return True


def validate_documentation_path(file_path: str) -> str:
    """
    Normalize and validate a documentation path.

    All published files are placed under docs/syncode.
    Only Markdown files are allowed.
    """

    if not isinstance(file_path, str) or not file_path.strip():
        raise ValueError("Invalid documentation file path")

    normalized_path = file_path.replace("\\", "/")

    if (
        normalized_path.startswith("/")
        or "\x00" in normalized_path
        or ":" in normalized_path
        or any(
            ord(character) < 32 or ord(character) == 127
            for character in normalized_path
        )
    ):
        raise ValueError("Unsafe documentation file path")

    path_parts = normalized_path.split("/")

    if any(
        part in {"", ".", ".."}
        for part in path_parts
    ):
        raise ValueError("Unsafe documentation file path")

    publish_prefix = PUBLISH_DIRECTORY + "/"

    if normalized_path.startswith(publish_prefix):
        relative_path = normalized_path
        remaining_parts = path_parts[len(PUBLISH_DIRECTORY.split("/")):]

    else:
        relative_path = f"{PUBLISH_DIRECTORY}/{normalized_path}"
        remaining_parts = path_parts

    if not remaining_parts:
        raise ValueError("Invalid documentation file path")

    if not relative_path.lower().endswith(".md"):
        raise ValueError(
            "Only Markdown documentation files can be published"
        )

    return relative_path


def _validate_repository_details(
    owner: str,
    repository: str,
) -> None:
    """
    Validate GitHub owner and repository names.
    """

    if (
        not isinstance(owner, str)
        or not OWNER_PATTERN.fullmatch(owner)
    ):
        raise ValueError("Invalid repository owner")

    if (
        not isinstance(repository, str)
        or not REPOSITORY_PATTERN.fullmatch(repository)
        or repository in {".", ".."}
    ):
        raise ValueError("Invalid repository name")


def _response_json(response: httpx.Response, operation: str) -> dict:
    """
    Decode and validate a GitHub JSON response.
    """

    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(
            f"GitHub returned an invalid response while {operation}"
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError(
            f"GitHub returned an unexpected response while {operation}"
        )

    return data


def publish_documentation_file(
    access_token: str,
    owner: str,
    repository: str,
    file_path: str,
    content: str,
    branch: str | None = None,
) -> dict:
    """
    Create or update a Markdown documentation file in a GitHub repository.

    Existing files are updated using their current SHA.
    New files are created without a SHA.
    """

    if (
        not isinstance(access_token, str)
        or not access_token.strip()
    ):
        raise ValueError("Invalid GitHub access token")

    access_token = access_token.strip()

    _validate_repository_details(owner, repository)

    if not isinstance(content, str):
        raise ValueError("Documentation content must be a string")

    if branch is not None and not validate_branch_name(branch):
        raise ValueError("Invalid branch name")

    relative_path = validate_documentation_path(file_path)

    encoded_owner = quote(owner, safe="")
    encoded_repository = quote(repository, safe="")
    encoded_path = quote(relative_path, safe="/")

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{encoded_owner}/{encoded_repository}/contents/"
        f"{encoded_path}"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {access_token}",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
        "User-Agent": "SynCode",
    }

    try:
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:

            # Check whether the documentation file already exists.
            existing_response = client.get(
                url,
                headers=headers,
                params={"ref": branch} if branch else None,
            )

            existing_sha = None

            if existing_response.status_code == 200:
                existing_data = _response_json(
                    existing_response,
                    "checking the existing documentation file",
                )

                existing_sha = existing_data.get("sha")

                if (
                    not isinstance(existing_sha, str)
                    or not existing_sha.strip()
                ):
                    raise RuntimeError(
                        "GitHub returned an invalid existing file SHA"
                    )

            elif existing_response.status_code != 404:
                raise RuntimeError(
                    "Unable to check the existing GitHub documentation "
                    f"file (HTTP {existing_response.status_code})"
                )

            # Encode documentation content as Base64.
            encoded_content = base64.b64encode(
                content.encode("utf-8")
            ).decode("ascii")

            payload = {
                "message": (
                    f"SynCode: Update {relative_path}"
                    if existing_sha
                    else f"SynCode: Add {relative_path}"
                ),
                "content": encoded_content,
            }

            # GitHub requires the current SHA when updating an existing file.
            if existing_sha:
                payload["sha"] = existing_sha

            if branch:
                payload["branch"] = branch

            response = client.put(
                url,
                headers=headers,
                json=payload,
            )

            response.raise_for_status()

            result = _response_json(
                response,
                "publishing the documentation file",
            )

            commit = result.get("commit")
            file_data = result.get("content")

            if not isinstance(commit, dict):
                raise RuntimeError(
                    "GitHub returned an invalid publication commit"
                )

            if not isinstance(file_data, dict):
                raise RuntimeError(
                    "GitHub returned invalid published file information"
                )

            commit_sha = commit.get("sha")
            file_sha = file_data.get("sha")
            commit_url = commit.get("html_url")

            if (
                not isinstance(commit_sha, str)
                or not commit_sha.strip()
            ):
                raise RuntimeError(
                    "GitHub did not return a valid commit SHA"
                )

            if (
                not isinstance(file_sha, str)
                or not file_sha.strip()
            ):
                raise RuntimeError(
                    "GitHub did not return a valid published file SHA"
                )

            if commit_url is not None and not isinstance(commit_url, str):
                raise RuntimeError(
                    "GitHub returned an invalid commit URL"
                )

            return {
                "file_path": relative_path,
                "action": "updated" if existing_sha else "created",
                "file_sha": file_sha,
                "commit_sha": commit_sha,
                "commit_url": commit_url,
            }

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            "GitHub rejected the documentation publishing request "
            f"(HTTP {exc.response.status_code})"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Unable to communicate with GitHub"
        ) from exc
