
import pytest

import app.security.github_installation as github_installation


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        if isinstance(self.data, Exception):
            raise self.data

        return self.data


def valid_installation(installation_id=12345):
    return {
        "id": installation_id,
        "account": {
            "id": 9876,
            "login": "test-owner",
            "type": "Organization",
        },
        "repository_selection": "all",
    }


def valid_token_response():
    return {
        "token": "test-installation-token",
        "expires_at": "2026-12-25T12:00:00Z",
        "permissions": {
            "contents": "write",
        },
        "repositories": [
            {
                "id": 100,
                "full_name": "test-owner/test-repo",
            }
        ],
    }


def valid_repository():
    return {
        "full_name": "test-owner/test-repo",
        "default_branch": "main",
        "private": True,
    }


def mock_github_headers(monkeypatch):
    monkeypatch.setattr(
        github_installation,
        "get_github_app_headers",
        lambda: {
            "Authorization": "Bearer test-app-jwt",
            "Accept": "application/vnd.github+json",
        },
    )


def test_installation_details_returns_validated_identity(monkeypatch):
    mock_github_headers(monkeypatch)

    monkeypatch.setattr(
        github_installation.httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(
            valid_installation()
        ),
    )

    result = github_installation.get_installation_details(12345)

    assert result == {
        "installation_id": 12345,
        "account_id": 9876,
        "account_login": "test-owner",
        "account_type": "Organization",
        "repository_selection": "all",
    }


def test_installation_details_rejects_mismatched_installation_id(
    monkeypatch,
):
    mock_github_headers(monkeypatch)

    monkeypatch.setattr(
        github_installation.httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(
            valid_installation(99999)
        ),
    )

    with pytest.raises(RuntimeError, match="unexpected installation ID"):
        github_installation.get_installation_details(12345)


@pytest.mark.parametrize(
    "installation_id",
    [0, -1, True, False, "12345", None],
)
def test_installation_details_rejects_invalid_ids(installation_id):
    with pytest.raises(ValueError, match="Invalid GitHub installation ID"):
        github_installation.get_installation_details(installation_id)


def test_installation_details_rejects_non_object_json(monkeypatch):
    mock_github_headers(monkeypatch)

    monkeypatch.setattr(
        github_installation.httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(["unexpected"]),
    )

    with pytest.raises(RuntimeError, match="invalid response format"):
        github_installation.get_installation_details(12345)


def test_installation_details_rejects_invalid_json(monkeypatch):
    mock_github_headers(monkeypatch)

    monkeypatch.setattr(
        github_installation.httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(ValueError("invalid JSON")),
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        github_installation.get_installation_details(12345)


def test_access_token_returns_validated_response(monkeypatch):
    mock_github_headers(monkeypatch)

    monkeypatch.setattr(
        github_installation.httpx,
        "post",
        lambda *args, **kwargs: FakeResponse(
            valid_token_response()
        ),
    )

    result = github_installation.generate_installation_access_token(
        12345
    )

    assert result["token"] == "test-installation-token"
    assert result["permissions"]["contents"] == "write"
    assert result["repositories"][0]["full_name"] == (
        "test-owner/test-repo"
    )


@pytest.mark.parametrize(
    "invalid_response",
    [
        {},
        {"token": "", "expires_at": "2026-12-25T12:00:00Z"},
        {"token": "token", "expires_at": "not-a-date"},
        {
            "token": "token",
            "expires_at": "2026-12-25T12:00:00",
        },
        {
            "token": "token",
            "expires_at": "2026-12-25T12:00:00Z",
            "permissions": [],
        },
        {
            "token": "token",
            "expires_at": "2026-12-25T12:00:00Z",
            "repositories": {},
        },
        {
            "token": "token",
            "expires_at": "2026-12-25T12:00:00Z",
            "repositories": [{"id": 1}],
        },
    ],
)
def test_access_token_rejects_incomplete_or_invalid_response(
    monkeypatch,
    invalid_response,
):
    mock_github_headers(monkeypatch)

    monkeypatch.setattr(
        github_installation.httpx,
        "post",
        lambda *args, **kwargs: FakeResponse(invalid_response),
    )

    with pytest.raises(RuntimeError):
        github_installation.generate_installation_access_token(12345)


def test_repository_verification_returns_validated_details(monkeypatch):
    monkeypatch.setattr(
        github_installation.httpx,
        "get",
        lambda *args, **kwargs: FakeResponse(valid_repository()),
    )

    result = github_installation.verify_installation_repository_access(
        access_token="test-token",
        owner="test-owner",
        repository="test-repo",
    )

    assert result == {
        "full_name": "test-owner/test-repo",
        "default_branch": "main",
        "private": True,
    }


def test_repository_verification_rejects_wrong_repository(monkeypatch):
    monkeypatch.setattr(
        github_installation.httpx,
        "get",
        lambda *args, **kwargs: FakeResponse({
            "full_name": "another-owner/another-repo",
            "default_branch": "main",
            "private": True,
        }),
    )

    with pytest.raises(RuntimeError, match="unexpected repository identity"):
        github_installation.verify_installation_repository_access(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
        )


@pytest.mark.parametrize(
    "owner, repository",
    [
        ("", "test-repo"),
        ("test-owner", ""),
        ("owner/other", "test-repo"),
        ("test-owner", "../other"),
        ("test-owner", "repo/name"),
    ],
)
def test_repository_verification_rejects_invalid_names(
    owner,
    repository,
):
    with pytest.raises(ValueError):
        github_installation.verify_installation_repository_access(
            access_token="test-token",
            owner=owner,
            repository=repository,
        )


def test_repository_verification_rejects_missing_metadata(monkeypatch):
    monkeypatch.setattr(
        github_installation.httpx,
        "get",
        lambda *args, **kwargs: FakeResponse({
            "full_name": "test-owner/test-repo",
            "default_branch": None,
            "private": True,
        }),
    )

    with pytest.raises(RuntimeError, match="default branch"):
        github_installation.verify_installation_repository_access(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
        )

