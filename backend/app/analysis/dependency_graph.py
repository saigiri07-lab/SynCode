
from collections import deque


def build_dependency_graph(dependency_data: dict) -> dict:
    """
    Build a directed repository dependency graph.

    Edge direction:
        Dependent component -> Dependency

    Example:
        main.process -> pricing.calculate_price
    """

    if not dependency_data.get("success"):
        return {
            "success": False,
            "nodes": [],
            "edges": [],
            "error": "Dependency analysis was unsuccessful.",
        }

    nodes = {}
    edges = []

    def add_node(node_id, node_type, **metadata):
        if node_id not in nodes:
            nodes[node_id] = {
                "id": node_id,
                "type": node_type,
                **metadata,
            }

    for file_path, file_data in dependency_data["files"].items():

        module = file_data["module"]

        add_node(
            f"file:{file_path}",
            "file",
            file_path=file_path,
            module=module,
        )

        add_node(
            f"module:{module}",
            "module",
            module=module,
            file_path=file_path,
        )

        for definition in file_data.get("definitions", []):

            component_id = (
                f"component:{file_path}::"
                f"{definition['qualified_name']}"
            )

            add_node(
                component_id,
                definition["kind"],
                name=definition["name"],
                qualified_name=definition["qualified_name"],
                file_path=file_path,
                module=module,
                line_number=definition["line_number"],
                end_line_number=definition.get("end_line_number"),
            )

    for dependency in dependency_data.get(
        "import_dependencies", []
    ):

        source_id = f"module:{dependency['source_module']}"

        target_module = dependency["target_module"]
        target_id = f"module:{target_module}"

        if dependency["target_file"] is not None:
            add_node(
                target_id,
                "module",
                module=target_module,
                file_path=dependency["target_file"],
            )

        edges.append({
            "source": source_id,
            "target": target_id,
            "type": "imports",
            "line_number": dependency["line_number"],
            "source_file": dependency["source_file"],
            "target_file": dependency["target_file"],
            "resolution_status": dependency["resolution_status"],
            "imported_name": dependency["imported_name"],
            "local_name": dependency["local_name"],
        })

    for dependency in dependency_data.get(
        "call_dependencies", []
    ):

        source_file = dependency["source_file"]
        source_component = dependency["source_component"]

        source_id = (
            f"component:{source_file}::{source_component}"
        )

        if dependency["target_file"] is not None:

            target_file = dependency["target_file"]
            target_component = dependency["target_component"]

            if target_component:
                target_id = (
                    f"component:{target_file}::{target_component}"
                )
            else:
                target_id = f"module:{dependency['target_module']}"

        else:
            target_id = f"external:{dependency['callee']}"

            add_node(
                target_id,
                "external",
                name=dependency["callee"],
            )

        edges.append({
            "source": source_id,
            "target": target_id,
            "type": "calls",
            "line_number": dependency["line_number"],
            "source_file": source_file,
            "target_file": dependency["target_file"],
            "resolution_status": dependency["resolution_status"],
            "callee": dependency["callee"],
        })

    return {
        "success": True,
        "repository_path": dependency_data.get("repository_path"),
        "nodes": list(nodes.values()),
        "edges": edges,
        "summary": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "import_edges": sum(
                edge["type"] == "imports" for edge in edges
            ),
            "call_edges": sum(
                edge["type"] == "calls" for edge in edges
            ),
            "resolved_edges": sum(
                edge["resolution_status"] == "resolved"
                for edge in edges
            ),
            "unresolved_edges": sum(
                edge["resolution_status"] == "unresolved"
                for edge in edges
            ),
        },
        "error": None,
    }


def _get_edge_evidence(edge: dict) -> dict:
    """Extract all available evidence from a dependency edge."""

    return {
        "line_number": edge.get("line_number"),
        "source_file": edge.get("source_file"),
        "target_file": edge.get("target_file"),
        "relationship": edge.get("type"),
        "resolution_status": edge.get("resolution_status"),
        "imported_name": edge.get("imported_name"),
        "local_name": edge.get("local_name"),
        "callee": edge.get("callee"),
    }


def get_transitive_dependants(
    graph: dict,
    target_node_id: str,
) -> dict:
    """Find direct and indirect nodes that depend on a target."""

    if not isinstance(graph, dict) or not graph.get("success"):
        return {
            "success": False,
            "target": target_node_id,
            "dependants": [],
            "error": "Invalid dependency graph.",
        }

    graph_nodes = graph.get("nodes", [])
    graph_edges = graph.get("edges", [])

    node_lookup = {
        node["id"]: node
        for node in graph_nodes
        if isinstance(node, dict) and node.get("id")
    }

    if target_node_id not in node_lookup:
        return {
            "success": False,
            "target": target_node_id,
            "dependants": [],
            "error": "Target node does not exist in the graph.",
        }

    reverse_adjacency = {}

    for edge in graph_edges:

        if not isinstance(edge, dict):
            continue

        if edge.get("resolution_status") != "resolved":
            continue

        source_id = edge.get("source")
        target_id = edge.get("target")

        if source_id not in node_lookup:
            continue

        if target_id not in node_lookup:
            continue

        reverse_adjacency.setdefault(
            target_id, []
        ).append(edge)

    queue = deque([
        (target_node_id, [target_node_id], [])
    ])

    visited = {target_node_id}
    dependants = []

    while queue:

        current_node_id, current_path, current_edges = (
            queue.popleft()
        )

        for edge in reverse_adjacency.get(
            current_node_id, []
        ):

            dependant_id = edge["source"]

            if dependant_id in visited:
                continue

            dependant = node_lookup.get(dependant_id)

            if dependant is None:
                continue

            visited.add(dependant_id)

            next_path = current_path + [dependant_id]
            next_edges = current_edges + [edge]

            path_evidence = [
                _get_edge_evidence(path_edge)
                for path_edge in next_edges
            ]

            dependants.append({
                "node": dependant,
                "depth": len(next_edges),
                "relationship": edge.get("type"),
                "evidence": {
                    "line_number": edge.get("line_number"),
                    "source_file": edge.get("source_file"),
                },
                "path": next_path,
                "path_nodes": [
                    node_lookup[node_id]
                    for node_id in next_path
                ],
                "path_evidence": path_evidence,
            })

            queue.append((
                dependant_id,
                next_path,
                next_edges,
            ))

    return {
        "success": True,
        "target": target_node_id,
        "total_dependants": len(dependants),
        "dependants": dependants,
        "error": None,
    }
