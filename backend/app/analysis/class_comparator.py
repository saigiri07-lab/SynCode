
def compare_classes(old_classes: list, new_classes: list) -> dict:

    old_map = {
        class_info["name"]: class_info
        for class_info in old_classes
    }

    new_map = {
        class_info["name"]: class_info
        for class_info in new_classes
    }

    old_names = set(old_map)
    new_names = set(new_map)

    added = [
        new_map[name]
        for name in sorted(new_names - old_names)
    ]

    removed = [
        old_map[name]
        for name in sorted(old_names - new_names)
    ]

    modified = []
    unchanged = []

    for name in sorted(old_names & new_names):

        old_class = old_map[name]
        new_class = new_map[name]

        old_methods = old_class.get("methods", [])
        new_methods = new_class.get("methods", [])

        method_changes = compare_methods(old_methods, new_methods)

        class_details_changed = (
            old_class.get("docstring") != new_class.get("docstring")
        )

        if (
            method_changes["added"]
            or method_changes["removed"]
            or method_changes["modified"]
            or class_details_changed
        ):
            modified.append({
                "name": name,
                "method_changes": method_changes,
                "docstring_changed": class_details_changed,
            })

        else:
            unchanged.append(name)

    return {
        "added": added,
        "removed": removed,
        "modified": modified,
        "unchanged": unchanged,
    }


def compare_methods(old_methods: list, new_methods: list) -> dict:

    old_map = {
        method["name"]: method
        for method in old_methods
    }

    new_map = {
        method["name"]: method
        for method in new_methods
    }

    old_names = set(old_map)
    new_names = set(new_map)

    added = [
        new_map[name]
        for name in sorted(new_names - old_names)
    ]

    removed = [
        old_map[name]
        for name in sorted(old_names - new_names)
    ]

    modified = []

    for name in sorted(old_names & new_names):

        if old_map[name] != new_map[name]:

            modified.append({
                "name": name,
                "old": old_map[name],
                "new": new_map[name],
            })

    unchanged = sorted(
        (old_names & new_names)
        - {method["name"] for method in modified}
    )

    return {
        "added": added,
        "removed": removed,
        "modified": modified,
        "unchanged": unchanged,
    }
