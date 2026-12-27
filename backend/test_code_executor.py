
from pathlib import Path

import pytest

from app.analysis.code_executor import execute_python_file


def test_successful_execution(tmp_path):
    file_path = tmp_path / "hello.py"
    file_path.write_text(
        'print("Hello SynCode")',
        encoding="utf-8"
    )

    result = execute_python_file(str(file_path))

    assert result["success"] is True
    assert result["stdout"].strip() == "Hello SynCode"
    assert result["timed_out"] is False


def test_execution_error(tmp_path):
    file_path = tmp_path / "error.py"
    file_path.write_text(
        'raise ValueError("Test error")',
        encoding="utf-8"
    )

    result = execute_python_file(str(file_path))

    assert result["success"] is False
    assert result["return_code"] != 0
    assert "ValueError" in result["stderr"]


def test_nonexistent_file():
    with pytest.raises(FileNotFoundError):
        execute_python_file("missing_file.py")


def test_directory_instead_of_file(tmp_path):
    with pytest.raises(ValueError):
        execute_python_file(str(tmp_path))


def test_non_python_file(tmp_path):
    file_path = tmp_path / "notes.txt"
    file_path.write_text("Some text", encoding="utf-8")

    with pytest.raises(ValueError):
        execute_python_file(str(file_path))


def test_invalid_timeout(tmp_path):
    file_path = tmp_path / "hello.py"
    file_path.write_text("print('Hello')", encoding="utf-8")

    with pytest.raises(ValueError):
        execute_python_file(str(file_path), timeout=0)


def test_execution_timeout(tmp_path):
    file_path = tmp_path / "slow.py"
    file_path.write_text(
        "import time\ntime.sleep(5)",
        encoding="utf-8"
    )

    result = execute_python_file(
        str(file_path),
        timeout=1
    )

    assert result["success"] is False
    assert result["timed_out"] is True


def test_execution_time_is_recorded(tmp_path):
    file_path = tmp_path / "hello.py"
    file_path.write_text(
        "print('SynCode')",
        encoding="utf-8"
    )

    result = execute_python_file(str(file_path))

    assert result["execution_time_seconds"] >= 0
