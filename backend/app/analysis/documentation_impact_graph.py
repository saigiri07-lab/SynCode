import hashlib


def _as_list(value):
    return value if isinstance(value, list) else []


def _normalize_path(path):
    return str(path or "").replace("\\", "/").strip("/").casefold()


def _stable_id(prefix, *parts):
    raw = "::".join(str(part or "") for part in parts)
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}:{digest}"


def _component_node_id(file_path, identifiers):
    normalized_path = _normalize_path(file_path)

    if not normalized_path or not identifiers:
        return None

    candidates = []

    for identifier in identifiers:
        if not isinstance(identifier, str) or not identifier.strip():
            continue

        candidates.append(
            f"component:{normalized_path}::{identifier.strip()}"
        )

    return candidates


def _get_evidence_identifiers(code_evidence):
    identifiers = code_evidence.get("identifiers", [])

    if not isinstance(identifiers, list):
        identifiers = []

    return [
        item.strip()
        for item in identifiers
        if isinstance(item, str) and item.strip()
    ]


def _find_component_node(
    node_lookup,
    file_path,
    identifiers,
):
    candidates = _component_node_id(file_path, identifiers)

    if not candidates:
        return None

    for candidate in candidates:
        if candidate in node_lookup:
            return candidate

    normalized_path = _normalize_path(file_path)
    normalized_identifiers = {
        item.casefold() for item in identifiers
    }

    for node_id, node in node_lookup.items():
        if node.get("type") not in {
            "function",
            "async_function",
            "method",
            "class",
        }:
            continue

        if _normalize_path(node.get("file_path")) != normalized_path:
            continue

        node_identifiers = {
            str(node.get("name", "")).casefold(),
            str(node.get("qualified_name", "")).casefold(),
        }

        if normalized_identifiers.intersection(node_identifiers):
            return node_id

    return None


def _add_node(nodes, node):
    node_id = node.get("id")

    if not node_id:
        return

    if node_id not in nodes:
        nodes[node_id] = node
        return

    existing = nodes[node_id]

    for key, value in node.items():
        if key not in existing or existing[key] is None:
            existing[key] = value


def _add_edge(edges, edge_keys, edge):
    key = (
        edge.get("source"),
        edge.get("target"),
        edge.get("type"),
        edge.get("documentation_file"),
        edge.get("section_id"),
    )

    if key in edge_keys:
        return

    edge_keys.add(key)
    edges.append(edge)


def _create_documentation_node(mapping):
    documentation_file = mapping.get("documentation_file")
    section_id = mapping.get("section_id") or "root"

    node_id = _stable_id(
        "documentation",
        _normalize_path(documentation_file),
        section_id,
    )

    return {
        "id": node_id,
        "type": "documentation_section",
        "documentation_file": documentation_file,
        "section_id": section_id,
        "heading": mapping.get("heading"),
        "heading_level": mapping.get("heading_level"),
        "parent_heading": mapping.get("parent_heading"),
        "start_line": mapping.get("start_line"),
        "end_line": mapping.get("end_line"),
        "label": (
            mapping.get("heading")
            or documentation_file
            or "Documentation"
        ),
        "documented": mapping.get("documented", False),
        "impacted": mapping.get("impacted", False),
    }


def _create_unresolved_dependency_node(node_id):
    """
    Create a typed placeholder for a dependency-graph endpoint that
    could not be resolved.
    """
    if node_id.startswith("module:"):
        node_type = "unresolved_module"
    elif node_id.startswith("file:"):
        node_type = "unresolved_file"
    elif node_id.startswith("external:"):
        node_type = "external"
    elif node_id.startswith("component:"):
        node_type = "unresolved_component"
    else:
        node_type = "unresolved_dependency"

    return {
        "id": node_id,
        "type": node_type,
        "label": node_id.split(":", 1)[-1],
        "resolution_status": "unresolved",
    }


def _create_unresolved_component_node(code_evidence):
    file_path = code_evidence.get("file_path")
    identifiers = _get_evidence_identifiers(code_evidence)

    node_id = _stable_id(
        "unresolved_component",
        _normalize_path(file_path),
        *identifiers,
    )

    return {
        "id": node_id,
        "type": "unresolved_component",
        "name": identifiers[0] if identifiers else "Unknown component",
        "qualified_name": identifiers[0] if identifiers else None,
        "file_path": file_path,
        "identifiers": identifiers,
        "resolution_status": "unresolved",
        "label": (
            identifiers[0]
            if identifiers
            else file_path or "Unresolved component"
        ),
    }


