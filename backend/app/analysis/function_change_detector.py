
from app.analysis.function_comparator import compare_functions


def detect_function_changes(old_version: dict, new_version: dict) -> dict:

    old_files = {
        file["path"]: file
        for file in old_version["files"]
    }

    new_files = {
        file["path"]: file
        for file in new_version["files"]
    }

    added_functions = []
    removed_functions = []

    all_paths = sorted(set(old_files) | set(new_files))

    for file_path in all_paths:

        old_file = old_files.get(file_path)
        new_file = new_files.get(file_path)

        old_functions = (
            old_file.get("analysis", {}).get("functions", [])
            if old_file else []
        )

        new_functions = (
            new_file.get("analysis", {}).get("functions", [])
            if new_file else []
        )

        if old_file is None:
            added_functions.extend(
                {
                    "file_path": file_path,
                    "function": function,
                }
                for function in new_functions
            )

        elif new_file is None:
            removed_functions.extend(
                {
                    "file_path": file_path,
                    "function": function,
                }
                for function in old_functions
            )

        else:
            result = compare_functions(old_functions, new_functions)

            added_functions.extend(
                {
                    "file_path": file_path,
                    "function": function,
                }
                for function in result["added"]
            )

            removed_functions.extend(
                {
                    "file_path": file_path,
                    "function": function,
                }
                for function in result["removed"]
            )

    return {
        "added_functions": added_functions,
        "removed_functions": removed_functions,
        "total_added": len(added_functions),
        "total_removed": len(removed_functions),
    }
