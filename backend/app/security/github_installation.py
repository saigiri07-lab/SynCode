
import re
from datetime import datetime
from urllib.parse import quote

import httpx

from app.security.github_app import generate_github_app_jwt


GITHUB_API_URL = "https://api.github.com"
GITHUB_API_VERSION = "2026-03-10"

GITHUB_OWNER_PATTERN = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9_-]{0,37}[A-Za-z0-9_])?$"
)

GITHUB_REPOSITORY_PATTERN = re.compile(
    r"^[A-Za-z0-9_.-]{1,100}$"
)


def _response_json_object(response: httpx.Response) -> dict:
    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "GitHub returned invalid JSON"
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError(
            "GitHub returned an invalid response format"
        )

    return data


def _validate_installation_id(installation_id: int) -> None:
    if (
        not isinstance(installation_id, int)
        or isinstance(installation_id, bool)
        or installation_id <= 0
    ):
        raise ValueError("Invalid GitHub installation ID")


def _validate_account_details(
    installation: dict,
    requested_installation_id: int,
) -> dict:
    returned_installation_id = installation.get("id")

    if (
        not isinstance(returned_installation_id, int)
        or isinstance(returned_installation_id, bool)
        or returned_installation_id != requested_installation_id
    ):
        raise RuntimeError(
            "GitHub returned an unexpected installation ID"
        )

    account = installation.get("account")

    if not isinstance(account, dict):
        raise RuntimeError(
            "GitHub returned invalid installation account details"
        )

    account_id = account.get("id")
    account_login = account.get("login")
    account_type = account.get("type")
    repository_selection = installation.get("repository_selection")

    if (
        not isinstance(account_id, int)
        or isinstance(account_id, bool)
        or account_id <= 0
    ):
        raise RuntimeError(
            "GitHub returned an invalid account ID"
        )

    if (
        not isinstance(account_login, str)
        or not account_login.strip()
    ):
        raise RuntimeError(
            "GitHub returned an invalid account login"
        )

    if account_type not in {"User", "Organization"}:
        raise RuntimeError(
            "GitHub returned an invalid account type"
        )

    if repository_selection not in {"all", "selected"}:
        raise RuntimeError(
            "GitHub returned an invalid repository selection"
        )

    return {
        "installation_id": returned_installation_id,
        "account_id": account_id,
        "account_login": account_login,
        "account_type": account_type,
        "repository_selection": repository_selection,
    }


def get_github_app_headers() -> dict:
    app_jwt = generate_github_app_jwt()

    if not isinstance(app_jwt, str) or not app_jwt.strip():
        raise RuntimeError(
            "Unable to generate a valid GitHub App JWT"
        )

    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {app_jwt}",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
        "User-Agent": "SynCode",
    }


def get_installation_details(
    installation_id: int,
) -> dict:
    _validate_installation_id(installation_id)

    url = (
        f"{GITHUB_API_URL}/app/installations/"
        f"{installation_id}"
    )

    try:
        response = httpx.get(
            url,
            headers=get_github_app_headers(),
            timeout=20.0,
        )

        response.raise_for_status()

        installation = _response_json_object(response)

        return _validate_account_details(
            installation,
            installation_id,
        )

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            "GitHub rejected the installation verification request "
            f"(HTTP {exc.response.status_code})"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Unable to communicate with GitHub"
        ) from exc


def _validate_token_response(token_data: dict) -> dict:
    token = token_data.get("token")
    expires_at = token_data.get("expires_at")
    permissions = token_data.get("permissions", {})
    repositories = token_data.get("repositories", [])

    if not isinstance(token, str) or not token.strip():
        raise RuntimeError(
            "GitHub returned an invalid installation access token"
        )

    if not isinstance(expires_at, str) or not expires_at.strip():
        raise RuntimeError(
            "GitHub returned an invalid token expiry"
        )

    try:
        parsed_expiry = datetime.fromisoformat(
            expires_at.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise RuntimeError(
            "GitHub returned an invalid token expiry"
        ) from exc

    if parsed_expiry.tzinfo is None:
        raise RuntimeError(
            "GitHub returned a token expiry without timezone information"
        )

    if not isinstance(permissions, dict):
        raise RuntimeError(
            "GitHub returned invalid installation permissions"
        )

    if any(
        not isinstance(key, str) or not isinstance(value, str)
        for key, value in permissions.items()
    ):
        raise RuntimeError(
            "GitHub returned invalid installation permissions"
        )

    if not isinstance(repositories, list):
        raise RuntimeError(
            "GitHub returned invalid installation repositories"
        )

    for repository in repositories:
        if (
            not isinstance(repository, dict)
            or not isinstance(repository.get("id"), int)
            or isinstance(repository.get("id"), bool)
            or not isinstance(repository.get("full_name"), str)
            or not repository["full_name"].strip()
        ):
            raise RuntimeError(
                "GitHub returned invalid installation repository details"
            )

    return {
        "token": token,
        "expires_at": expires_at,
        "permissions": permissions,
        "repositories": repositories,
    }


def generate_installation_access_token(
    installation_id: int,
) -> dict:
    _validate_installation_id(installation_id)

    url = (
        f"{GITHUB_API_URL}/app/installations/"
        f"{installation_id}/access_tokens"
    )

    try:
        response = httpx.post(
            url,
            headers=get_github_app_headers(),
            timeout=20.0,
        )

        response.raise_for_status()

        token_data = _response_json_object(response)

        return _validate_token_response(token_data)

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            "GitHub rejected the installation token request "
            f"(HTTP {exc.response.status_code})"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Unable to communicate with GitHub"
        ) from exc


def verify_installation_repository_access(
    access_token: str,
    owner: str,
    repository: str,
) -> dict:
    if (
        not isinstance(access_token, str)
        or not access_token.strip()
    ):
        raise ValueError("Invalid GitHub access token")

    if (
        not isinstance(owner, str)
        or not GITHUB_OWNER_PATTERN.fullmatch(owner)
    ):
        raise ValueError("Invalid GitHub repository owner")

    if (
        not isinstance(repository, str)
        or not GITHUB_REPOSITORY_PATTERN.fullmatch(repository)
        or repository in {".", ".."}
    ):
        raise ValueError("Invalid GitHub repository name")

    encoded_owner = quote(owner, safe="")
    encoded_repository = quote(repository, safe="")

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{encoded_owner}/{encoded_repository}"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {access_token}",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
        "User-Agent": "SynCode",
    }

    try:
        response = httpx.get(
            url,
            headers=headers,
            timeout=20.0,
        )

        response.raise_for_status()

        repository_data = _response_json_object(response)

        full_name = repository_data.get("full_name")
        default_branch = repository_data.get("default_branch")
        private = repository_data.get("private")

        expected_full_name = f"{owner}/{repository}"

        if (
            not isinstance(full_name, str)
            or full_name.casefold() != expected_full_name.casefold()
        ):
            raise RuntimeError(
                "GitHub returned an unexpected repository identity"
            )

        if (
            not isinstance(default_branch, str)
            or not default_branch.strip()
        ):
            raise RuntimeError(
                "GitHub returned an invalid repository default branch"
            )

        if not isinstance(private, bool):
            raise RuntimeError(
                "GitHub returned invalid repository visibility details"
            )

        return {
            "full_name": full_name,
            "default_branch": default_branch,
            "private": private,
        }

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            "GitHub repository access verification failed "
            f"(HTTP {exc.response.status_code})"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Unable to verify GitHub repository access"
        ) from exc
