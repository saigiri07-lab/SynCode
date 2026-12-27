
from app.analysis.repository_analyzer import analyze_repository


def test_analyze_repository(tmp_path):

    # Create repository structure
    src = tmp_path / "src"
    src.mkdir()

    (src / "pricing.py").write_text(
        '''
def calculate_price(price, tax):
    """Calculate final price."""
    return price + tax
''',
        encoding="utf-8"
    )

    (tmp_path / "README.md").write_text(
        "# Pricing Project\n\nA simple pricing calculator.",
        encoding="utf-8"
    )

    (tmp_path / "requirements.txt").write_text(
        "pytest",
        encoding="utf-8"
    )

    result = analyze_repository(str(tmp_path))

    assert result["total_files"] == 3
    assert result["total_errors"] == 0

    python_file = next(
        file for file in result["files"]
        if file["name"] == "pricing.py"
    )

    assert python_file["file_type"] == "python_source"
    assert python_file["analysis"]["functions"][0]["name"] == "calculate_price"

    documentation_file = next(
        file for file in result["files"]
        if file["name"] == "README.md"
    )

    assert documentation_file["file_type"] == "documentation"
    assert documentation_file["analysis"]["headings"][0]["text"] == "Pricing Project"


def test_invalid_python_file_is_recorded(tmp_path):

    (tmp_path / "broken.py").write_text(
        "def calculate(:",
        encoding="utf-8"
    )

    result = analyze_repository(str(tmp_path))

    assert result["total_errors"] == 1
    assert result["errors"][0]["file_path"] == "broken.py"


def test_empty_repository(tmp_path):

    result = analyze_repository(str(tmp_path))

    assert result["total_files"] == 0
    assert result["files"] == []
    assert result["total_errors"] == 0
