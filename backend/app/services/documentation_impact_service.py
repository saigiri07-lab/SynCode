
import ast
import json
from pathlib import Path

from app.analysis.repository_analyzer import analyze_repository
from app.analysis.change_report import generate_code_change_report
from app.analysis.dependency_resolver import resolve_repository_dependencies
from app.analysis.dependency_graph import build_dependency_graph
from app.analysis.impact_analyzer import analyze_change_impact
from app.analysis.documentation_impact_mapper import map_documentation_impact
from app.analysis.documentation_impact_graph import build_documentation_impact_graph

from app.ai.suggestion_generator import (
    generate_documentation_suggestions,
    GeminiGenerationError,
)

from app.services.version_performance_service import analyze_version_performance


# Keep the full program-file inventory, but send shorter source excerpts.
# These budgets leave room for the fixed analysis instructions and previous
# review history while substantially reducing Gemini input-token usage.
MAX_CODE_CONTEXT_CHARS = 48000
MAX_DOCUMENTATION_CONTEXT_CHARS = 18000
MAX_IMPACT_CONTEXT_CHARS = 4000
MAX_PROGRAM_FILE_CONTEXT_CHARS = 36000


class DocumentationImpactError(Exception):
    """Raised when repository-aware documentation analysis fails."""


# ============================================================
# REPOSITORY VALIDATION
# ============================================================

def _validate_repository_path(repository_path: str) -> Path:
    if not repository_path:
        raise DocumentationImpactError(
            "Repository path cannot be empty."
        )

    root = Path(repository_path).resolve()

    if not root.exists():
        raise DocumentationImpactError(
            "Repository path does not exist."
        )

    if not root.is_dir():
        raise DocumentationImpactError(
            "Repository path must be a directory."
        )

    return root


# ============================================================
# COMPONENT EXTRACTION
# ============================================================

def _extract_changed_components(change_report: dict) -> list:
    """
    Convert version-comparator output into the component structure
    expected by the impact analyzer and source extractor.
    """

    changed_components = []
    seen = set()

    for change_type in ("added", "modified", "removed"):
        function_changes = (
            change_report.get("function_changes", {}).get(
                change_type, []
            )
        )

        for item in function_changes:
            if not isinstance(item, dict):
                continue

            function = item.get("function", item)

            if not isinstance(function, dict):
                continue

            name = function.get("name") or item.get("name")
            file_path = item.get("file_path") or function.get("file_path")

            if not name or not file_path:
                continue

            component = {
                "file_path": str(file_path),
                "name": str(name),
                "qualified_name": str(
                    function.get("qualified_name") or name
                ),
                "change_type": change_type,
            }

            key = (
                component["file_path"].casefold(),
                component["qualified_name"].casefold(),
                change_type,
            )

            if key not in seen:
                seen.add(key)
                changed_components.append(component)

    for change_type in ("added", "modified", "removed"):
        class_changes = (
            change_report.get("class_changes", {}).get(
                change_type, []
            )
        )

        for item in class_changes:
            if not isinstance(item, dict):
                continue

            class_info = item.get("class", item)

            if not isinstance(class_info, dict):
                continue

            class_name = (
                class_info.get("name")
                or item.get("name")
            )

            file_path = (
                item.get("file_path")
                or class_info.get("file_path")
            )

            if not class_name or not file_path:
                continue

            qualified_class_name = (
                class_info.get("qualified_name")
                or class_name
            )

            class_component = {
                "file_path": str(file_path),
                "name": str(class_name),
                "qualified_name": str(qualified_class_name),
                "change_type": change_type,
            }

            key = (
                class_component["file_path"].casefold(),
                class_component["qualified_name"].casefold(),
                change_type,
            )

            if key not in seen:
                seen.add(key)
                changed_components.append(class_component)

            method_changes = item.get("method_changes", {})

            if not isinstance(method_changes, dict):
                continue

            for method_change_type in (
                "added",
                "modified",
                "removed",
            ):
                methods = method_changes.get(
                    method_change_type, []
                )

                for method in methods:
                    if not isinstance(method, dict):
                        continue

                    method_name = method.get("name")

                    if not method_name:
                        continue

                    method_qualified_name = (
                        method.get("qualified_name")
                        or f"{qualified_class_name}.{method_name}"
                    )

                    method_component = {
                        "file_path": str(file_path),
                        "name": str(method_name),
                        "qualified_name": str(
                            method_qualified_name
                        ),
                        "change_type": method_change_type,
                    }

                    key = (
                        method_component["file_path"].casefold(),
                        method_component["qualified_name"].casefold(),
                        method_change_type,
                    )

                    if key not in seen:
                        seen.add(key)
                        changed_components.append(
                            method_component
                        )

    return changed_components


