
def compare_functions(old_functions: list, new_functions: list) -> dict:

    old_map = {
        function["name"]: function
        for function in old_functions
    }

    new_map = {
        function["name"]: function
        for function in new_functions
    }

    old_names = set(old_map.keys())
    new_names = set(new_map.keys())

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
        old_names & new_names
        - {
            item["name"]
            for item in modified
        }
    )

    return {
        "added": added,
        "removed": removed,
        "modified": modified,
        "unchanged": unchanged,
    }
