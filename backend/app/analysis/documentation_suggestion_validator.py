import ast
import re
from pathlib import Path
from typing import Any


VALIDATION_STATUSES = {
    "verified",
    "partially_supported",
    "unsupported",
    "unverifiable",
}

EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "site-packages",
    "node_modules",
}


class SourceValidationError(Exception):
    """Raised when source validation cannot be performed."""


def _safe_repository_file(
    repository_root: Path,
    relative_path: str,
) -> Path | None:
    if not isinstance(relative_path, str) or not relative_path.strip():
        return None

    try:
        candidate = (repository_root / relative_path).resolve()
        candidate.relative_to(repository_root)
    except (OSError, ValueError):
        return None

    if not candidate.is_file():
        return None

    return candidate


def _python_files(repository_root: Path) -> list[Path]:
    return sorted(
        path
        for path in repository_root.rglob("*.py")
        if not any(
            part in EXCLUDED_DIRECTORIES
            for part in path.relative_to(repository_root).parts
        )
    )


def _source_files(repository_root: Path) -> list[Path]:
    """Enumerate likely source files without scanning generated/vendor trees."""
    source_extensions = {
        ".py", ".pyw", ".js", ".jsx", ".ts", ".tsx",
        ".java", ".kt", ".kts", ".go", ".rs", ".c", ".h",
        ".cpp", ".cc", ".cxx", ".hpp", ".cs", ".php",
        ".rb", ".swift", ".scala", ".vue", ".svelte",
    }
    return sorted(
        path
        for path in repository_root.rglob("*")
        if path.is_file()
        and path.suffix.lower() in source_extensions
        and not any(
            part in EXCLUDED_DIRECTORIES
            for part in path.relative_to(repository_root).parts
        )
    )


