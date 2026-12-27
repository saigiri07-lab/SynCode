
import shutil
import zipfile

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
EXPORT_DIR = BASE_DIR / "storage" / "exports"


def package_documentation(
    export_id: str,
) -> str:

    if not export_id or Path(export_id).name != export_id:
        raise ValueError("Invalid export ID")

    export_root = (EXPORT_DIR / export_id).resolve()

    if not export_root.is_relative_to(EXPORT_DIR.resolve()):
        raise ValueError("Invalid export directory")

    if not export_root.is_dir():
        raise FileNotFoundError("Export directory not found")

    zip_path = EXPORT_DIR / f"{export_id}.zip"

    if zip_path.exists():
        raise FileExistsError("Documentation ZIP already exists")

    files = [
        path for path in export_root.rglob("*")
        if path.is_file()
    ]

    if not files:
        raise ValueError("No documentation files found")

    try:
        with zipfile.ZipFile(
            zip_path,
            "w",
            compression=zipfile.ZIP_DEFLATED
        ) as archive:

            for file_path in files:

                resolved_path = file_path.resolve()

                if not resolved_path.is_relative_to(export_root):
                    raise ValueError("Unsafe file found in export directory")

                archive_name = file_path.relative_to(export_root)

                archive.write(
                    file_path,
                    arcname=archive_name
                )

        return str(zip_path)

    except Exception:
        zip_path.unlink(missing_ok=True)
        raise