def _add_documentation_relationship(
    nodes,
    edges,
    edge_keys,
    node_lookup,
    documentation_mapping,
):
    """
    Add code-to-documentation relationships for matched components.

    The documentation section node is created even when no component
    matches it. This preserves all baseline documentation sections.
    """
    documentation_node = _create_documentation_node(
        documentation_mapping
    )

    _add_node(nodes, documentation_node)

    for matched_component in _as_list(
        documentation_mapping.get("matched_components")
    ):
        if not isinstance(matched_component, dict):
            continue

        code_evidence = matched_component.get(
            "code_evidence", {}
        )

        if not isinstance(code_evidence, dict):
            code_evidence = {}

        identifiers = _get_evidence_identifiers(
            code_evidence
        )

        file_path = code_evidence.get("file_path")

        component_node_id = _find_component_node(
            node_lookup,
            file_path,
            identifiers,
        )

        if component_node_id is None:
            unresolved_node = _create_unresolved_component_node(
                code_evidence
            )

            component_node_id = unresolved_node["id"]

            _add_node(nodes, unresolved_node)
            node_lookup[component_node_id] = unresolved_node

        impact_type = matched_component.get(
            "impact_type",
            "affected",
        )

        evidence = {
            "file_path": file_path,
            "identifiers": identifiers,
            "line_number": code_evidence.get("line_number"),
            "change_type": code_evidence.get("change_type"),
            "impact_source": code_evidence.get("impact_source"),
            "depth": code_evidence.get("depth"),
            "relationship": code_evidence.get("relationship"),
            "dependency_evidence": code_evidence.get(
                "dependency_evidence",
                [],
            ),
            "dependency_path": code_evidence.get(
                "dependency_path",
                [],
            ),
            "dependency_path_nodes": code_evidence.get(
                "dependency_path_nodes",
                [],
            ),
            "dependency_path_evidence": code_evidence.get(
                "dependency_path_evidence",
                [],
            ),
            "documentation_evidence": matched_component.get(
                "documentation_evidence",
                [],
            ),
            "identifier_matches": matched_component.get(
                "matches",
                [],
            ),
        }

        _add_edge(
            edges,
            edge_keys,
            {
                "id": _stable_id(
                    "edge",
                    component_node_id,
                    documentation_node["id"],
                    "documents",
                ),
                "source": component_node_id,
                "target": documentation_node["id"],
                "type": "documented_by",
                "impact_type": impact_type,
                "resolution_status": (
                    "resolved"
                    if component_node_id in node_lookup
                    and node_lookup[component_node_id].get(
                        "type"
                    ) != "unresolved_component"
                    else "unresolved"
                ),
                "evidence": evidence,
            },
        )


def _add_unmatched_component_nodes(
    nodes,
    node_lookup,
    unmatched_components,
):
    """
    Add explicit unresolved nodes for impacted components that could not
    be matched to any analysed documentation section.

    These nodes are independent of documentation mappings, so they are
    retained even when no documentation sections or relationships exist.
    """
    for unmatched in _as_list(unmatched_components):
        if not isinstance(unmatched, dict):
            continue

        code_evidence = unmatched.get("code_evidence", {})
        if not isinstance(code_evidence, dict):
            code_evidence = {}

        # Some mapper results keep the identifying fields on the outer
        # unmatched record. Merge them without overriding nested evidence.
        evidence = dict(unmatched)
        evidence.update(code_evidence)

        unresolved_node = _create_unresolved_component_node(evidence)
        unresolved_node.update({
            "documentation_status": "unmatched",
            "impact_type": unmatched.get("impact_type"),
            "unmatched_reason": unmatched.get("reason"),
        })

        _add_node(nodes, unresolved_node)
        node_lookup[unresolved_node["id"]] = nodes[
            unresolved_node["id"]
        ]


def _copy_dependency_nodes(dependency_graph):
    nodes = {}

    for original in _as_list(dependency_graph.get("nodes")):
        if not isinstance(original, dict):
            continue

        node = dict(original)

        node["label"] = (
            node.get("qualified_name")
            or node.get("name")
            or node.get("module")
            or node.get("file_path")
            or node.get("id")
        )

        node["changed"] = False
        node["impact_status"] = "dependency"

        _add_node(nodes, node)

    return nodes