def _definition_records(source: str) -> list[dict[str, Any]]:
    """Extract Python definitions with qualified names and source text."""
    tree = ast.parse(source)
    records = []

    def visit(node: ast.AST, parents: list[str]) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(
                child,
                (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
            ):
                qualified_name = ".".join(parents + [child.name])
                records.append({
                    "name": child.name,
                    "qualified_name": qualified_name,
                    "kind": (
                        "class"
                        if isinstance(child, ast.ClassDef)
                        else (
                            "async_function"
                            if isinstance(child, ast.AsyncFunctionDef)
                            else "function"
                        )
                    ),
                    "source": ast.get_source_segment(source, child) or "",
                })
                visit(child, parents + [child.name])
            else:
                visit(child, parents)

    visit(tree, [])
    return records


def _matches_component(
    requested_name: str,
    record: dict[str, Any],
) -> bool:
    if requested_name == record["qualified_name"]:
        return True
    if "." not in requested_name:
        return requested_name == record["name"]
    return False


def _normalize_evidence(value: str) -> str:
    """Normalize formatting only; preserve the actual code/text tokens."""
    value = value.strip()
    value = re.sub(r"^\s*```[^\n]*\n?", "", value)
    value = re.sub(r"\n?\s*```\s*$", "", value)
    value = re.sub(r"(?m)^\s*\d+\s*\|\s?", "", value)
    value = re.sub(r"(?m)^\s*[+-](?=\s*\S)", "", value)
    return " ".join(value.split())


def _evidence_is_present(evidence: str, source: str) -> bool:
    """
    Match supplied evidence despite indentation/line-wrap differences.

    This intentionally does not use fuzzy or semantic similarity: a
    verified result requires the evidence text itself to occur in source.
    """
    normalized_evidence = _normalize_evidence(evidence)
    normalized_source = _normalize_evidence(source)

    if not normalized_evidence:
        return False

    return normalized_evidence in normalized_source


def _component_occurs_in_source(component: str, source: str) -> bool:
    """Require a whole identifier/path occurrence, not a loose substring."""
    leaf = component.rsplit(".", 1)[-1].strip()
    if not leaf:
        return False
    return re.search(
        rf"(?<![A-Za-z0-9_$]){re.escape(leaf)}(?![A-Za-z0-9_$])",
        source,
    ) is not None


def _infer_component_from_evidence(
    evidence: Any,
) -> str | None:
    """Recover a name only from an explicit Python def/class declaration."""
    if not isinstance(evidence, str) or not evidence.strip():
        return None

    patterns = (
        r"^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(",
        r"^\s*class\s+([A-Za-z_]\w*)\b",
    )
    names = set()
    for line in evidence.splitlines():
        for pattern in patterns:
            match = re.match(pattern, line)
            if match:
                names.add(match.group(1))
    if len(names) == 1:
        return next(iter(names))
    return None


def _find_component(
    repository_root: Path,
    component: str,
    source_file: str | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Find a component in Python AST definitions or in non-Python source.

    A supplied source_file is authoritative when it resolves safely.
    """
    scan_errors: list[str] = []
    files: list[Path] = []
    restricted_scan = False

    if source_file:
        candidate = _safe_repository_file(repository_root, source_file)
        if candidate is not None:
            files = [candidate]
            restricted_scan = True

    if not files:
        try:
            files = _source_files(repository_root)
        except OSError as error:
            return [], [f"Could not enumerate source files: {error}"]

    matches = []
    for path in files:
        relative_path = str(path.relative_to(repository_root))
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
        except (OSError, UnicodeError) as error:
            scan_errors.append(f"{relative_path}: {error}")
            continue

        if path.suffix.lower() == ".py":
            try:
                records = _definition_records(source)
            except (SyntaxError, ValueError) as error:
                scan_errors.append(f"{relative_path}: {error}")
                records = []

            for record in records:
                if _matches_component(component, record):
                    matches.append({
                        "file": relative_path,
                        "record": record,
                        "source": record["source"],
                    })

        # For other languages, retain the complete source as the
        # validation region. Evidence must still occur in this same file.
        else:
            if _component_occurs_in_source(component, source):
                matches.append({
                    "file": relative_path,
                    "record": {
                        "name": component.rsplit(".", 1)[-1],
                        "qualified_name": component,
                        "kind": "source_symbol",
                        "source": source,
                    },
                    "source": source,
                })

    if not matches and restricted_scan and not scan_errors:
        scan_errors.append(
            "The supplied source_file hint was inspected, "
            "but the referenced component was not found there."
        )

    if "." not in component and len(matches) > 1:
        scan_errors.append(
            f"Component name '{component}' is ambiguous: "
            f"{len(matches)} definitions were found."
        )
        return [], scan_errors

    return matches, scan_errors


def validate_documentation_suggestion(
    repository_path: str,
    suggestion: dict[str, Any],
) -> dict[str, Any]:
    """
    Validate a suggestion against the repository's actual source.

    Verified means both the named component and the supplied evidence
    are present in the same source definition/file. It does not certify
    every semantic claim in the proposed documentation.
    """
    if not isinstance(suggestion, dict):
        raise ValueError("Suggestion must be a dictionary.")

    try:
        root = Path(repository_path).resolve()
    except (OSError, TypeError, ValueError) as error:
        raise SourceValidationError(
            f"Invalid repository path: {error}"
        ) from error

    if not root.exists() or not root.is_dir():
        raise SourceValidationError(
            "Repository path does not exist or is not a directory."
        )

    component = suggestion.get("related_code_component")
    evidence = suggestion.get("code_evidence")
    source_file = suggestion.get("source_file")

    if source_file is not None and not isinstance(source_file, str):
        source_file = None

    if not isinstance(component, str) or not component.strip():
        component = _infer_component_from_evidence(evidence)

    if not isinstance(component, str) or not component.strip():
        return {
            "validation_status": "unverifiable",
            "validation_details": (
                "No related code component was supplied, and no "
                "unambiguous Python definition could be recovered "
                "from the supplied code evidence."
            ),
            "matched_source_files": [],
        }

    component = component.strip()
    if "::" in component:
        referenced_file, component = component.split("::", 1)
        referenced_file = referenced_file.strip()
        component = component.strip()
        if not source_file:
            source_file = referenced_file

    if not component:
        return {
            "validation_status": "unverifiable",
            "validation_details": "The component reference is malformed.",
            "matched_source_files": [],
        }

    matches, scan_errors = _find_component(
        repository_root=root,
        component=component,
        source_file=source_file,
    )

    if not matches:
        if scan_errors:
            return {
                "validation_status": "unverifiable",
                "validation_details": (
                    "Component verification was incomplete. "
                    + "; ".join(scan_errors[:5])
                ),
                "matched_source_files": [],
            }
        return {
            "validation_status": "unsupported",
            "validation_details": (
                f"Component '{component}' was not found in "
                "the inspected repository source files."
            ),
            "matched_source_files": [],
        }

    matched_files = sorted({match["file"] for match in matches})

    if not isinstance(evidence, str) or not evidence.strip():
        return {
            "validation_status": "partially_supported",
            "validation_details": (
                "The referenced component exists, but no code "
                "evidence was supplied for verification."
            ),
            "matched_source_files": matched_files,
        }

    evidence_matches = [
        match["file"]
        for match in matches
        if _evidence_is_present(evidence, match["source"])
    ]

    if evidence_matches:
        return {
            "validation_status": "verified",
            "validation_details": (
                f"Component '{component}' and the supplied code evidence "
                f"were found together in {', '.join(sorted(set(evidence_matches)))}; "
                "the supplied evidence exactly matches the source after "
                "formatting normalization. Whitespace and code-fence formatting were normalized "
                "for matching. This verifies source presence, not every "
                "semantic claim in the proposed documentation."
            ),
            "matched_source_files": matched_files,
        }

    return {
        "validation_status": "partially_supported",
        "validation_details": (
            f"Component '{component}' exists in "
            f"{', '.join(matched_files)}, but the supplied evidence "
            "does not exactly match the source. Check that code_evidence "
            "is copied from the selected source_file and does not contain "
            "paraphrased or invented code."
        ),
        "matched_source_files": matched_files,
    }
