
import io
import stat
import zipfile

import pytest
import requests

from app.ingestion import github


_UNSET = object()


class MockResponse:

    def __init__(
        self,
        status_code=200,
        data=_UNSET,
        content=None,
    ):
        self.status_code = status_code
        self.data = {} if data is _UNSET else data
        self.content = content
        self.closed = False

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"HTTP {self.status_code}"
            )

    def iter_content(self, chunk_size=1024 * 1024):
        if self.content is not None:
            yield self.content

    def close(self):
        self.closed = True


def create_repository_zip(files):

    buffer = io.BytesIO()

    with zipfile.ZipFile(
        buffer,
        "w",
        zipfile.ZIP_DEFLATED,
    ) as archive:

        for filename, content in files.items():
            archive.writestr(
                filename,
                content,
            )

    return buffer.getvalue()


def mock_github_responses(monkeypatch, archive_content):

    metadata_response = MockResponse(
        data={"default_branch": "main"}
    )

    archive_response = MockResponse(
        content=archive_content
    )

    responses = [
        metadata_response,
        archive_response,
    ]

    calls = []

    def mock_get(url, **kwargs):
        calls.append({
            "url": url,
            "kwargs": kwargs,
        })

        return responses.pop(0)

    monkeypatch.setattr(
        github.requests,
        "get",
        mock_get,
    )

    return metadata_response, archive_response, calls


@pytest.fixture
def ingestion_setup(tmp_path, monkeypatch):

    storage_dir = tmp_path / "projects"

    monkeypatch.setattr(
        github,
        "STORAGE_DIR",
        storage_dir,
    )

    return storage_dir


def test_download_github_repository_success(
    ingestion_setup,
    monkeypatch,
):

    archive_content = create_repository_zip({
        "owner-repo-abc/main.py": "print('Hello World')",
        "owner-repo-abc/README.md": "# Repository",
    })

    _, archive_response, calls = mock_github_responses(
        monkeypatch,
        archive_content,
    )

    result = github.download_github_repository(
        "https://github.com/owner/repo",
        1,
    )

    assert result["repository"] == "owner/repo"
    assert result["branch"] == "main"
    assert result["upload_id"]

    upload_dir = (
        ingestion_setup / "1" / result["upload_id"]
    )

    assert upload_dir.exists()

    assert (
        upload_dir / "main.py"
    ).read_text(encoding="utf-8") == "print('Hello World')"

    assert (
        upload_dir / "README.md"
    ).read_text(encoding="utf-8") == "# Repository"

    assert archive_response.closed

    assert len(calls) == 2

    assert calls[0]["url"] == (
        "https://api.github.com/repos/owner/repo"
    )

    assert calls[1]["url"] == (
        "https://api.github.com/repos/owner/repo/zipball/main"
    )


def test_download_supports_git_suffix(
    ingestion_setup,
    monkeypatch,
):

    archive_content = create_repository_zip({
        "owner-repo/main.py": "print('test')",
    })

    _, _, calls = mock_github_responses(
        monkeypatch,
        archive_content,
    )

    result = github.download_github_repository(
        "https://github.com/owner/repo.git",
        1,
    )

    assert result["repository"] == "owner/repo"

    assert calls[0]["url"] == (
        "https://api.github.com/repos/owner/repo"
    )


@pytest.mark.parametrize(
    "repository_url",
    [
        "http://github.com/owner/repo",
        "https://gitlab.com/owner/repo",
        "https://github.com/owner",
        "https://github.com/owner/repo/extra",
        "https://github.com/",
    ],
)
def test_rejects_invalid_repository_urls(
    ingestion_setup,
    monkeypatch,
    repository_url,
):

    def mock_get(*args, **kwargs):
        pytest.fail("GitHub request should not be made")

    monkeypatch.setattr(
        github.requests,
        "get",
        mock_get,
    )

    with pytest.raises(ValueError):
        github.download_github_repository(
            repository_url,
            1,
        )


def test_rejects_nonexistent_repository(
    ingestion_setup,
    monkeypatch,
):

    response = MockResponse(status_code=404)

    monkeypatch.setattr(
        github.requests,
        "get",
        lambda *args, **kwargs: response,
    )

    with pytest.raises(
        ValueError,
        match="GitHub repository not found",
    ):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )


def test_rejects_invalid_zip_archive(
    ingestion_setup,
    monkeypatch,
):

    mock_github_responses(
        monkeypatch,
        b"This is not a ZIP archive",
    )

    with pytest.raises(
        ValueError,
        match="invalid ZIP archive",
    ):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )

    assert not list(
        ingestion_setup.rglob("*_temp")
    )


