
import sys

import pytest

from app.analysis.test_runner import run_repository_tests


def create_test_file(directory, content):
    test_file = directory / "test_sample.py"
    test_file.write_text(content, encoding="utf-8")
    return test_file


def test_all_tests_pass(tmp_path):
    create_test_file(
        tmp_path,
        """
def test_addition():
    assert 2 + 2 == 4

def test_subtraction():
    assert 5 - 2 == 3
"""
    )

    result = run_repository_tests(str(tmp_path))

    assert result["success"] is True
    assert result["total_tests"] == 2
    assert result["passed"] == 2
    assert result["failed"] == 0


def test_failed_test(tmp_path):
    create_test_file(
        tmp_path,
        """
def test_failure():
    assert 2 + 2 == 5
"""
    )

    result = run_repository_tests(str(tmp_path))

    assert result["success"] is False
    assert result["failed"] == 1


def test_skipped_test(tmp_path):
    create_test_file(
        tmp_path,
        """
import pytest

@pytest.mark.skip(reason="Testing skip")
def test_skipped():
    assert True
"""
    )

    result = run_repository_tests(str(tmp_path))

    assert result["skipped"] == 1


def test_nonexistent_repository():
    with pytest.raises(FileNotFoundError):
        run_repository_tests("missing_repository_folder")


def test_file_instead_of_directory(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text("print('Hello')", encoding="utf-8")

    with pytest.raises(NotADirectoryError):
        run_repository_tests(str(file_path))


def test_invalid_timeout(tmp_path):
    with pytest.raises(ValueError):
        run_repository_tests(str(tmp_path), timeout=0)


def test_execution_time_is_recorded(tmp_path):
    create_test_file(
        tmp_path,
        """
def test_sample():
    assert True
"""
    )

    result = run_repository_tests(str(tmp_path))

    assert result["execution_time_seconds"] >= 0


def test_output_is_captured(tmp_path):
    create_test_file(
        tmp_path,
        """
def test_sample():
    assert True
"""
    )

    result = run_repository_tests(str(tmp_path))

    assert "test_sample" in result["output"]
