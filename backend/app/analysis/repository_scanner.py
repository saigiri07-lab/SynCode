"""Safe, recursive repository file discovery for SynCode.

The scanner records file metadata only. It never opens or reads file contents.
Secret and credential files are excluded before they can reach later analysis
stages.
"""

import os
from pathlib import Path


IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".idea",
    ".vscode",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".cache",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "coverage",
}

# These files must never be ingested as repository source or documentation.
# Matching is case-insensitive. In particular, every .env variant is excluded.
SENSITIVE_FILENAMES = {
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
    "authorized_keys",
    "known_hosts",
    "credentials",
    "credentials.json",
    "secrets.json",
    "secrets.yaml",
    "secrets.yml",
}

SENSITIVE_EXTENSIONS = {
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".p7b",
    ".p7c",
    ".jks",
    ".keystore",
    ".der",
}

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def _is_sensitive_file(file_name: str) -> bool:
    name = file_name.casefold()

    if name == ".env" or name.startswith(".env."):
        return True

    if name in SENSITIVE_FILENAMES:
        return True

    return Path(name).suffix.casefold() in SENSITIVE_EXTENSIONS


def discover_repository_files(repository_path: str) -> list[dict]:
    """Return a deterministic inventory of eligible repository files.

    Directory traversal is recursive. Ignored directories and sensitive files
    are filtered before any file content is read. Symlinks are skipped so a
    repository cannot make analysis escape its extraction root.
    """

    root = Path(repository_path).resolve()

    if not root.exists():
        raise FileNotFoundError("Repository path does not exist")

    if not root.is_dir():
        raise NotADirectoryError("Repository path must be a directory")

    discovered_files: list[dict] = []
    ignored = {name.casefold() for name in IGNORED_DIRECTORIES}

    for current_root, directory_names, file_names in os.walk(
        root,
        topdown=True,
        followlinks=False,
    ):
        current_path = Path(current_root)

        # Prune ignored directories in-place so their contents are never
        # traversed. Symlinked directories are also excluded.
        kept_directories = []
        for directory_name in sorted(directory_names, key=str.casefold):
            directory_path = current_path / directory_name
            if directory_name.casefold() in ignored:
                continue
            if directory_path.is_symlink():
                continue
            kept_directories.append(directory_name)
        directory_names[:] = kept_directories

        for file_name in sorted(file_names, key=str.casefold):
            if _is_sensitive_file(file_name):
                continue

            file_path = current_path / file_name
            if file_path.is_symlink() or not file_path.is_file():
                continue

            try:
                file_size = file_path.stat().st_size
            except OSError:
                continue

            if file_size > MAX_FILE_SIZE:
                continue

            relative_path = file_path.relative_to(root)
            discovered_files.append({
                "path": str(relative_path),
                "name": file_path.name,
                "extension": file_path.suffix.lower(),
                "size": file_size,
            })

    discovered_files.sort(key=lambda item: item["path"].casefold())
    return discovered_files