def test_rejects_unsafe_archive_path(
    ingestion_setup,
    monkeypatch,
):

    archive_content = create_repository_zip({
        "owner-repo/../outside.txt": "unsafe",
    })

    mock_github_responses(
        monkeypatch,
        archive_content,
    )

    with pytest.raises(
        ValueError,
        match="Unsafe path",
    ):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )

    assert not list(
        ingestion_setup.rglob("outside.txt")
    )


def test_rejects_symbolic_links(
    ingestion_setup,
    monkeypatch,
):

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:

        info = zipfile.ZipInfo(
            "owner-repo/link"
        )

        info.create_system = 3
        info.external_attr = (
            (stat.S_IFLNK | 0o777) << 16
        )

        archive.writestr(
            info,
            "target.txt",
        )

    mock_github_responses(
        monkeypatch,
        buffer.getvalue(),
    )

    with pytest.raises(
        ValueError,
        match="Symbolic links",
    ):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )


def test_rejects_excessive_file_count(
    ingestion_setup,
    monkeypatch,
):

    files = {
        f"owner-repo/file_{i}.txt": "content"
        for i in range(5001)
    }

    archive_content = create_repository_zip(files)

    mock_github_responses(
        monkeypatch,
        archive_content,
    )

    with pytest.raises(
        ValueError,
        match="too many files",
    ):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )


def test_rejects_archive_exceeding_download_limit(
    ingestion_setup,
    monkeypatch,
):

    metadata_response = MockResponse(
        data={"default_branch": "main"}
    )

    archive_response = MockResponse()

    def large_content(chunk_size=1024 * 1024):
        yield b"x" * (50 * 1024 * 1024 + 1)

    archive_response.iter_content = large_content

    responses = [
        metadata_response,
        archive_response,
    ]

    monkeypatch.setattr(
        github.requests,
        "get",
        lambda *args, **kwargs: responses.pop(0),
    )

    with pytest.raises(
        ValueError,
        match="exceeds 50 MB",
    ):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )

    assert archive_response.closed

    assert not list(
        ingestion_setup.rglob("*_temp")
    )


def test_cleans_up_after_extraction_failure(
    ingestion_setup,
    monkeypatch,
):

    archive_content = create_repository_zip({
        "owner-repo/../outside.txt": "unsafe",
    })

    _, archive_response, _ = mock_github_responses(
        monkeypatch,
        archive_content,
    )

    with pytest.raises(ValueError):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )

    assert archive_response.closed

    assert not list(
        ingestion_setup.rglob("*_temp")
    )

    assert not list(
        ingestion_setup.rglob("*_upload")
    )


@pytest.mark.parametrize(
    "metadata",
    [
        [],
        "invalid metadata",
        None,
    ],
)
def test_rejects_non_dictionary_github_metadata(
    ingestion_setup,
    monkeypatch,
    metadata,
):

    metadata_response = MockResponse(
        data=metadata
    )

    archive_response = MockResponse()

    responses = [
        metadata_response,
        archive_response,
    ]

    monkeypatch.setattr(
        github.requests,
        "get",
        lambda *args, **kwargs: responses.pop(0),
    )

    with pytest.raises(ValueError):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )


@pytest.mark.parametrize(
    "metadata",
    [
        {},
        {"default_branch": ""},
        {"default_branch": None},
        {"default_branch": 123},
        {"default_branch": "../unsafe"},
    ],
)
def test_rejects_invalid_default_branch_metadata(
    ingestion_setup,
    monkeypatch,
    metadata,
):

    metadata_response = MockResponse(
        data=metadata
    )

    monkeypatch.setattr(
        github.requests,
        "get",
        lambda *args, **kwargs: metadata_response,
    )

    with pytest.raises(ValueError):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )


@pytest.mark.parametrize(
    "repository_url",
    [
        "https://github.com/owner/repo?download=true",
        "https://github.com/owner/repo#section",
        "https://github.com/owner%2Frepo",
        "https://github.com/../repo",
        "https://github.com/owner/..",
    ],
)
def test_rejects_repository_url_edge_cases(
    ingestion_setup,
    monkeypatch,
    repository_url,
):

    def mock_get(*args, **kwargs):
        pytest.fail("GitHub request should not be made")

    monkeypatch.setattr(
        github.requests,
        "get",
        mock_get,
    )

    with pytest.raises(ValueError):
        github.download_github_repository(
            repository_url,
            1,
        )


def test_rejects_windows_style_traversal_path(
    ingestion_setup,
    monkeypatch,
):

    archive_content = create_repository_zip({
        "owner-repo\\..\\outside.txt": "unsafe",
    })

    mock_github_responses(
        monkeypatch,
        archive_content,
    )

    with pytest.raises(ValueError):
        github.download_github_repository(
            "https://github.com/owner/repo",
            1,
        )

    assert not list(
        ingestion_setup.rglob("outside.txt")
    )