def _extract_baseline_components(
    dependency_graph: dict,
    repository_root: Path,
) -> list:
    """
    Extract current repository code components from the dependency graph.

    These components are used as source evidence when:
    - Performing initial repository analysis.
    - Comparing versions where no changes were detected.
    - Comparing versions where changed components have no usable
      source definitions.
    """

    code_types = {
        "function",
        "async_function",
        "method",
        "class",
    }

    components = []
    seen = set()

    repository_root = repository_root.resolve()

    for node in dependency_graph.get("nodes", []):
        if not isinstance(node, dict):
            continue

        if node.get("type") not in code_types:
            continue

        file_path = node.get("file_path")

        qualified_name = (
            node.get("qualified_name")
            or node.get("name")
        )

        if not file_path or not qualified_name:
            continue

        try:
            absolute_path = Path(file_path).resolve()
            relative_path = absolute_path.relative_to(
                repository_root
            )

        except (ValueError, OSError):
            continue

        if relative_path.suffix.lower() != ".py":
            continue

        key = (
            str(relative_path).casefold(),
            str(qualified_name).casefold(),
        )

        if key in seen:
            continue

        seen.add(key)

        components.append({
            "file_path": str(relative_path),
            "name": node.get("name") or qualified_name,
            "qualified_name": qualified_name,
            "change_type": "baseline",
        })

    return components


# ============================================================
# IMPACT ANALYSIS
# ============================================================

def _trace_version_impacts(
    changed_components: list,
    graph: dict,
    graph_change_type: str,
) -> dict:
    """
    Trace dependencies in the appropriate version graph.

    Added and modified components are traced in the current graph.
    Removed components are traced in the previous graph.
    """

    selected_changes = [
        {
            **component,
            "change_type": "modified",
        }
        for component in changed_components
        if component.get("change_type") == graph_change_type
    ]

    if not selected_changes:
        return {
            "success": True,
            "impacts": [],
            "unmatched_changes": [],
            "affected_files": [],
            "summary": {},
            "error": None,
        }

    result = analyze_change_impact(
        graph,
        selected_changes,
    )

    if not result.get("success"):
        raise DocumentationImpactError(
            result.get("error")
            or "Dependency impact analysis failed."
        )

    for impact in result.get("impacts", []):
        impact["change_type"] = graph_change_type

    return result


def _combine_impact_results(
    new_impact: dict,
    old_impact: dict,
    changed_components: list,
) -> dict:
    impacts = (
        new_impact.get("impacts", [])
        + old_impact.get("impacts", [])
    )

    unmatched_changes = (
        new_impact.get("unmatched_changes", [])
        + old_impact.get("unmatched_changes", [])
    )

    affected_files = {}

    for result in (new_impact, old_impact):
        for item in result.get("affected_files", []):
            path = item.get("file_path")

            if not path:
                continue

            affected_files.setdefault(
                path,
                {
                    "file_path": path,
                    "affected_components": [],
                    "total_affected": 0,
                },
            )

            affected_files[path][
                "affected_components"
            ].extend(
                item.get("affected_components", [])
            )

    combined_files = list(affected_files.values())

    for item in combined_files:
        item["total_affected"] = len(
            item["affected_components"]
        )

    return {
        "success": True,
        "impacts": impacts,
        "unmatched_changes": unmatched_changes,
        "affected_files": combined_files,
        "summary": {
            "total_changed_components": len(
                changed_components
            ),
            "successfully_traced": len(impacts),
            "unmatched_changes": len(unmatched_changes),
            "total_affected_files": len(combined_files),
            "total_affected_components": sum(
                item["total_affected"]
                for item in combined_files
            ),
        },
        "error": None,
    }


# ============================================================
# DOCUMENTATION CONTEXT
# ============================================================

def _documentation_analysis_content(analysis: dict) -> str:
    """
    Build documentation context from raw content and parsed sections.

    Supports documentation analyzers that expose:
    - analysis.content
    - analysis.sections
    - Both content and sections
    """

    content = analysis.get("content")
    parts = []

    if isinstance(content, str) and content.strip():
        parts.append(content.strip())

    sections = analysis.get("sections", [])

    if not isinstance(sections, list):
        sections = []

    seen_text = "\n".join(parts).casefold()

    for section in sections:
        if not isinstance(section, dict):
            continue

        heading = section.get("heading")
        section_content = section.get("content")

        section_parts = []

        if isinstance(heading, str) and heading.strip():
            heading = heading.strip()

            if heading.casefold() not in seen_text:
                section_parts.append(heading)

        if (
            isinstance(section_content, str)
            and section_content.strip()
            and section_content.strip().casefold() not in seen_text
        ):
            section_parts.append(section_content.strip())

        if section_parts:
            rendered = "\n".join(section_parts)
            parts.append(rendered)
            seen_text += "\n" + rendered.casefold()

    return "\n\n".join(parts)


def _extract_documentation_text(
    repository_analysis: dict,
) -> str:
    """
    Collect documentation files and their raw or structured content.
    """

    documentation_parts = []

    for file_info in repository_analysis.get("files", []):
        if not isinstance(file_info, dict):
            continue

        if file_info.get("file_type") != "documentation":
            continue

        analysis = file_info.get("analysis") or {}

        if not isinstance(analysis, dict):
            continue

        content = _documentation_analysis_content(analysis)

        if not content:
            continue

        file_path = file_info.get("path", "unknown")

        documentation_parts.append(
            f"\nDOCUMENTATION FILE: {file_path}\n"
            f"{content}\n"
        )

    return "\n".join(documentation_parts)


