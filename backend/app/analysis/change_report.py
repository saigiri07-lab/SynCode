
from app.analysis.version_comparator import compare_repository_versions
from app.analysis.function_comparator import compare_functions
from app.analysis.class_comparator import compare_classes


def get_analysis(file_info: dict) -> dict:
    analysis = file_info.get("analysis")

    return analysis if isinstance(analysis, dict) else {}


def generate_code_change_report(
    old_version: dict,
    new_version: dict
) -> dict:

    file_comparison = compare_repository_versions(
        old_version,
        new_version
    )

    old_files = {
        file["path"]: file
        for file in old_version["files"]
    }

    new_files = {
        file["path"]: file
        for file in new_version["files"]
    }

    all_paths = sorted(set(old_files) | set(new_files))

    added_functions = []
    removed_functions = []
    modified_functions = []

    added_classes = []
    removed_classes = []
    modified_classes = []

    for file_path in all_paths:

        old_file = old_files.get(file_path)
        new_file = new_files.get(file_path)

        old_analysis = get_analysis(old_file) if old_file else {}
        new_analysis = get_analysis(new_file) if new_file else {}

        old_functions = old_analysis.get("functions", [])
        new_functions = new_analysis.get("functions", [])

        function_changes = compare_functions(
            old_functions,
            new_functions
        )

        for function in function_changes["added"]:
            added_functions.append({
                "file_path": file_path,
                "function": function,
            })

        for function in function_changes["removed"]:
            removed_functions.append({
                "file_path": file_path,
                "function": function,
            })

        for function in function_changes["modified"]:
            modified_functions.append({
                "file_path": file_path,
                **function,
            })

        old_classes = old_analysis.get("classes", [])
        new_classes = new_analysis.get("classes", [])

        class_changes = compare_classes(
            old_classes,
            new_classes
        )

        for class_info in class_changes["added"]:
            added_classes.append({
                "file_path": file_path,
                "class": class_info,
            })

        for class_info in class_changes["removed"]:
            removed_classes.append({
                "file_path": file_path,
                "class": class_info,
            })

        for class_info in class_changes["modified"]:
            modified_classes.append({
                "file_path": file_path,
                **class_info,
            })

    return {
        "file_changes": file_comparison,

        "function_changes": {
            "added": added_functions,
            "removed": removed_functions,
            "modified": modified_functions,
            "total_added": len(added_functions),
            "total_removed": len(removed_functions),
            "total_modified": len(modified_functions),
        },

        "class_changes": {
            "added": added_classes,
            "removed": removed_classes,
            "modified": modified_classes,
            "total_added": len(added_classes),
            "total_removed": len(removed_classes),
            "total_modified": len(modified_classes),
        },

        "summary": {
            "files_added": file_comparison["summary"]["added"],
            "files_removed": file_comparison["summary"]["removed"],
            "files_modified": file_comparison["summary"]["modified"],
            "functions_added": len(added_functions),
            "functions_removed": len(removed_functions),
            "functions_modified": len(modified_functions),
            "classes_added": len(added_classes),
            "classes_removed": len(removed_classes),
            "classes_modified": len(modified_classes),
        },
    }
