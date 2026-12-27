
def compare_repository_versions(
    old_version: dict,
    new_version: dict
) -> dict:

    old_files = {
        file["path"]: file
        for file in old_version["files"]
    }

    new_files = {
        file["path"]: file
        for file in new_version["files"]
    }

    old_paths = set(old_files.keys())
    new_paths = set(new_files.keys())

    added_files = sorted(new_paths - old_paths)
    removed_files = sorted(old_paths - new_paths)
    common_files = sorted(old_paths & new_paths)

    unchanged_files = []
    modified_files = []

    for file_path in common_files:

        old_file = old_files[file_path]
        new_file = new_files[file_path]

        old_analysis = old_file.get("analysis")
        new_analysis = new_file.get("analysis")

        if (
            old_file["file_type"] == new_file["file_type"]
            and old_analysis == new_analysis
            and old_file["size"] == new_file["size"]
        ):
            unchanged_files.append(file_path)

        else:
            modified_files.append(file_path)

    return {
        "summary": {
            "total_old_files": len(old_files),
            "total_new_files": len(new_files),
            "added": len(added_files),
            "removed": len(removed_files),
            "modified": len(modified_files),
            "unchanged": len(unchanged_files),
        },
        "added_files": added_files,
        "removed_files": removed_files,
        "modified_files": modified_files,
        "unchanged_files": unchanged_files,
    }
