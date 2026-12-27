from pathlib import Path

from app.analysis.repository_scanner import discover_repository_files
from app.analysis.file_classifier import classify_file
from app.analysis.python_parser import parse_python_file
from app.analysis.code_extractor import extract_code_structure
from app.analysis.documentation_extractor import extract_documentation


# Source files that can be supplied to the documentation analysis.
# Python continues to use the existing AST-based analysis.
SOURCE_LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript JSX",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript JSX",
    ".java": "Java",
    ".c": "C",
    ".h": "C/C++ Header",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++ Header",
    ".hh": "C++ Header",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".php": "PHP",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".scala": "Scala",
    ".vue": "Vue",
    ".svelte": "Svelte",
}

# Prevent a single large source file from consuming excessive memory
# when preparing the repository analysis result.
MAX_SOURCE_ANALYSIS_CHARS = 30000


def _extract_source_analysis(absolute_path: Path, extension: str) -> dict:
    """
    Read a supported program file and retain its source as evidence.

    The original source is never modified. Large files are explicitly
    marked as truncated so later AI analysis does not mistake partial
    content for the complete implementation.
    """

    language = SOURCE_LANGUAGES.get(extension)

    if not language:
        return {
            "success": False,
            "language": None,
            "content": None,
            "line_count": 0,
            "truncated": False,
            "error": "Unsupported source file type.",
        }

    try:
        source_code = absolute_path.read_text(encoding="utf-8")

    except (OSError, UnicodeError) as error:
        return {
            "success": False,
            "language": language,
            "content": None,
            "line_count": 0,
            "truncated": False,
            "error": str(error),
        }

    line_count = len(source_code.splitlines())
    truncated = len(source_code) > MAX_SOURCE_ANALYSIS_CHARS

    if truncated:
        source_code = source_code[:MAX_SOURCE_ANALYSIS_CHARS]

    return {
        "success": True,
        "language": language,
        "content": source_code,
        "line_count": line_count,
        "truncated": truncated,
        "error": None,
    }


def analyze_repository(repository_path: str) -> dict:
    root = Path(repository_path).resolve()

    discovered_files = discover_repository_files(str(root))

    analyzed_files = []
    errors = []

    for file_info in discovered_files:
        relative_path = file_info["path"]
        absolute_path = root / relative_path
        extension = file_info.get("extension", "").lower()

        file_type = classify_file(relative_path)

        analysis_result = {
            **file_info,
            "file_type": file_type,
            "analysis": None,
            "analysis_status": "not_analyzed",
            "analysis_error": None,
            "source_analysis": None,
        }

        # ----------------------------------------------------
        # PYTHON SOURCE ANALYSIS
        # ----------------------------------------------------

        if extension == ".py":
            result = parse_python_file(str(absolute_path))

            if result["success"]:
                analysis_result["analysis"] = (
                    extract_code_structure(result["tree"])
                )
                analysis_result["analysis_status"] = "analyzed"

            else:
                analysis_result["analysis_status"] = "failed"
                analysis_result["analysis_error"] = result["error"]

                errors.append({
                    "file_path": relative_path,
                    "error": result["error"],
                })

            # Preserve the actual source text as evidence for
            # file-specific documentation analysis.
            source_result = _extract_source_analysis(
                absolute_path,
                extension,
            )

            analysis_result["source_analysis"] = source_result

            if not source_result["success"]:
                analysis_result["analysis_status"] = "failed"
                analysis_result["analysis_error"] = (
                    source_result["error"]
                )

                errors.append({
                    "file_path": relative_path,
                    "error": source_result["error"],
                })

        # ----------------------------------------------------
        # OTHER PROGRAMMING LANGUAGE ANALYSIS
        # ----------------------------------------------------

        elif extension in SOURCE_LANGUAGES:
            source_result = _extract_source_analysis(
                absolute_path,
                extension,
            )

            analysis_result["source_analysis"] = source_result

            if source_result["success"]:
                analysis_result["analysis"] = {
                    "language": source_result["language"],
                    "line_count": source_result["line_count"],
                    "source_available": True,
                    "source_truncated": source_result["truncated"],
                }

                analysis_result["analysis_status"] = "analyzed"

            else:
                analysis_result["analysis_status"] = "failed"
                analysis_result["analysis_error"] = (
                    source_result["error"]
                )

                errors.append({
                    "file_path": relative_path,
                    "error": source_result["error"],
                })

        # ----------------------------------------------------
        # DOCUMENTATION ANALYSIS
        # ----------------------------------------------------

        elif file_type == "documentation":
            result = extract_documentation(str(absolute_path))

            if result["success"]:
                analysis_result["analysis"] = {
                    "content": result["content"],
                    "headings": result["headings"],
                    "paragraphs": result["paragraphs"],
                    "paragraph_details": result["paragraph_details"],
                    "sections": result["sections"],
                }

                analysis_result["analysis_status"] = "analyzed"

            else:
                analysis_result["analysis_status"] = "failed"
                analysis_result["analysis_error"] = result["error"]

                errors.append({
                    "file_path": relative_path,
                    "error": result["error"],
                })

        # ----------------------------------------------------
        # OTHER REPOSITORY FILES
        # ----------------------------------------------------

        else:
            # Keep non-program files in the repository inventory.
            # They are not falsely marked as source-code analysed.
            analysis_result["analysis_status"] = "not_applicable"

        analyzed_files.append(analysis_result)

    return {
        "repository_path": str(root),
        "total_files": len(analyzed_files),
        "files": analyzed_files,
        "errors": errors,
        "total_errors": len(errors),
        "total_analyzed_files": sum(
            1
            for item in analyzed_files
            if item["analysis_status"] == "analyzed"
        ),
        "total_failed_files": sum(
            1
            for item in analyzed_files
            if item["analysis_status"] == "failed"
        ),
    }