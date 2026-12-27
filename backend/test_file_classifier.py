
from app.analysis.file_classifier import classify_file


def test_python_source():
    assert classify_file("src/main.py") == "python_source"


def test_test_file():
    assert classify_file("tests/test_main.py") == "test"


def test_documentation():
    assert classify_file("README.md") == "documentation"


def test_configuration():
    assert classify_file("requirements.txt") == "configuration"


def test_json_configuration():
    assert classify_file("package.json") == "configuration"


def test_other_file():
    assert classify_file("assets/logo.png") == "other"


def test_python_test_suffix():
    assert classify_file("calculator_test.py") == "test"