def _add_dependency_edges(
    dependency_graph,
    nodes,
    edges,
    edge_keys,
):
    for original in _as_list(dependency_graph.get("edges")):
        if not isinstance(original, dict):
            continue

        original_source = original.get("source")
        original_target = original.get("target")

        if not original_source or not original_target:
            continue

        resolution_status = original.get(
            "resolution_status",
            "unresolved",
        )

        if original_source not in nodes:
            _add_node(
                nodes,
                _create_unresolved_dependency_node(original_source),
            )

        if original_target not in nodes:
            _add_node(
                nodes,
                _create_unresolved_dependency_node(original_target),
            )

        if resolution_status == "resolved":
            source_id = original_target
            target_id = original_source
            edge_type = "impacts"
        else:
            source_id = original_source
            target_id = original_target
            edge_type = "unresolved_dependency"

        evidence = {
            "line_number": original.get("line_number"),
            "source_file": original.get("source_file"),
            "target_file": original.get("target_file"),
            "resolution_status": resolution_status,
            "imported_name": original.get("imported_name"),
            "local_name": original.get("local_name"),
            "callee": original.get("callee"),
            "original_source": original_source,
            "original_target": original_target,
        }

        _add_edge(
            edges,
            edge_keys,
            {
                "id": _stable_id(
                    "edge",
                    source_id,
                    target_id,
                    edge_type,
                    original.get("line_number"),
                ),
                "source": source_id,
                "target": target_id,
                "type": edge_type,
                "original_relationship": original.get("type"),
                "resolution_status": resolution_status,
                "evidence": evidence,
            },
        )


def _mark_changed_components(
    nodes,
    node_lookup,
    impact_analysis,
):
    changed_nodes = set()

    for impact in _as_list(impact_analysis.get("impacts")):
        if not isinstance(impact, dict):
            continue

        changed_component = impact.get("changed_component")

        if not isinstance(changed_component, dict):
            continue

        file_path = changed_component.get("file_path")

        identifiers = [
            changed_component.get("qualified_name"),
            changed_component.get("name"),
        ]

        identifiers = [
            item for item in identifiers
            if isinstance(item, str) and item.strip()
        ]

        node_id = _find_component_node(
            node_lookup,
            file_path,
            identifiers,
        )

        if node_id is None:
            node_id = _stable_id(
                "changed_component",
                _normalize_path(file_path),
                *identifiers,
            )

            node = {
                "id": node_id,
                "type": "changed_component",
                "name": changed_component.get("name"),
                "qualified_name": changed_component.get(
                    "qualified_name"
                ),
                "file_path": file_path,
                "label": (
                    changed_component.get("qualified_name")
                    or changed_component.get("name")
                    or "Changed component"
                ),
                "resolution_status": "unresolved",
            }

            _add_node(nodes, node)
            node_lookup[node_id] = node

        node = nodes[node_id]

        node["changed"] = True
        node["change_type"] = impact.get("change_type")
        node["impact_status"] = "changed"

        changed_nodes.add(node_id)

    return changed_nodes


def _build_summary(nodes, edges, documentation_impact):
    node_values = list(nodes.values())

    documentation_nodes = [
        node for node in node_values
        if node.get("type") == "documentation_section"
    ]

    documented_sections = sum(
        bool(node.get("documented"))
        for node in documentation_nodes
    )

    return {
        "total_nodes": len(node_values),
        "total_edges": len(edges),
        "changed_components": sum(
            node.get("changed", False)
            for node in node_values
        ),
        "code_components": sum(
            node.get("type") in {
                "function",
                "async_function",
                "method",
                "class",
                "changed_component",
                "unresolved_component",
            }
            for node in node_values
        ),
        "modules": sum(
            node.get("type") == "module"
            for node in node_values
        ),
        "files": sum(
            node.get("type") == "file"
            for node in node_values
        ),
        "documentation_sections": len(documentation_nodes),
        "documented_sections": documented_sections,
        "undocumented_sections": (
            len(documentation_nodes) - documented_sections
        ),
        "impact_edges": sum(
            edge.get("type") == "impacts"
            for edge in edges
        ),
        "documentation_edges": sum(
            edge.get("type") == "documented_by"
            for edge in edges
        ),
        "unresolved_edges": sum(
            edge.get("resolution_status") == "unresolved"
            for edge in edges
        ),
        "documentation_sections_impacted": (
            documentation_impact.get("summary", {}).get(
                "impacted_sections",
                0,
            )
        ),
        "unmatched_documentation_components": len(
            _as_list(
                documentation_impact.get("unmatched_components")
            )
        ),
    }


