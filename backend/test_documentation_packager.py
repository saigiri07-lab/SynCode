from pathlib import Path
import zipfile
import pytest

from app.publishing import documentation_packager


def test_package_documentation(tmp_path, monkeypatch):

    monkeypatch.setattr(
        documentation_packager,
        "EXPORT_DIR",
        tmp_path
    )

    export_dir = tmp_path / "test-export"
    docs_dir = export_dir / "docs"

    docs_dir.mkdir(parents=True)

    (export_dir / "README.md").write_text(
        "# Project",
        encoding="utf-8"
    )

    (docs_dir / "architecture.md").write_text(
        "# Architecture",
        encoding="utf-8"
    )

    zip_path = documentation_packager.package_documentation(
        "test-export"
    )

    assert Path(zip_path).exists()

    with zipfile.ZipFile(zip_path, "r") as archive:

        names = archive.namelist()

        assert "README.md" in names
        assert "docs/architecture.md" in names


def test_missing_export_directory(tmp_path, monkeypatch):

    monkeypatch.setattr(
        documentation_packager,
        "EXPORT_DIR",
        tmp_path
    )

    with pytest.raises(FileNotFoundError):
        documentation_packager.package_documentation(
            "missing-export"
        )


def test_empty_export_directory(tmp_path, monkeypatch):

    monkeypatch.setattr(
        documentation_packager,
        "EXPORT_DIR",
        tmp_path
    )

    (tmp_path / "empty-export").mkdir()

    with pytest.raises(ValueError):
        documentation_packager.package_documentation(
            "empty-export"
        )


def test_existing_zip_rejected(tmp_path, monkeypatch):

    monkeypatch.setattr(
        documentation_packager,
        "EXPORT_DIR",
        tmp_path
    )

    export_dir = tmp_path / "test-export"
    export_dir.mkdir()

    (export_dir / "README.md").write_text(
        "# Project",
        encoding="utf-8"
    )

    existing_zip = tmp_path / "test-export.zip"
    existing_zip.write_text("existing", encoding="utf-8")

    with pytest.raises(FileExistsError):
        documentation_packager.package_documentation(
            "test-export"
        )