def _limit_documentation_context(
    repository_analysis: dict,
    max_chars: int,
) -> str:
    """
    Allocate the documentation context budget across files.

    Each original file is included at most once. The budget is
    distributed fairly so that one large file cannot consume the
    entire context before later documentation files are considered.
    """

    documentation_files = []

    for file_info in repository_analysis.get("files", []):
        if not isinstance(file_info, dict):
            continue

        if file_info.get("file_type") != "documentation":
            continue

        analysis = file_info.get("analysis") or {}

        if not isinstance(analysis, dict):
            continue

        content = _documentation_analysis_content(analysis)

        if not content:
            continue

        documentation_files.append({
            "path": str(file_info.get("path", "unknown")),
            "content": content,
        })

    if not documentation_files or max_chars <= 0:
        return ""

    # Reserve room for all file labels and separators.
    headers = [
        f"\nDOCUMENTATION FILE: {item['path']}\n"
        for item in documentation_files
    ]

    header_total = sum(len(header) for header in headers)

    # If headers alone exceed the limit, include as many as fit.
    if header_total >= max_chars:
        result = []
        remaining = max_chars

        for header in headers:
            if len(header) > remaining:
                break

            result.append(header)
            remaining -= len(header)

        return "".join(result)

    available_chars = max_chars - header_total
    file_count = len(documentation_files)

    base_budget = available_chars // file_count
    extra_budget = available_chars % file_count

    result = []
    remaining = max_chars

    for index, item in enumerate(documentation_files):
        header = headers[index]

        if len(header) > remaining:
            break

        result.append(header)
        remaining -= len(header)

        file_budget = base_budget

        if index < extra_budget:
            file_budget += 1

        # Do not exceed the remaining global budget.
        file_budget = min(file_budget, remaining)

        content = item["content"]

        if len(content) > file_budget:
            if file_budget > 0:
                marker = (
                    "\n[Documentation file truncated "
                    "to fit the AI context limit.]"
                )

                if file_budget > len(marker):
                    content = (
                        content[:file_budget - len(marker)]
                        + marker
                    )
                else:
                    content = content[:file_budget]
            else:
                content = ""

        else:
            content = content[:file_budget]

        result.append(content)
        remaining -= len(content)

    return "".join(result)


def _serialize_context(
    data: dict,
    max_chars: int,
) -> str:
    """Serialize context without cutting JSON or dropping file records.

    The previous implementation sliced the serialized JSON string at a
    fixed character boundary. That could both produce malformed JSON and
    remove every file appearing after the cutoff. Keep all metadata/file
    records and reduce only source excerpts when a bounded context is
    required. If metadata alone exceeds the budget, return valid JSON
    rather than silently omitting files.
    """

    payload = dict(data)

    def serialize(value: dict) -> str:
        return json.dumps(
            value,
            indent=2,
            ensure_ascii=False,
            default=str,
        )

    serialized = serialize(payload)
    if len(serialized) <= max_chars:
        return serialized

    # Preserve an explicit truncation notice for callers and tests while
    # keeping the serialized context valid JSON. The notice is metadata,
    # not a reason to discard later program-file records.
    payload["context_truncation_notice"] = (
        "Context truncated to fit the AI context budget; source excerpts "
        "may be shortened while file records and metadata are retained."
    )
    # Re-serialize immediately so the notice is retained even when the
    # payload has no program_file_evidence list to trigger excerpt trimming.
    serialized = serialize(payload)
    file_entries = payload.get("program_file_evidence")
    if isinstance(file_entries, list) and file_entries:
        original_lengths = [
            len(item.get("source_content", ""))
            if isinstance(item, dict)
            and isinstance(item.get("source_content", ""), str)
            else 0
            for item in file_entries
        ]
        total_source_chars = sum(original_lengths)
        overflow = len(serialized) - max_chars

        # First estimate a fair per-file excerpt budget. All file entries
        # and their metadata remain present, including unreadable files.
        available_source_chars = max(0, total_source_chars - overflow - 256)
        if total_source_chars:
            per_file_budget = available_source_chars // len(file_entries)
            remainder = available_source_chars % len(file_entries)
            for index, item in enumerate(file_entries):
                if not isinstance(item, dict):
                    continue
                content = item.get("source_content", "")
                if not isinstance(content, str):
                    continue
                budget = per_file_budget + (1 if index < remainder else 0)
                if len(content) > budget:
                    item["source_content"] = content[:budget]
                    item["source_truncated"] = True
            serialized = serialize(payload)

        # If still over budget, shrink every remaining excerpt equally.
        # Iterate because JSON escaping/metadata length affects final size.
        while len(serialized) > max_chars and total_source_chars:
            excess = len(serialized) - max_chars
            current_total = sum(
                len(item.get("source_content", ""))
                for item in file_entries
                if isinstance(item, dict)
                and isinstance(item.get("source_content", ""), str)
            )
            if current_total <= 0:
                break
            reduction = max(1, (excess // max(1, len(file_entries))) + 1)
            changed = False
            for item in file_entries:
                if not isinstance(item, dict):
                    continue
                content = item.get("source_content", "")
                if isinstance(content, str) and content:
                    new_length = max(0, len(content) - reduction)
                    item["source_content"] = content[:new_length]
                    item["source_truncated"] = True
                    changed = True
            if not changed:
                break
            serialized = serialize(payload)

    # Do not slice JSON. A valid, slightly larger context is safer than
    # a malformed payload that hides the later files from the model.
    return serialized


# ============================================================
# EXACT SOURCE EXTRACTION
# ============================================================

def _find_source_definition(
    syntax_tree: ast.Module,
    qualified_name: str,
):
    """
    Find a top-level function, async function, class, or class method.

    Returns None when the definition cannot be identified uniquely.
    """

    parts = qualified_name.split(".")

    if len(parts) == 1:
        matching_nodes = [
            node
            for node in syntax_tree.body
            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef,
                ),
            )
            and node.name == parts[0]
        ]

        return (
            matching_nodes[0]
            if len(matching_nodes) == 1
            else None
        )

    class_name = parts[-2]
    method_name = parts[-1]

    matching_classes = [
        node
        for node in syntax_tree.body
        if isinstance(node, ast.ClassDef)
        and node.name == class_name
    ]

    if len(matching_classes) != 1:
        return None

    matching_methods = [
        node
        for node in matching_classes[0].body
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        )
        and node.name == method_name
    ]

    if len(matching_methods) != 1:
        return None

    return matching_methods[0]


