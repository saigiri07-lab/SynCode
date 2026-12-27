
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
EXPORT_DIR = BASE_DIR / "storage" / "exports"


def generate_documentation_files(
    export_id: str,
    approved_documentation: list[dict],
) -> list[str]:

    if not export_id or Path(export_id).name != export_id:
        raise ValueError("Invalid export ID")

    export_root = (EXPORT_DIR / export_id).resolve()

    if not export_root.is_relative_to(EXPORT_DIR.resolve()):
        raise ValueError("Invalid export directory")

    export_root.mkdir(parents=True, exist_ok=False)

    generated_files = []

    try:
        for document in approved_documentation:

            documentation_file = document.get("documentation_file")
            content = document.get("content")

            if not isinstance(documentation_file, str):
                raise ValueError("Invalid documentation file path")

            if not isinstance(content, str):
                raise ValueError("Invalid documentation content")

            relative_path = Path(documentation_file)

            if (
                relative_path.is_absolute()
                or ".." in relative_path.parts
                or not relative_path.parts
            ):
                raise ValueError("Unsafe documentation file path")

            target_path = (export_root / relative_path).resolve()

            if not target_path.is_relative_to(export_root):
                raise ValueError("Documentation path escapes export directory")

            target_path.parent.mkdir(parents=True, exist_ok=True)

            if target_path.exists():
                raise ValueError("Duplicate documentation file path")

            target_path.write_text(content, encoding="utf-8")

            generated_files.append(str(target_path))

        return generated_files

    except Exception:
        import shutil
        shutil.rmtree(export_root, ignore_errors=True)
        raise
