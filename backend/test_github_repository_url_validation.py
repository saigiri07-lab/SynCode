
import pytest

from app.api.github_publish import parse_github_repository_url


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "https://github.com/test-owner/test-repo",
            ("test-owner", "test-repo"),
        ),
        (
            "https://github.com/test-owner/test-repo.git",
            ("test-owner", "test-repo"),
        ),
        (
            "https://github.com/test-owner/test-repo/",
            ("test-owner", "test-repo"),
        ),
        (
            "https://github.com/org_name/repo.name",
            ("org_name", "repo.name"),
        ),
        (
            "https://github.com/a/b",
            ("a", "b"),
        ),
    ],
)
def test_valid_repository_urls(url, expected):
    assert parse_github_repository_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "",
        None,
        "http://github.com/owner/repo",
        "https://example.com/owner/repo",
        "https://github.com/owner",
        "https://github.com/owner/repo/extra",
        "https://github.com:443/owner/repo",
        "https://user:password@github.com/owner/repo",
        "https://github.com/owner/repo?redirect=example.com",
        "https://github.com/owner/repo#fragment",
        "https://github.com//owner/repo",
        "https://github.com/owner//repo",
        "https://github.com/-invalid/repo",
        "https://github.com/owner-/repo",
        "https://github.com/owner/.",
        "https://github.com/owner/..",
        "https://github.com/owner/repo%2Fother",
        "https://github.com/owner/repo;parameter",
        "https://github.com/owner/repo:extra",
        "not-a-url",
    ],
)
def test_invalid_repository_urls(url):
    with pytest.raises(ValueError, match="Invalid GitHub repository URL"):
        parse_github_repository_url(url)


def test_malformed_port_returns_value_error():
    with pytest.raises(ValueError, match="Invalid GitHub repository URL"):
        parse_github_repository_url(
            "https://github.com:invalid/owner/repo"
        )