def _extract_component_source_context(
    changed_components: list,
    current_repository_path: str,
    previous_repository_path: str | None = None,
) -> list:
    """
    Extract exact Python source definitions for supplied components.

    Added, modified, and baseline components use the current repository.
    Removed components use the previous repository.

    Source evidence is never fabricated.
    """

    source_context = []

    current_root = Path(
        current_repository_path
    ).resolve()

    previous_root = (
        Path(previous_repository_path).resolve()
        if previous_repository_path
        else None
    )

    for component in changed_components:
        change_type = component.get("change_type")
        file_path = component.get("file_path")

        qualified_name = (
            component.get("qualified_name")
            or component.get("name")
        )

        if not file_path or not qualified_name:
            continue

        if change_type == "removed":
            if previous_root is None:
                source_context.append({
                    "component": qualified_name,
                    "file_path": file_path,
                    "change_type": change_type,
                    "source_code": None,
                    "source_status": (
                        "Previous repository unavailable."
                    ),
                })
                continue

            repository_root = previous_root

        else:
            repository_root = current_root

        relative_path = Path(file_path)

        if (
            relative_path.is_absolute()
            or ".." in relative_path.parts
        ):
            source_context.append({
                "component": qualified_name,
                "file_path": file_path,
                "change_type": change_type,
                "source_code": None,
                "source_status": "Unsafe source path.",
            })
            continue

        source_path = (
            repository_root / relative_path
        ).resolve()

        try:
            source_path.relative_to(repository_root)

        except ValueError:
            source_context.append({
                "component": qualified_name,
                "file_path": file_path,
                "change_type": change_type,
                "source_code": None,
                "source_status": (
                    "Source path is outside repository."
                ),
            })
            continue

        if (
            not source_path.is_file()
            or source_path.suffix.lower() != ".py"
        ):
            source_context.append({
                "component": qualified_name,
                "file_path": file_path,
                "change_type": change_type,
                "source_code": None,
                "source_status": (
                    "Python source file unavailable."
                ),
            })
            continue

        try:
            source = source_path.read_text(
                encoding="utf-8"
            )

            syntax_tree = ast.parse(source)

        except (OSError, UnicodeError, SyntaxError):
            source_context.append({
                "component": qualified_name,
                "file_path": file_path,
                "change_type": change_type,
                "source_code": None,
                "source_status": (
                    "Source could not be parsed."
                ),
            })
            continue

        source_node = _find_source_definition(
            syntax_tree,
            str(qualified_name),
        )

        if source_node is None:
            source_context.append({
                "component": qualified_name,
                "file_path": file_path,
                "change_type": change_type,
                "source_code": None,
                "source_status": (
                    "Component definition not found or ambiguous."
                ),
            })
            continue

        source_code = ast.get_source_segment(
            source,
            source_node,
        )

        source_context.append({
            "component": qualified_name,
            "file_path": file_path,
            "change_type": change_type,
            "source_code": source_code,
            "source_status": (
                "Exact source definition extracted."
                if source_code
                else "Source extraction returned no content."
            ),
        })

    return source_context