def build_documentation_impact_graph(
    dependency_graph: dict,
    impact_analysis: dict,
    documentation_impact: dict,
) -> dict:
    """
    Build a unified, evidence-backed documentation impact graph.

    Graph direction:
        Changed dependency -> affected dependant
        Code component -> documentation section

    Resolved dependency edges are reversed for impact visualization.
    Original edge direction and relationship are retained in evidence.

    All extracted documentation sections are represented as nodes,
    including sections with no matched code components.
    """

    if not isinstance(dependency_graph, dict):
        raise TypeError("dependency_graph must be a dictionary")

    if not isinstance(impact_analysis, dict):
        raise TypeError("impact_analysis must be a dictionary")

    if not isinstance(documentation_impact, dict):
        raise TypeError("documentation_impact must be a dictionary")

    if not dependency_graph.get("success"):
        return {
            "success": False,
            "nodes": [],
            "edges": [],
            "summary": {},
            "validation": {
                "valid": False,
                "errors": [
                    "Dependency graph construction was unsuccessful."
                ],
                "warnings": [],
            },
            "error": dependency_graph.get(
                "error",
                "Dependency graph construction failed.",
            ),
        }

    if not impact_analysis.get("success", False):
        return {
            "success": False,
            "nodes": [],
            "edges": [],
            "summary": {},
            "validation": {
                "valid": False,
                "errors": [
                    "Dependency impact analysis was unsuccessful."
                ],
                "warnings": [],
            },
            "error": impact_analysis.get(
                "error",
                "Dependency impact analysis failed.",
            ),
        }

    if not documentation_impact.get("success", False):
        return {
            "success": False,
            "nodes": [],
            "edges": [],
            "summary": {},
            "validation": {
                "valid": False,
                "errors": [
                    "Documentation impact mapping was unsuccessful."
                ],
                "warnings": [],
            },
            "error": documentation_impact.get(
                "error",
                "Documentation impact mapping failed.",
            ),
        }

    nodes = _copy_dependency_nodes(dependency_graph)
    edges = []
    edge_keys = set()

    _add_dependency_edges(
        dependency_graph,
        nodes,
        edges,
        edge_keys,
    )

    node_lookup = nodes

    changed_nodes = _mark_changed_components(
        nodes,
        node_lookup,
        impact_analysis,
    )

    # Prefer the complete section collection when supplied by the
    # updated mapper. Fall back to documentation_impacts for older
    # mapper results and existing callers.
    if isinstance(
        documentation_impact.get("documentation_sections"),
        list,
    ):
        documentation_section_mappings = (
            documentation_impact["documentation_sections"]
        )
    else:
        documentation_section_mappings = _as_list(
            documentation_impact.get("documentation_impacts")
        )

    for mapping in documentation_section_mappings:
        if not isinstance(mapping, dict):
            continue

        _add_documentation_relationship(
            nodes,
            edges,
            edge_keys,
            node_lookup,
            mapping,
        )

    # Preserve unmatched components even when there are no documentation
    # section mappings from which to create relationship nodes.
    _add_unmatched_component_nodes(
        nodes,
        node_lookup,
        documentation_impact.get("unmatched_components"),
    )

    errors = []
    warnings = []

    node_ids = set(nodes)

    for edge in edges:
        if edge.get("source") not in node_ids:
            errors.append(
                f"Edge source does not exist: {edge.get('source')}"
            )

        if edge.get("target") not in node_ids:
            errors.append(
                f"Edge target does not exist: {edge.get('target')}"
            )

    if not changed_nodes and impact_analysis.get("impacts"):
        warnings.append(
            "Impact records exist, but no changed component nodes "
            "could be resolved."
        )

    if documentation_impact.get("unmatched_components"):
        warnings.append(
            "Some impacted code components did not match an analysed "
            "documentation section."
        )

    documentation_node_count = sum(
        node.get("type") == "documentation_section"
        for node in nodes.values()
    )

    documentation_edge_count = sum(
        edge.get("type") == "documented_by"
        for edge in edges
    )

    if documentation_node_count == 0:
        warnings.append(
            "No documentation sections were extracted."
        )
    elif documentation_edge_count == 0:
        warnings.append(
            "Documentation sections were found, but no code-to-"
            "documentation relationships were established."
        )

    summary = _build_summary(
        nodes,
        edges,
        documentation_impact,
    )

    return {
        "success": len(errors) == 0,
        "nodes": list(nodes.values()),
        "edges": edges,
        "summary": summary,
        "validation": {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
        },
        "error": None if not errors else (
            "Graph validation failed."
        ),
    }