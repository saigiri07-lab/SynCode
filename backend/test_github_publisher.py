
import base64

import httpx
import pytest

from app.publishing.github_publisher import (
    publish_documentation_file,
    validate_branch_name,
    validate_documentation_path,
)


# --------------------------------------------------
# Branch validation
# --------------------------------------------------

@pytest.mark.parametrize(
    "branch",
    [
        "main",
        "feature/docs-update",
        "release/v1.0",
        "feature_documentation",
        "fix-123",
    ],
)
def test_valid_branch_names(branch):
    assert validate_branch_name(branch) is True


@pytest.mark.parametrize(
    "branch",
    [
        "",
        "/main",
        "main/",
        "feature//docs",
        "feature..docs",
        "feature docs",
        "feature~docs",
        "feature^docs",
        "feature:docs",
        "feature?docs",
        "feature*docs",
        "feature[docs",
        "feature\\docs",
        "@",
        ".hidden",
        "feature/.hidden",
        "feature.lock",
        "feature/" + "a" * 256,
    ],
)
def test_invalid_branch_names(branch):
    assert validate_branch_name(branch) is False


# --------------------------------------------------
# Documentation path validation
# --------------------------------------------------

def test_valid_documentation_path():
    assert (
        validate_documentation_path("README.md")
        == "docs/syncode/README.md"
    )


def test_nested_documentation_path():
    assert (
        validate_documentation_path("guides/setup.md")
        == "docs/syncode/guides/setup.md"
    )


def test_already_prefixed_documentation_path():
    assert (
        validate_documentation_path("docs/syncode/README.md")
        == "docs/syncode/README.md"
    )


def test_windows_documentation_path():
    assert (
        validate_documentation_path("guides\\setup.md")
        == "docs/syncode/guides/setup.md"
    )


@pytest.mark.parametrize(
    "file_path",
    [
        "",
        " ",
        "/README.md",
        "../README.md",
        "guides/../README.md",
        "./README.md",
        "guides//setup.md",
        "README.txt",
        "README.md/",
        "docs/syncode",
        "docs/syncode/../README.md",
        "folder/name:stream.md",
        "README\x00.md",
        "README\n.md",
    ],
)
def test_invalid_documentation_paths(file_path):
    with pytest.raises(ValueError):
        validate_documentation_path(file_path)


def test_non_string_documentation_path():
    with pytest.raises(ValueError):
        validate_documentation_path(None)


# --------------------------------------------------
# Mock GitHub HTTP responses
# --------------------------------------------------

class FakeResponse:

    def __init__(self, status_code, data=None):
        self.status_code = status_code
        self.data = data

    def json(self):
        if isinstance(self.data, Exception):
            raise self.data

        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request(
                "PUT",
                "https://api.github.com/test",
            )

            response = httpx.Response(
                self.status_code,
                request=request,
            )

            raise httpx.HTTPStatusError(
                "GitHub API error",
                request=request,
                response=response,
            )


class FakeGitHubClient:

    def __init__(self, get_response, put_response):
        self.get_response = get_response
        self.put_response = put_response

        self.get_calls = []
        self.put_calls = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def get(self, url, **kwargs):
        self.get_calls.append({
            "url": url,
            **kwargs,
        })

        return self.get_response

    def put(self, url, **kwargs):
        self.put_calls.append({
            "url": url,
            **kwargs,
        })

        return self.put_response


def mock_github_client(
    monkeypatch,
    get_response,
    put_response,
):
    fake_client = FakeGitHubClient(
        get_response,
        put_response,
    )

    monkeypatch.setattr(
        "app.publishing.github_publisher.httpx.Client",
        lambda **kwargs: fake_client,
    )

    return fake_client


# --------------------------------------------------
# Publishing success
# --------------------------------------------------

def test_publish_new_documentation_file(monkeypatch):

    client = mock_github_client(
        monkeypatch,
        FakeResponse(404),
        FakeResponse(
            201,
            {
                "content": {
                    "sha": "new-file-sha",
                },
                "commit": {
                    "sha": "new-commit-sha",
                    "html_url": "https://github.com/test-owner/test-repo/commit/new",
                },
            },
        ),
    )

    result = publish_documentation_file(
        access_token="test-token",
        owner="test-owner",
        repository="test-repo",
        file_path="README.md",
        content="# SynCode",
        branch="main",
    )

    assert result["file_path"] == "docs/syncode/README.md"
    assert result["action"] == "created"
    assert result["file_sha"] == "new-file-sha"
    assert result["commit_sha"] == "new-commit-sha"

    payload = client.put_calls[0]["json"]

    assert payload["message"] == (
        "SynCode: Add docs/syncode/README.md"
    )

    assert payload["content"] == base64.b64encode(
        b"# SynCode"
    ).decode("ascii")

    assert payload["branch"] == "main"
    assert "sha" not in payload