def _has_source_evidence(source_evidence: list) -> bool:
    return any(
        isinstance(item, dict)
        and isinstance(item.get("source_code"), str)
        and item["source_code"].strip()
        for item in source_evidence
    )


def _merge_source_targets(
    changed_components: list,
    baseline_components: list,
) -> list:
    """
    Keep changed components first, then add current baseline components
    that are not already represented.
    """

    merged = []
    seen = set()

    for component in (
        changed_components + baseline_components
    ):
        if not isinstance(component, dict):
            continue

        file_path = component.get("file_path")
        qualified_name = (
            component.get("qualified_name")
            or component.get("name")
        )

        if not file_path or not qualified_name:
            continue

        key = (
            str(file_path).replace("\\", "/").casefold(),
            str(qualified_name).casefold(),
        )

        if key in seen:
            continue

        seen.add(key)
        merged.append(component)

    return merged


# ============================================================
# AI CONTEXT BUILDING
# ============================================================

def _build_program_file_evidence(
    repository_analysis: dict,
) -> list:
    """Build an inventory and source-evidence record for every program file.

    A program file is identified from its discovered extension/file type,
    not from whether source analysis succeeded. This is important because
    unreadable, unsupported, or failed files must remain visible to the AI
    and to the review UI instead of silently disappearing.

    Source excerpts share a fair per-file budget. Metadata and inventory
    entries are retained even when the source excerpt has to be shortened.
    """
    source_extensions = {
        ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
        ".java", ".c", ".h", ".cpp", ".cc", ".cxx", ".hpp",
        ".hh", ".cs", ".go", ".rs", ".php", ".rb", ".swift",
        ".kt", ".kts", ".scala", ".vue", ".svelte",
    }

    program_files = []
    for file_info in repository_analysis.get("files", []):
        if not isinstance(file_info, dict):
            continue

        path_value = file_info.get("path") or file_info.get("file_path")
        if not isinstance(path_value, str) or not path_value.strip():
            continue

        file_type = str(file_info.get("file_type") or "").casefold()
        extension = Path(path_value).suffix.casefold()
        if file_type not in {"code", "source", "program", "programming"} and extension not in source_extensions:
            continue

        source_analysis = file_info.get("source_analysis")
        if not isinstance(source_analysis, dict):
            source_analysis = {}

        content = source_analysis.get("content")
        if not isinstance(content, str):
            content = ""

        line_count = source_analysis.get("line_count", 0)
        if not isinstance(line_count, int) or line_count < 0:
            line_count = 0

        analysis_status = file_info.get("analysis_status") or "not_analyzed"
        analysis_error = (
            file_info.get("analysis_error")
            or source_analysis.get("error")
        )
        language = source_analysis.get("language")
        if not language:
            language = {
                ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript JSX",
                ".ts": "TypeScript", ".tsx": "TypeScript JSX", ".java": "Java",
                ".c": "C", ".h": "C/C++ Header", ".cpp": "C++",
                ".cc": "C++", ".cxx": "C++", ".hpp": "C++ Header",
                ".cs": "C#", ".go": "Go", ".rs": "Rust", ".php": "PHP",
                ".rb": "Ruby", ".swift": "Swift", ".kt": "Kotlin",
                ".kts": "Kotlin", ".scala": "Scala", ".vue": "Vue",
                ".svelte": "Svelte", ".mjs": "JavaScript", ".cjs": "JavaScript",
            }.get(extension)

        program_files.append({
            "file_path": path_value.replace("\\", "/"),
            "language": language,
            "analysis_status": analysis_status,
            "analysis_error": analysis_error,
            "line_count": line_count,
            "source_available": bool(source_analysis.get("success") and content.strip()),
            "source_truncated": bool(source_analysis.get("truncated")),
            "source_content": content,
        })

    if not program_files:
        return []

    metadata_chars = sum(
        len(item["file_path"])
        + len(str(item["language"] or ""))
        + len(str(item["analysis_status"]))
        + len(str(item["analysis_error"] or ""))
        + 160
        for item in program_files
    )
    source_budget = max(0, MAX_PROGRAM_FILE_CONTEXT_CHARS - metadata_chars)

    # Give every file an equal first share. If some files have short or
    # unavailable source, redistribute the unused budget to larger files.
    remaining = source_budget
    active = [item for item in program_files if item["source_content"]]
    while active and remaining > 0:
        share = max(1, remaining // len(active))
        next_active = []
        consumed = 0
        for item in active:
            content = item["source_content"]
            current_length = len(content)
            allowance = min(current_length, share)
            if current_length > allowance:
                item["source_content"] = content[:allowance]
                item["source_truncated"] = True
                next_active.append(item)
            consumed += allowance
        remaining -= consumed
        if consumed == 0:
            break
        active = next_active

    return program_files


def _build_code_context(
    change_report: dict,
    changed_components: list,
    impact_analysis: dict,
    source_evidence: list | None = None,
    program_file_evidence: list | None = None,
    documentation_impact: dict | None = None,
) -> str:
    """Build one valid JSON context containing every AI evidence section.

    Keeping documentation impact data inside this object is essential:
    the suggestion generator parses program_file_evidence from code_changes
    to validate that Gemini returned coverage for every discovered file.
    Appending plain text after serialized JSON would make that inventory
    unreadable to the validator.
    """

    return _serialize_context(
        {
            "program_file_evidence": program_file_evidence or [],
            "source_evidence": source_evidence or [],
            "changed_components": changed_components,
            "version_changes": change_report,
            "dependency_impacts": impact_analysis,
            "documentation_impact": documentation_impact or {},
        },
        MAX_CODE_CONTEXT_CHARS,
    )


def _build_impact_context(
    documentation_impact: dict,
) -> str:
    return _serialize_context(
        documentation_impact,
        MAX_IMPACT_CONTEXT_CHARS,
    )


def _build_ai_fallback(
    error: GeminiGenerationError,
    program_file_evidence: list | None = None,
) -> dict:
    """Return an explicit AI failure while retaining every program file.

    Files are marked unable_to_assess rather than being represented as
    successfully reviewed or silently omitted when Gemini is unavailable.
    """

    program_file_coverage = []
    for item in program_file_evidence or []:
        if not isinstance(item, dict):
            continue
        path = item.get("file_path")
        if not isinstance(path, str) or not path.strip():
            continue
        program_file_coverage.append({
            "file_path": path,
            "analysis_status": str(item.get("analysis_status") or "not_analyzed"),
            "documentation_status": "unable_to_assess",
            "related_documentation": [],
            "finding": (
                "The program file was discovered and retained in the "
                "inventory, but its documentation could not be assessed "
                "because AI analysis was unavailable."
            ),
            "limitation": (
                "AI documentation analysis did not complete; no conclusion "
                "about documentation coverage can be made."
            ),
        })

    return {
        "code_analysis": {
            "summary": (
                "AI-generated code analysis is unavailable. "
                "Deterministic repository and version analysis "
                "is provided separately."
            ),
            "changed_components": [],
        },
        "documentation_analysis": {
            "summary": (
                "AI-generated documentation analysis could not "
                "be completed."
            ),
            "outdated_documentation": [],
            "missing_documentation": [],
        },
        "program_file_coverage": program_file_coverage,
        "suggested_updates": [],
        "limitations": [
            (
                "Gemini was unavailable or returned an unusable "
                "response. No AI documentation suggestions were "
                "generated."
            )
        ],
        "ai_status": "unavailable",
        "ai_error": (
            "AI analysis is temporarily unavailable. "
            "The deterministic repository analysis is still available."
        ),
    }


# ============================================================
# MAIN DOCUMENTATION ANALYSIS
# ============================================================

def analyze_repository_documentation(
    repository_path: str,
    previous_repository_path: str | None = None,
    previous_suggestions: list | None = None,
    target_suggestion: dict | None = None,
) -> dict:
    """
    Run repository-aware documentation analysis.

    Version comparison:
      1. Analyse current and previous repository versions.
      2. Compare functions and classes.
      3. Trace additions and modifications in the current graph.
      4. Trace removals in the previous graph.
      5. Map impacts to documentation.
      6. Build the Documentation Impact Graph.
      7. Benchmark version performance.
      8. Extract source evidence for AI analysis.
      9. Generate documentation suggestions.

    Baseline analysis:
      1. Analyse the current repository.
      2. Extract current code components.
      3. Map documentation against those components.
      4. Build the baseline Documentation Impact Graph.
      5. Extract source evidence.
      6. Generate documentation suggestions.

    Previous suggestions are supplied during regeneration so the
    generator can avoid repeating existing proposals.
    """

    current_root = _validate_repository_path(
        repository_path
    )

    previous_root = None

    if previous_repository_path is not None:
        previous_root = _validate_repository_path(
            previous_repository_path
        )

    try:
        # ----------------------------------------------------
        # 1. CURRENT REPOSITORY ANALYSIS
        # ----------------------------------------------------

        current_analysis = analyze_repository(
            str(current_root)
        )

        if (
            current_analysis.get("total_errors", 0) > 0
            and not current_analysis.get("files")
        ):
            raise DocumentationImpactError(
                "Current repository could not be analysed."
            )

        current_dependencies = resolve_repository_dependencies(
            str(current_root)
        )

        if not current_dependencies.get("success"):
            raise DocumentationImpactError(
                current_dependencies.get("error")
                or "Could not resolve current repository dependencies."
            )

        current_graph = build_dependency_graph(
            current_dependencies
        )

        if not current_graph.get("success"):
            raise DocumentationImpactError(
                "Could not build the current dependency graph."
            )

        # ----------------------------------------------------
        # 2. INITIAL RESULT STRUCTURES
        # ----------------------------------------------------

        change_report = {
            "function_changes": {
                "added": [],
                "modified": [],
                "removed": [],
            },
            "class_changes": {
                "added": [],
                "modified": [],
                "removed": [],
            },
            "summary": {},
        }

        changed_components = []

        impact_analysis = {
            "success": True,
            "impacts": [],
            "unmatched_changes": [],
            "affected_files": [],
            "summary": {},
            "error": None,
        }

        documentation_impact = {
            "success": True,
            "documentation_impacts": [],
            "documentation_sections": [],
            "unmatched_components": [],
            "summary": {
                "documentation_files_analyzed": 0,
                "sections_analyzed": 0,
                "impacted_sections": 0,
                "unimpacted_sections": 0,
                "documented_sections": 0,
                "components_matched": 0,
                "components_unmatched": 0,
            },
        }

        performance_analysis = None

        # ----------------------------------------------------
        # 3. VERSION COMPARISON
        # ----------------------------------------------------

        if previous_root is not None:

            previous_analysis = analyze_repository(
                str(previous_root)
            )

            previous_dependencies = (
                resolve_repository_dependencies(
                    str(previous_root)
                )
            )

            if not previous_dependencies.get("success"):
                raise DocumentationImpactError(
                    previous_dependencies.get("error")
                    or (
                        "Could not resolve previous repository "
                        "dependencies."
                    )
                )

            previous_graph = build_dependency_graph(
                previous_dependencies
            )

            if not previous_graph.get("success"):
                raise DocumentationImpactError(
                    "Could not build the previous dependency graph."
                )

            change_report = generate_code_change_report(
                previous_analysis,
                current_analysis,
            )

            changed_components = _extract_changed_components(
                change_report
            )

            new_impact = _trace_version_impacts(
                changed_components,
                current_graph,
                "added",
            )

            modified_impact = _trace_version_impacts(
                changed_components,
                current_graph,
                "modified",
            )

            removed_impact = _trace_version_impacts(
                changed_components,
                previous_graph,
                "removed",
            )

            new_and_modified = _combine_impact_results(
                new_impact,
                modified_impact,
                [
                    item
                    for item in changed_components
                    if item.get("change_type")
                    in {"added", "modified"}
                ],
            )

            impact_analysis = _combine_impact_results(
                new_and_modified,
                removed_impact,
                changed_components,
            )

            documentation_impact = map_documentation_impact(
                repository_analysis=current_analysis,
                impact_analysis=impact_analysis,
                dependency_graph=current_graph,
                change_report=change_report,
            )

            if not documentation_impact.get("success"):
                raise DocumentationImpactError(
                    "Documentation impact mapping failed."
                )

            performance_analysis = analyze_version_performance(
                previous_repository_path=str(previous_root),
                current_repository_path=str(current_root),
            )

        # ----------------------------------------------------
        # 4. BASELINE ANALYSIS
        # ----------------------------------------------------

        else:

            documentation_impact = map_documentation_impact(
                repository_analysis=current_analysis,
                impact_analysis=impact_analysis,
                dependency_graph=current_graph,
                change_report=change_report,
                baseline=True,
            )

            if not documentation_impact.get("success"):
                raise DocumentationImpactError(
                    "Baseline documentation mapping failed."
                )

        # ----------------------------------------------------
        # 5. DOCUMENTATION IMPACT GRAPH
        # ----------------------------------------------------

        documentation_impact_graph = (
            build_documentation_impact_graph(
                dependency_graph=current_graph,
                impact_analysis=impact_analysis,
                documentation_impact=documentation_impact,
            )
        )

        if not documentation_impact_graph.get("success"):
            validation = documentation_impact_graph.get(
                "validation", {}
            )

            errors = validation.get("errors", [])

            error_message = (
                "; ".join(errors)
                if errors
                else documentation_impact_graph.get("error")
                or "Documentation Impact Graph construction failed."
            )

            raise DocumentationImpactError(error_message)

        # ----------------------------------------------------
        # 6. DOCUMENTATION EXTRACTION
        # ----------------------------------------------------

        existing_documentation = _limit_documentation_context(
            current_analysis,
            MAX_DOCUMENTATION_CONTEXT_CHARS,
        )

        # ----------------------------------------------------
        # 7. SOURCE EVIDENCE TARGET SELECTION
        # ----------------------------------------------------

        baseline_components = _extract_baseline_components(
            dependency_graph=current_graph,
            repository_root=current_root,
        )

        # Changed components remain the first choice.
        source_targets = list(changed_components)

        # If no version changes were detected, use current
        # repository components as source evidence.
        #
        # This does not modify changed_components or the Impact Graph.
        if not source_targets:
            source_targets = baseline_components

        source_evidence = _extract_component_source_context(
            changed_components=source_targets,
            current_repository_path=str(current_root),
            previous_repository_path=(
                str(previous_root)
                if previous_root is not None
                else None
            ),
        )

        # If changed components exist but their source definitions
        # cannot be extracted, retry using current repository
        # components. Source code is never fabricated.
        if (
            not _has_source_evidence(source_evidence)
            and baseline_components
        ):
            fallback_targets = _merge_source_targets(
                changed_components,
                baseline_components,
            )

            fallback_evidence = (
                _extract_component_source_context(
                    changed_components=fallback_targets,
                    current_repository_path=str(current_root),
                    previous_repository_path=(
                        str(previous_root)
                        if previous_root is not None
                        else None
                    ),
                )
            )

            if _has_source_evidence(fallback_evidence):
                source_targets = fallback_targets
                source_evidence = fallback_evidence

        # ----------------------------------------------------
        # 8. BUILD AI CONTEXT
        # ----------------------------------------------------

        program_file_evidence = _build_program_file_evidence(
            current_analysis
        )

        combined_code_context = _build_code_context(
            change_report=change_report,
            changed_components=changed_components,
            impact_analysis=impact_analysis,
            source_evidence=source_evidence,
            program_file_evidence=program_file_evidence,
            documentation_impact=documentation_impact,
        )

        # ----------------------------------------------------
        # 9. GENERATE AI SUGGESTIONS
        # ----------------------------------------------------

        generation_kwargs = {
            "code_changes": combined_code_context,
            "existing_documentation": existing_documentation,
        }
        if previous_suggestions is not None:
            generation_kwargs["previous_suggestions"] = (
                previous_suggestions
            )

        if target_suggestion is not None:
            generation_kwargs["target_suggestion"] = (
                target_suggestion
            )

        if previous_suggestions is not None:
            generation_kwargs["previous_suggestions"] = (
                previous_suggestions
            )

        try:
            ai_analysis = generate_documentation_suggestions(
                **generation_kwargs
            )

            ai_status = "available"
            ai_error = None

        except GeminiGenerationError as error:
            # Preserve deterministic analysis when Gemini fails.
            ai_analysis = _build_ai_fallback(error, program_file_evidence)

            ai_status = "unavailable"
            ai_error = ai_analysis.get("ai_error")

        # ----------------------------------------------------
        # 10. RETURN COMPLETE ANALYSIS
        # ----------------------------------------------------

        return {
            "analysis": ai_analysis,
            "ai_status": ai_status,
            "ai_error": ai_error,
            "change_report": change_report,
            "changed_components": changed_components,
            "impact_analysis": impact_analysis,
            "documentation_impact": documentation_impact,
            "documentation_impact_graph": (
                documentation_impact_graph
            ),
            "performance_analysis": performance_analysis,
            "repository_analysis": {
                "repository_path": str(current_root),
                "total_files": current_analysis.get(
                    "total_files", 0
                ),
                "total_errors": current_analysis.get(
                    "total_errors", 0
                ),
                "total_analyzed_files": current_analysis.get(
                    "total_analyzed_files", 0
                ),
                "total_failed_files": current_analysis.get(
                    "total_failed_files", 0
                ),
                "errors": current_analysis.get(
                    "errors", []
                ),
                "program_files": [
                    {
                        "path": item.get("path"),
                        "file_type": item.get("file_type"),
                        "analysis_status": item.get(
                            "analysis_status", "not_analyzed"
                        ),
                        "analysis_error": item.get("analysis_error")
                        or (item.get("source_analysis") or {}).get("error"),
                        "language": (
                            item.get("source_analysis") or {}
                        ).get("language"),
                        "line_count": (
                            item.get("source_analysis") or {}
                        ).get("line_count", 0),
                        "source_available": bool(
                            (item.get("source_analysis") or {}).get("success")
                        ),
                        "source_truncated": (
                            item.get("source_analysis") or {}
                        ).get("truncated", False),
                    }
                    for item in current_analysis.get("files", [])
                    if isinstance(item, dict)
                    and (
                        str(item.get("file_type") or "").casefold()
                        in {"code", "source", "program", "programming"}
                        or Path(str(item.get("path") or "")).suffix.casefold()
                        in {
                            ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
                            ".java", ".c", ".h", ".cpp", ".cc", ".cxx", ".hpp",
                            ".hh", ".cs", ".go", ".rs", ".php", ".rb", ".swift",
                            ".kt", ".kts", ".scala", ".vue", ".svelte",
                        }
                    )
                ],
            },
            "dependency_graph_summary": current_graph.get(
                "summary", {}
            ),
            "ai_context_summary": {
                "changed_components": len(
                    changed_components
                ),
                "baseline_components_available": len(
                    baseline_components
                ),
                "source_targets_used": len(
                    source_targets
                ),
                "source_definitions_extracted": sum(
                    1
                    for item in source_evidence
                    if item.get("source_code")
                ),
                "program_files_included": len(
                    program_file_evidence
                ),
                "program_files_with_source": sum(
                    1
                    for item in program_file_evidence
                    if item.get("source_available")
                ),
                "documentation_characters": len(
                    existing_documentation
                ),
                "previous_suggestions_supplied": len(
                    previous_suggestions or []
                ),
            },
        }

    except DocumentationImpactError:
        raise

    except (ValueError, OSError) as error:
        raise DocumentationImpactError(
            f"Repository documentation analysis failed: {error}"
        ) from error
