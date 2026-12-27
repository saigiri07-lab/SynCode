
import ast
from pathlib import Path

from app.analysis.dependency_analyzer import (
    analyze_python_dependencies,
)


def _module_name(file_path: Path, repository_root: Path) -> str:
    relative_path = file_path.relative_to(repository_root)
    parts = list(relative_path.parts)

    if parts[-1] == "__init__.py":
        parts = parts[:-1]
    else:
        parts[-1] = file_path.stem

    return ".".join(parts)


def _resolve_import_module(
    module: str | None,
    level: int,
    current_module: str,
) -> str | None:

    if level == 0:
        return module

    current_parts = current_module.split(".")
    package_parts = current_parts[:-1]

    remove_count = level - 1

    if remove_count > len(package_parts):
        return None

    if remove_count:
        package_parts = package_parts[:-remove_count]

    if module:
        package_parts.extend(module.split("."))

    return ".".join(package_parts)


def _get_import_bindings(import_record: dict) -> list:

    import_type = import_record["type"]
    module = import_record["module"]
    imported_name = import_record["imported_name"]
    alias = import_record["alias"]

    if import_type == "import":

        binding = alias or module.split(".")[0]

        return [{
            "local_name": binding,
            "module": module if alias else binding,
            "imported_name": None,
        }]

    if imported_name == "*":

        return [{
            "local_name": "*",
            "module": module,
            "imported_name": "*",
        }]

    return [{
        "local_name": alias or imported_name,
        "module": module,
        "imported_name": imported_name,
    }]


def resolve_repository_dependencies(repository_path: str) -> dict:

    root = Path(repository_path).resolve()

    if not root.exists():
        return {
            "success": False,
            "repository_path": str(root),
            "modules": {},
            "files": {},
            "import_dependencies": [],
            "call_dependencies": [],
            "error": "Repository path does not exist.",
        }

    if not root.is_dir():
        return {
            "success": False,
            "repository_path": str(root),
            "modules": {},
            "files": {},
            "import_dependencies": [],
            "call_dependencies": [],
            "error": "Repository path must be a directory.",
        }

    python_files = sorted(
        path
        for path in root.rglob("*.py")
        if not any(
            part in {
                ".git",
                ".venv",
                "venv",
                "__pycache__",
                "site-packages",
            }
            for part in path.parts
        )
    )

    modules = {}
    files = {}
    import_dependencies = []
    call_dependencies = []

    for file_path in python_files:
        module_name = _module_name(file_path, root)
        modules[module_name] = str(file_path)

    for file_path in python_files:

        module_name = _module_name(file_path, root)

        try:
            source_code = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:

            files[str(file_path)] = {
                "module": module_name,
                "success": False,
                "error": str(error),
                "definitions": [],
                "imports": [],
                "calls": [],
            }

            continue

        analysis = analyze_python_dependencies(
            source_code,
            file_path=str(file_path),
        )

        if not analysis["success"]:

            files[str(file_path)] = {
                "module": module_name,
                "success": False,
                "error": analysis["error"],
                "definitions": [],
                "imports": [],
                "calls": [],
            }

            continue

        definitions = analysis["definitions"]

        files[str(file_path)] = {
            "module": module_name,
            "success": True,
            "definitions": definitions,
            "imports": analysis["imports"],
            "calls": analysis["calls"],
        }

        import_bindings = {}

        for import_record in analysis["imports"]:

            resolved_module = _resolve_import_module(
                import_record["module"],
                import_record["level"],
                module_name,
            )

            if not resolved_module:
                continue

            bindings = _get_import_bindings({
                **import_record,
                "module": resolved_module,
            })

            for binding in bindings:

                target_module = binding["module"]

                target_file = modules.get(target_module)

                if target_file is None:
                    target_file = modules.get(resolved_module)

                is_resolved = target_file is not None

                import_dependencies.append({
                    "source_file": str(file_path),
                    "source_module": module_name,
                    "target_file": target_file,
                    "target_module": resolved_module,
                    "imported_name": binding["imported_name"],
                    "local_name": binding["local_name"],
                    "line_number": import_record["line_number"],
                    "relationship": "imports",
                    "resolution_status": (
                        "resolved" if is_resolved else "unresolved"
                    ),
                })

                import_bindings[binding["local_name"]] = {
                    "module": resolved_module,
                    "imported_name": binding["imported_name"],
                    "target_file": target_file,
                }

        local_definitions = {
            definition["name"]: definition
            for definition in definitions
            if definition["kind"] in {
                "function",
                "async_function",
                "method",
            }
        }

        for call in analysis["calls"]:

            callee = call["callee"]

            target_file = None
            target_module = None
            target_component = None
            resolution_status = "unresolved"

            if "." not in callee and callee in local_definitions:

                target_file = str(file_path)
                target_module = module_name

                target_component = local_definitions[
                    callee
                ]["qualified_name"]

                resolution_status = "resolved"

            else:

                first_part = callee.split(".")[0]
                binding = import_bindings.get(first_part)

                if binding and binding["target_file"]:

                    target_file = binding["target_file"]
                    target_module = binding["module"]

                    if binding["imported_name"]:

                        remaining = callee.split(".")[1:]

                        target_component = ".".join(
                            [binding["imported_name"]] + remaining
                        )

                    else:

                        remaining = callee.split(".")[1:]
                        target_component = ".".join(remaining) or None

                    resolution_status = "resolved"

            call_dependencies.append({
                "source_file": str(file_path),
                "source_module": module_name,
                "source_component": call["caller"],
                "target_file": target_file,
                "target_module": target_module,
                "target_component": target_component,
                "callee": callee,
                "line_number": call["line_number"],
                "relationship": "calls",
                "resolution_status": resolution_status,
            })

    resolved_imports = sum(
        item["resolution_status"] == "resolved"
        for item in import_dependencies
    )

    resolved_calls = sum(
        item["resolution_status"] == "resolved"
        for item in call_dependencies
    )

    return {
        "success": True,
        "repository_path": str(root),
        "modules": modules,
        "files": files,
        "import_dependencies": import_dependencies,
        "call_dependencies": call_dependencies,
        "summary": {
            "total_python_files": len(python_files),
            "total_import_dependencies": len(import_dependencies),
            "resolved_import_dependencies": resolved_imports,
            "unresolved_import_dependencies": (
                len(import_dependencies) - resolved_imports
            ),
            "total_call_dependencies": len(call_dependencies),
            "resolved_call_dependencies": resolved_calls,
            "unresolved_call_dependencies": (
                len(call_dependencies) - resolved_calls
            ),
        },
        "error": None,
    }
