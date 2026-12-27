
import httpx
import pytest

from app.publishing.github_publisher import (
    publish_documentation_file,
)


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
        if isinstance(self.get_response, Exception):
            raise self.get_response

        return self.get_response

    def put(self, url, **kwargs):
        self.put_calls.append({
            "url": url,
            **kwargs,
        })

        if isinstance(self.put_response, Exception):
            raise self.put_response

        return self.put_response


def install_fake_client(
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


def publish(**overrides):
    arguments = {
        "access_token": "test-token",
        "owner": "test-owner",
        "repository": "test-repo",
        "file_path": "README.md",
        "content": "# SynCode",
        "branch": "main",
    }

    arguments.update(overrides)

    return publish_documentation_file(**arguments)


def successful_publish_response():
    return FakeResponse(
        201,
        {
            "content": {
                "sha": "file-sha",
            },
            "commit": {
                "sha": "commit-sha",
                "html_url": (
                    "https://github.com/test-owner/"
                    "test-repo/commit/commit-sha"
                ),
            },
        },
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"access_token": None},
        {"access_token": 123},
        {"owner": None},
        {"owner": 123},
        {"repository": None},
        {"repository": 123},
        {"file_path": None},
        {"file_path": 123},
        {"content": None},
        {"content": 123},
        {"branch": 123},
        {"branch": ""},
    ],
)
def test_reject_invalid_argument_types_and_values(overrides):
    with pytest.raises(ValueError):
        publish(**overrides)


def test_reject_non_object_existing_file_response(monkeypatch):
    install_fake_client(
        monkeypatch,
        FakeResponse(200, ["unexpected", "response"]),
        successful_publish_response(),
    )

    with pytest.raises(RuntimeError, match="unexpected response"):
        publish()


def test_reject_non_object_publish_response(monkeypatch):
    install_fake_client(
        monkeypatch,
        FakeResponse(404),
        FakeResponse(201, ["unexpected", "response"]),
    )

    with pytest.raises(RuntimeError, match="unexpected response"):
        publish()


def test_reject_non_string_commit_url(monkeypatch):
    install_fake_client(
        monkeypatch,
        FakeResponse(404),
        FakeResponse(
            201,
            {
                "content": {
                    "sha": "file-sha",
                },
                "commit": {
                    "sha": "commit-sha",
                    "html_url": 123,
                },
            },
        ),
    )

    with pytest.raises(RuntimeError, match="commit URL"):
        publish()


def test_github_concurrent_update_conflict(monkeypatch):
    install_fake_client(
        monkeypatch,
        FakeResponse(
            200,
            {
                "sha": "existing-file-sha",
            },
        ),
        FakeResponse(409),
    )

    with pytest.raises(RuntimeError, match="HTTP 409"):
        publish()


def test_timeout_during_existing_file_lookup(monkeypatch):
    timeout = httpx.TimeoutException(
        "GitHub request timed out",
        request=httpx.Request(
            "GET",
            "https://api.github.com/test",
        ),
    )

    install_fake_client(
        monkeypatch,
        timeout,
        successful_publish_response(),
    )

    with pytest.raises(RuntimeError, match="communicate with GitHub"):
        publish()


def test_timeout_during_publish_request(monkeypatch):
    timeout = httpx.TimeoutException(
        "GitHub request timed out",
        request=httpx.Request(
            "PUT",
            "https://api.github.com/test",
        ),
    )

    install_fake_client(
        monkeypatch,
        FakeResponse(404),
        timeout,
    )

    with pytest.raises(RuntimeError, match="communicate with GitHub"):
        publish()


def test_unicode_documentation_path_is_url_encoded(monkeypatch):
    client = install_fake_client(
        monkeypatch,
        FakeResponse(404),
        successful_publish_response(),
    )

    result = publish(
        file_path="guides/café.md",
    )

    assert result["file_path"] == "docs/syncode/guides/café.md"
    assert "%C3%A9" in client.put_calls[0]["url"]