def test_update_existing_documentation_file(monkeypatch):

    client = mock_github_client(
        monkeypatch,
        FakeResponse(
            200,
            {
                "sha": "existing-file-sha",
            },
        ),
        FakeResponse(
            200,
            {
                "content": {
                    "sha": "updated-file-sha",
                },
                "commit": {
                    "sha": "updated-commit-sha",
                    "html_url": "https://github.com/test-owner/test-repo/commit/updated",
                },
            },
        ),
    )

    result = publish_documentation_file(
        access_token="test-token",
        owner="test-owner",
        repository="test-repo",
        file_path="README.md",
        content="# Updated SynCode",
        branch="main",
    )

    assert result["action"] == "updated"
    assert result["file_sha"] == "updated-file-sha"

    payload = client.put_calls[0]["json"]

    assert payload["sha"] == "existing-file-sha"

    assert payload["message"] == (
        "SynCode: Update docs/syncode/README.md"
    )


# --------------------------------------------------
# Input validation
# --------------------------------------------------

@pytest.mark.parametrize(
    "kwargs",
    [
        {"access_token": ""},
        {"owner": "invalid owner"},
        {"owner": "-invalid"},
        {"repository": "../repo"},
        {"repository": ""},
        {"branch": "invalid branch"},
        {"file_path": "../README.md"},
    ],
)
def test_invalid_publishing_inputs(kwargs):

    arguments = {
        "access_token": "test-token",
        "owner": "test-owner",
        "repository": "test-repo",
        "file_path": "README.md",
        "content": "# Documentation",
        "branch": "main",
    }

    arguments.update(kwargs)

    with pytest.raises(ValueError):
        publish_documentation_file(**arguments)


def test_non_string_content():

    with pytest.raises(ValueError):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content=None,
        )


# --------------------------------------------------
# GitHub response validation
# --------------------------------------------------

def test_existing_file_response_without_sha(monkeypatch):

    mock_github_client(
        monkeypatch,
        FakeResponse(200, {}),
        FakeResponse(201, {}),
    )

    with pytest.raises(RuntimeError, match="existing file SHA"):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content="# Documentation",
        )


def test_unexpected_existing_file_status(monkeypatch):

    mock_github_client(
        monkeypatch,
        FakeResponse(403),
        FakeResponse(201, {}),
    )

    with pytest.raises(RuntimeError, match="HTTP 403"):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content="# Documentation",
        )


def test_invalid_existing_file_json(monkeypatch):

    mock_github_client(
        monkeypatch,
        FakeResponse(200, ValueError("Invalid JSON")),
        FakeResponse(201, {}),
    )

    with pytest.raises(RuntimeError, match="invalid response"):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content="# Documentation",
        )


def test_publish_response_without_commit(monkeypatch):

    mock_github_client(
        monkeypatch,
        FakeResponse(404),
        FakeResponse(
            201,
            {
                "content": {
                    "sha": "file-sha",
                },
            },
        ),
    )

    with pytest.raises(RuntimeError, match="publication commit"):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content="# Documentation",
        )


def test_publish_response_without_file_sha(monkeypatch):

    mock_github_client(
        monkeypatch,
        FakeResponse(404),
        FakeResponse(
            201,
            {
                "content": {},
                "commit": {
                    "sha": "commit-sha",
                },
            },
        ),
    )

    with pytest.raises(RuntimeError, match="published file SHA"):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content="# Documentation",
        )


def test_publish_response_without_commit_sha(monkeypatch):

    mock_github_client(
        monkeypatch,
        FakeResponse(404),
        FakeResponse(
            201,
            {
                "content": {
                    "sha": "file-sha",
                },
                "commit": {},
            },
        ),
    )

    with pytest.raises(RuntimeError, match="commit SHA"):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content="# Documentation",
        )


# --------------------------------------------------
# GitHub publishing failures
# --------------------------------------------------

def test_github_rejects_publish_request(monkeypatch):

    mock_github_client(
        monkeypatch,
        FakeResponse(404),
        FakeResponse(422),
    )

    with pytest.raises(RuntimeError, match="HTTP 422"):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content="# Documentation",
        )


def test_network_failure(monkeypatch):

    class NetworkFailureClient:

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def get(self, url, **kwargs):
            raise httpx.ConnectError(
                "Connection failed",
                request=httpx.Request("GET", url),
            )

    monkeypatch.setattr(
        "app.publishing.github_publisher.httpx.Client",
        lambda **kwargs: NetworkFailureClient(),
    )

    with pytest.raises(RuntimeError, match="communicate with GitHub"):
        publish_documentation_file(
            access_token="test-token",
            owner="test-owner",
            repository="test-repo",
            file_path="README.md",
            content="# Documentation",
        )
