
from pathlib import Path


DOCUMENTATION_EXTENSIONS = {
    ".md",
    ".rst",
    ".txt",
    ".adoc",
}

CONFIGURATION_FILES = {
    "requirements.txt",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "package.json",
    "package-lock.json",
    "tsconfig.json",
    "dockerfile",
    "makefile",
    ".env.example",
}

CONFIGURATION_EXTENSIONS = {
    ".toml",
    ".yaml",
    ".yml",
    ".ini",
    ".cfg",
    ".json",
}

TEST_PREFIXES = (
    "test_",
)

TEST_SUFFIXES = (
    "_test.py",
    ".test.js",
    ".test.ts",
    ".spec.js",
    ".spec.ts",
)


def classify_file(file_path: str) -> str:

    path = Path(file_path)

    file_name = path.name.lower()
    extension = path.suffix.lower()

    # 1. Test files
    if (
        file_name.startswith(TEST_PREFIXES)
        or file_name.endswith(TEST_SUFFIXES)
        or "tests" in path.parts
    ):
        return "test"

    # 2. Configuration files
    if (
        file_name in CONFIGURATION_FILES
        or extension in CONFIGURATION_EXTENSIONS
    ):
        return "configuration"

    # 3. Python source files
    if extension == ".py":
        return "python_source"

    # 4. Documentation files
    if extension in DOCUMENTATION_EXTENSIONS:
        return "documentation"

    # 5. Other files
    return "other"
