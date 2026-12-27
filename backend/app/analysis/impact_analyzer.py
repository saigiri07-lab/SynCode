import os
from collections import defaultdict

from app.analysis.dependency_graph import get_transitive_dependants


def _normalize_path(path: str) -> str:
    """Normalize paths for cross-platform comparison."""

    return (
        os.path.normpath(str(path or ""))
        .replace("\\", "/")
        .strip("/")
        .casefold()
    )


def _paths_match(graph_path: str, change_path: str) -> bool:
    """Match absolute graph paths against repository-relative paths."""

    graph_path = _normalize_path(graph_path)
    change_path = _normalize_path(change_path)

    if not graph_path or not change_path:
        return False

    return (
        graph_path == change_path
        or graph_path.endswith("/" + change_path)
        or change_path.endswith("/" + graph_path)
    )


def _find_changed_node(graph: dict, change: dict) -> dict:
    """Match a change-report entry to a graph component."""

    file_path = change.get("file_path")
    qualified_name = change.get("qualified_name")
    name = change.get("name")

    candidates = [
        node
        for node in graph["nodes"]
        if node.get("type") in {
            "function",
            "async_function",
            "method",
            "class",
        }
        and _paths_match(node.get("file_path"), file_path)
    ]

    if qualified_name:
        matches = [
            node for node in candidates
            if node.get("qualified_name") == qualified_name
        ]

        if len(matches) == 1:
            return {"status": "matched", "node": matches[0]}

    if name:
        matches = [
            node for node in candidates
            if node.get("name") == name
        ]

        if len(matches) == 1:
            return {"status": "matched", "node": matches[0]}

        if len(matches) > 1:
            return {
                "status": "ambiguous",
                "candidates": matches,
            }

    return {
        "status": "not_found",
        "candidates": [],
    }


def _get_relative_file_path(
    file_path: str,
    repository_path: str | None,
) -> str:
    """Return a repository-relative path when the root is available."""

    if not file_path:
        return file_path

    if not repository_path:
        return file_path

    try:
        return os.path.relpath(
            file_path,
            repository_path,
        ).replace("\\", "/")
    except (ValueError, OSError):
        return file_path.replace("\\", "/")


def analyze_change_impact(
    graph: dict,
    changed_components: list,
) -> dict:
    """Trace direct and indirect impacts of changed components."""

    if not graph.get("success"):
        return {
            "success": False,
            "impacts": [],
            "unmatched_changes": [],
            "error": "Invalid dependency graph.",
        }

    impacts = []
    unmatched_changes = []

    affected_files = defaultdict(list)
    affected_components = {}

    repository_path = graph.get("repository_path")

    for change in changed_components:

        match = _find_changed_node(graph, change)

        if match["status"] != "matched":
            unmatched_changes.append({
                "change": change,
                "reason": match["status"],
                "candidates": [
                    candidate["id"]
                    for candidate in match.get("candidates", [])
                ],
            })
            continue

        changed_node = match["node"]

        if change.get("change_type") in {"added", "removed"}:
            impacts.append({
                "changed_component": changed_node,
                "change_type": change.get("change_type"),
                "direct_dependants": [],
                "indirect_dependants": [],
                "total_affected": 0,
                "note": (
                    "Dependency tracing for added or removed "
                    "components requires comparison with the "
                    "other repository version."
                ),
            })
            continue

        result = get_transitive_dependants(
            graph,
            changed_node["id"],
        )

        if not result["success"]:
            unmatched_changes.append({
                "change": change,
                "reason": "impact_traversal_failed",
            })
            continue

        direct = []
        indirect = []

        for dependant in result["dependants"]:

            item = {
                "node": dependant["node"],
                "depth": dependant["depth"],
                "relationship": dependant["relationship"],
                "evidence": dependant["evidence"],
                "path": dependant.get("path", []),
                "path_nodes": dependant.get("path_nodes", []),
                "path_evidence": dependant.get("path_evidence", []),
            }

            if dependant["depth"] == 1:
                direct.append(item)
            else:
                indirect.append(item)

            node_id = dependant["node"]["id"]
            affected_components[node_id] = dependant["node"]

            absolute_path = dependant["node"].get("file_path")

            if absolute_path:
                relative_path = _get_relative_file_path(
                    absolute_path,
                    repository_path,
                )

                affected_files[relative_path].append({
                    "component": (
                        dependant["node"]["qualified_name"]
                        if "qualified_name" in dependant["node"]
                        else dependant["node"].get("name")
                    ),
                    "depth": dependant["depth"],
                    "relationship": dependant["relationship"],
                })

        impacts.append({
            "changed_component": changed_node,
            "change_type": change.get("change_type", "modified"),
            "direct_dependants": direct,
            "indirect_dependants": indirect,
            "total_affected": len(direct) + len(indirect),
        })

    files = [
        {
            "file_path": file_path,
            "affected_components": components,
            "total_affected": len(components),
        }
        for file_path, components in affected_files.items()
    ]

    return {
        "success": True,
        "impacts": impacts,
        "unmatched_changes": unmatched_changes,
        "affected_files": files,
        "summary": {
            "total_changed_components": len(changed_components),
            "successfully_traced": len(impacts),
            "unmatched_changes": len(unmatched_changes),
            "total_affected_components": len(affected_components),
            "total_affected_files": len(files),
            "direct_impacts": sum(
                len(item["direct_dependants"])
                for item in impacts
            ),
            "indirect_impacts": sum(
                len(item["indirect_dependants"])
                for item in impacts
            ),
        },
        "error": None,
    }