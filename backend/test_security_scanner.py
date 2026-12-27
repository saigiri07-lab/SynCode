
import pytest

from app.analysis.security_scanner import scan_repository_security


def test_clean_repository(tmp_path):
    file_path = tmp_path / "clean.py"
    file_path.write_text(
        "def add(a, b):\n    return a + b\n",
        encoding="utf-8"
    )

    result = scan_repository_security(str(tmp_path))

    assert result["success"] is True
    assert result["total_issues"] == 0


def test_detects_eval_usage(tmp_path):
    file_path = tmp_path / "unsafe.py"
    file_path.write_text(
        "user_input = '2 + 2'\n"
        "result = eval(user_input)\n",
        encoding="utf-8"
    )

    result = scan_repository_security(str(tmp_path))

    assert result["success"] is True
    assert result["total_issues"] >= 1

    issue_names = [
        issue["test_id"]
        for issue in result["issues"]
    ]

    assert "B307" in issue_names


def test_issue_contains_details(tmp_path):
    file_path = tmp_path / "unsafe.py"
    file_path.write_text(
        "eval('1 + 1')\n",
        encoding="utf-8"
    )

    result = scan_repository_security(str(tmp_path))

    assert result["success"] is True

    issue = result["issues"][0]

    assert issue["filename"] is not None
    assert issue["line_number"] is not None
    assert issue["severity"] is not None
    assert issue["confidence"] is not None


def test_nonexistent_repository():
    with pytest.raises(FileNotFoundError):
        scan_repository_security("missing_repository")


def test_file_instead_of_directory(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text("print('Hello')", encoding="utf-8")

    with pytest.raises(NotADirectoryError):
        scan_repository_security(str(file_path))


def test_invalid_severity(tmp_path):
    with pytest.raises(ValueError):
        scan_repository_security(
            str(tmp_path),
            severity="INVALID"
        )


def test_invalid_confidence(tmp_path):
    with pytest.raises(ValueError):
        scan_repository_security(
            str(tmp_path),
            confidence="INVALID"
        )


def test_empty_repository(tmp_path):
    result = scan_repository_security(str(tmp_path))

    assert result["success"] is True
    assert result["total_issues"] == 0
