
import ast

from app.analysis.python_parser import parse_python_file


def test_valid_python_file(tmp_path):

    file_path = tmp_path / "main.py"

    file_path.write_text(
        "def hello():\n    return 'Hello'",
        encoding="utf-8"
    )

    result = parse_python_file(str(file_path))

    assert result["success"] is True
    assert result["error"] is None
    assert isinstance(result["tree"], ast.Module)


def test_invalid_python_file(tmp_path):

    file_path = tmp_path / "invalid.py"

    file_path.write_text(
        "def hello(\n    return 'Hello'",
        encoding="utf-8"
    )

    result = parse_python_file(str(file_path))

    assert result["success"] is False
    assert result["error"] is not None
    assert result["tree"] is None


def test_nonexistent_file():

    result = parse_python_file("nonexistent.py")

    assert result["success"] is False
    assert result["tree"] is None


def test_empty_python_file(tmp_path):

    file_path = tmp_path / "empty.py"

    file_path.write_text("", encoding="utf-8")

    result = parse_python_file(str(file_path))

    assert result["success"] is True
    assert isinstance(result["tree"], ast.Module)
