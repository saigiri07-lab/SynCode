
import re


# Generic identifiers are too ambiguous to establish a
# meaningful documentation relationship on their own.
GENERIC_TOKENS = {
    "main", "run", "get", "set", "add", "remove", "delete",
    "update", "create", "read", "write", "load", "save",
    "init", "start", "stop", "execute", "handle", "check",
    "test", "helper", "utils", "util", "base", "data",
}

# Conservative normalization for common technical and English
# word forms. This is not used as proof of documentation accuracy.
WORD_ALIASES = {
    "division": "divide",
    "divided": "divide",
    "dividing": "divide",
    "subtraction": "subtract",
    "subtracted": "subtract",
    "subtracting": "subtract",
    "multiplication": "multiply",
    "multiplied": "multiply",
    "multiplying": "multiply",
    "calculation": "calculate",
    "calculations": "calculate",
    "calculated": "calculate",
    "calculating": "calculate",
    "processing": "process",
    "processed": "process",
    "processes": "process",
    "payments": "payment",
    "prices": "price",
    "orders": "order",
    "users": "user",
    "records": "record",
    "products": "product",
    "authentication": "authenticate",
    "authenticated": "authenticate",
    "validation": "validate",
    "validated": "validate",
    "configuration": "configure",
    "configured": "configure",
}


def _as_list(value):
    return value if isinstance(value, list) else []


def _normalize_path(path):
    return str(path or "").replace("\\", "/").strip("/").casefold()


def _get_component_file(component):
    return (
        component.get("file_path")
        or component.get("path")
        or component.get("source_file")
        or ""
    )


def _component_identifiers(component):
    identifiers = []

    for key in (
        "qualified_name",
        "component_name",
        "function_name",
        "class_name",
        "name",
        "component",
    ):
        value = component.get(key)

        if isinstance(value, str) and value.strip():
            if value.strip() not in identifiers:
                identifiers.append(value.strip())

    return identifiers


def _extract_baseline_components(dependency_graph):
    component_types = {
        "function",
        "async_function",
        "method",
        "class",
    }

    components = []

    for node in _as_list(dependency_graph.get("nodes")):
        if not isinstance(node, dict):
            continue

        if node.get("type") not in component_types:
            continue

        if not _get_component_file(node):
            continue

        if not _component_identifiers(node):
            continue

        component = dict(node)
        component["_impact_source"] = "baseline"
        components.append(component)

    return components


def _extract_changed_components(change_report):
    changed = []

    if not isinstance(change_report, dict):
        return changed

    for collection_name in ("function_changes", "class_changes"):
        collection = change_report.get(collection_name, {})

        if not isinstance(collection, dict):
            continue

        for change_type in ("added", "removed", "modified"):
            for record in _as_list(collection.get(change_type)):
                if not isinstance(record, dict):
                    continue

                component = dict(record)

                nested = record.get("function")
                if not isinstance(nested, dict):
                    nested = record.get("class")

                if isinstance(nested, dict):
                    component.update(nested)

                component["_impact_source"] = "changed_component"
                component["_change_type"] = change_type
                component["change_type"] = change_type

                changed.append(component)

    return changed


def _extract_impacted_components(impact_analysis):
    components = []

    for impact in _as_list(impact_analysis.get("impacts")):
        if not isinstance(impact, dict):
            continue

        changed_node = impact.get("changed_component")

        if isinstance(changed_node, dict):
            changed = dict(changed_node)
            changed["_impact_source"] = "changed_component"
            changed["_change_type"] = impact.get("change_type")
            components.append(changed)

        for collection_name, impact_type in (
            ("direct_dependants", "direct"),
            ("indirect_dependants", "indirect"),
        ):
            for dependant in _as_list(impact.get(collection_name)):
                if not isinstance(dependant, dict):
                    continue

                node = dependant.get("node")

                if not isinstance(node, dict):
                    continue

                component = dict(node)
                component["_impact_source"] = impact_type
                component["impact_type"] = impact_type
                component["_depth"] = dependant.get("depth")
                component["_relationship"] = dependant.get(
                    "relationship"
                )
                component["_dependency_evidence"] = dependant.get(
                    "evidence", []
                )
                component["_dependency_path"] = dependant.get(
                    "path", []
                )
                component["_dependency_path_nodes"] = dependant.get(
                    "path_nodes", []
                )
                component["_dependency_path_evidence"] = dependant.get(
                    "path_evidence", []
                )

                components.append(component)

    for component in _as_list(
        impact_analysis.get("affected_components")
    ):
        if isinstance(component, dict):
            copied = dict(component)
            copied.setdefault("_impact_source", "affected")
            components.append(copied)

    for file_record in _as_list(
        impact_analysis.get("affected_files")
    ):
        if not isinstance(file_record, dict):
            continue

        file_path = file_record.get("file_path", "")

        for affected in _as_list(
            file_record.get("affected_components")
        ):
            if not isinstance(affected, dict):
                continue

            component = dict(affected)
            component.setdefault("file_path", file_path)
            component.setdefault("_impact_source", "affected")
            components.append(component)

    return components


def _find_identifier_matches(text, identifiers):
    if not isinstance(text, str):
        return []

    matches = []

    for identifier in identifiers:
        if not identifier:
            continue

        pattern = (
            r"(?<![A-Za-z0-9_])"
            + re.escape(identifier)
            + r"(?![A-Za-z0-9_])"
        )

        match = re.search(pattern, text, flags=re.IGNORECASE)

        if match:
            matches.append({
                "identifier": identifier,
                "matched_text": match.group(0),
                "match_start": match.start(),
                "match_end": match.end(),
                "match_type": "exact",
            })

    return matches


def _split_identifier(identifier):
    """Split qualified, snake_case and camelCase identifiers."""
    if not isinstance(identifier, str):
        return []

    identifier = identifier.replace("::", ".")
    parts = re.split(r"[._\-/\s]+", identifier)

    tokens = []

    for part in parts:
        part = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", part)
        part = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", part)

        tokens.extend(re.findall(r"[A-Za-z]+", part.lower()))

    return tokens


def _normalize_word(word):
    word = word.lower().strip()

    if not word:
        return ""

    if word in WORD_ALIASES:
        return WORD_ALIASES[word]

    # Conservative plural normalization.
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"

    if len(word) > 4 and word.endswith("s") and not word.endswith(
        ("ss", "us", "is")
    ):
        return word[:-1]

    return word


def _component_semantic_tokens(component):
    tokens = set()

    for identifier in _component_identifiers(component):
        for token in _split_identifier(identifier):
            normalized = _normalize_word(token)

            if (
                len(normalized) >= 4
                and normalized not in GENERIC_TOKENS
            ):
                tokens.add(normalized)

    return tokens


def _documentation_semantic_tokens(text):
    if not isinstance(text, str):
        return set()

    words = re.findall(r"[A-Za-z]+", text.lower())

    return {
        normalized
        for word in words
        if (
            (normalized := _normalize_word(word))
            and len(normalized) >= 4
            and normalized not in GENERIC_TOKENS
        )
    }


def _find_semantic_matches(text, component, exact_matches=None):
    """
    Find conservative semantic relationships.

    A semantic match means at least one distinctive identifier
    token occurs in the documentation. It is a candidate
    relationship, not proof of documentation accuracy.
    """
    if not isinstance(text, str):
        return []

    exact_matches = exact_matches or []

    if exact_matches:
        return []

    component_tokens = _component_semantic_tokens(component)
    documentation_tokens = _documentation_semantic_tokens(text)

    shared = sorted(component_tokens & documentation_tokens)

    if not shared:
        return []

    identifiers = _component_identifiers(component)

    return [{
        "identifier": identifiers[0] if identifiers else "",
        "matched_text": ", ".join(shared),
        "matched_tokens": shared,
        "match_type": "semantic",
        "match_start": None,
        "match_end": None,
    }]


def _get_documentation_files(repository_analysis):
    return [
        file_info
        for file_info in _as_list(
            repository_analysis.get("files")
        )
        if (
            isinstance(file_info, dict)
            and file_info.get("file_type") == "documentation"
            and isinstance(file_info.get("analysis"), dict)
        )
    ]


def _root_section(documentation_file):
    content = documentation_file["analysis"].get("content", "")
    lines = content.splitlines()

    return {
        "id": "root",
        "heading": None,
        "heading_level": 0,
        "parent_heading": None,
        "start_line": 1,
        "end_line": max(len(lines), 1),
        "content": content,
    }


def _get_sections(documentation_file):
    sections = documentation_file["analysis"].get("sections", [])

    if isinstance(sections, list) and sections:
        return [
            section
            for section in sections
            if isinstance(section, dict)
        ]

    return [_root_section(documentation_file)]


def _get_paragraphs(documentation_file, section):
    paragraphs = documentation_file["analysis"].get(
        "paragraph_details", []
    )

    start = section.get("start_line", 1)
    end = section.get("end_line", start)

    matching = []

    for paragraph in _as_list(paragraphs):
        if not isinstance(paragraph, dict):
            continue

        paragraph_start = paragraph.get("start_line")
        paragraph_end = paragraph.get(
            "end_line",
            paragraph_start,
        )

        if paragraph_start is None:
            continue

        if paragraph_start <= end and paragraph_end >= start:
            matching.append(paragraph)

    return matching


def _get_section_text(documentation_file, section):
    paragraphs = _get_paragraphs(documentation_file, section)

    parts = []

    heading = section.get("heading")
    if isinstance(heading, str):
        parts.append(heading)

    if paragraphs:
        for paragraph in paragraphs:
            paragraph_text = paragraph.get("text")

            if isinstance(paragraph_text, str):
                parts.append(paragraph_text)
    else:
        content = section.get("content", "")

        if isinstance(content, str):
            parts.append(content)

    return "\n".join(parts), paragraphs


def _classify_impact(component):
    source = component.get("_impact_source", "")
    impact_type = str(
        component.get("impact_type", "")
    ).lower()

    if source == "baseline":
        return "baseline"

    if source == "indirect" or impact_type == "indirect":
        return "indirect"

    if source == "direct" or impact_type == "direct":
        return "direct"

    if source == "changed_component":
        return "direct"

    return "affected"


def _build_code_evidence(component):
    return {
        "file_path": _get_component_file(component),
        "identifiers": _component_identifiers(component),
        "line_number": (
            component.get("line_number")
            or component.get("lineno")
            or component.get("start_line")
        ),
        "impact_source": component.get("_impact_source"),
        "change_type": component.get("_change_type"),
        "depth": component.get("_depth"),
        "relationship": (
            component.get("_relationship")
            or component.get("relationship")
        ),
        "dependency_evidence": (
            component.get("_dependency_evidence", [])
        ),
        "dependency_path": component.get(
            "_dependency_path", []
        ),
        "dependency_path_nodes": component.get(
            "_dependency_path_nodes", []
        ),
        "dependency_path_evidence": component.get(
            "_dependency_path_evidence", []
        ),
    }


def _build_section_mapping(
    documentation_file,
    section,
    components,
):
    section_text, paragraphs = _get_section_text(
        documentation_file,
        section,
    )

    matched_components = []

    for component in components:
        identifiers = _component_identifiers(component)

        exact_matches = _find_identifier_matches(
            section_text,
            identifiers,
        )

        semantic_matches = []

        if not exact_matches:
            semantic_matches = _find_semantic_matches(
                section_text,
                component,
            )

        matches = exact_matches or semantic_matches

        if not matches:
            continue

        paragraph_evidence = []

        for paragraph in paragraphs:
            paragraph_text = paragraph.get("text", "")

            paragraph_exact = _find_identifier_matches(
                paragraph_text,
                identifiers,
            )

            paragraph_semantic = []

            if not paragraph_exact:
                paragraph_semantic = _find_semantic_matches(
                    paragraph_text,
                    component,
                )

            paragraph_matches = (
                paragraph_exact or paragraph_semantic
            )

            if paragraph_matches:
                paragraph_evidence.append({
                    "text": paragraph_text,
                    "start_line": paragraph.get("start_line"),
                    "end_line": paragraph.get("end_line"),
                    "matches": paragraph_matches,
                })

        matched_components.append({
            "impact_type": _classify_impact(component),
            "identifiers": identifiers,
            "matches": matches,
            "match_type": matches[0].get("match_type", "exact"),
            "code_evidence": _build_code_evidence(component),
            "documentation_evidence": paragraph_evidence,
        })

    documented = bool(matched_components)

    impacted = any(
        item["impact_type"] != "baseline"
        for item in matched_components
    )

    return {
        "documentation_file": documentation_file.get("path"),
        "section_id": section.get("id"),
        "heading": section.get("heading"),
        "heading_level": section.get("heading_level"),
        "parent_heading": section.get("parent_heading"),
        "start_line": section.get("start_line"),
        "end_line": section.get("end_line"),
        "documented": documented,
        "impacted": impacted,
        "matched_components": matched_components,
        "direct_matches": sum(
            item["impact_type"] == "direct"
            for item in matched_components
        ),
        "indirect_matches": sum(
            item["impact_type"] == "indirect"
            for item in matched_components
        ),
        "semantic_matches": sum(
            item["match_type"] == "semantic"
            for item in matched_components
        ),
    }


def map_documentation_impact(
    repository_analysis: dict,
    impact_analysis: dict,
    dependency_graph: dict,
    change_report: dict = None,
    baseline: bool = False,
) -> dict:

    if not isinstance(repository_analysis, dict):
        raise TypeError("repository_analysis must be a dictionary")

    if not isinstance(impact_analysis, dict):
        raise TypeError("impact_analysis must be a dictionary")

    if not isinstance(dependency_graph, dict):
        raise TypeError("dependency_graph must be a dictionary")

    if not dependency_graph.get("success", False):
        return {
            "success": False,
            "documentation_impacts": [],
            "documentation_sections": [],
            "unmatched_components": [],
            "summary": {
                "documentation_files_analyzed": 0,
                "sections_analyzed": 0,
                "impacted_sections": 0,
                "unimpacted_sections": 0,
                "components_matched": 0,
                "components_unmatched": 0,
            },
            "error": dependency_graph.get(
                "error",
                "Dependency graph construction failed",
            ),
        }

    components = (
        _extract_impacted_components(impact_analysis)
        + _extract_changed_components(change_report or {})
    )

    if baseline:
        components.extend(
            _extract_baseline_components(dependency_graph)
        )

    unique_components = []
    seen = set()

    for component in components:
        identity = (
            _normalize_path(_get_component_file(component)),
            tuple(_component_identifiers(component)),
            component.get("_impact_source"),
            component.get("_change_type"),
        )

        if identity in seen:
            continue

        seen.add(identity)
        unique_components.append(component)

    documentation_files = _get_documentation_files(
        repository_analysis
    )

    documentation_impacts = []
    documentation_sections = []
    unmatched_components = []
    matched_component_keys = set()

    total_sections = 0

    for documentation_file in documentation_files:
        for section in _get_sections(documentation_file):
            total_sections += 1

            mapping = _build_section_mapping(
                documentation_file,
                section,
                unique_components,
            )

            documentation_sections.append(mapping)

            if mapping["impacted"]:
                documentation_impacts.append(mapping)

            for matched in mapping["matched_components"]:
                key = (
                    _normalize_path(
                        matched["code_evidence"]["file_path"]
                    ),
                    tuple(matched["identifiers"]),
                    matched["impact_type"],
                )
                matched_component_keys.add(key)

    for component in unique_components:
        identifiers = _component_identifiers(component)

        key = (
            _normalize_path(_get_component_file(component)),
            tuple(identifiers),
            _classify_impact(component),
        )

        if key in matched_component_keys:
            continue

        unmatched_components.append({
            "file_path": _get_component_file(component),
            "identifiers": identifiers,
            "impact_type": _classify_impact(component),
            "code_evidence": _build_code_evidence(component),
            "reason": (
                "No exact or conservative semantic identifier "
                "match was found in the analyzed documentation sections."
            ),
        })

    return {
        "success": True,
        "documentation_impacts": documentation_impacts,
        "documentation_sections": documentation_sections,
        "unmatched_components": unmatched_components,
        "summary": {
            "documentation_files_analyzed": len(documentation_files),
            "sections_analyzed": total_sections,
            "impacted_sections": len(documentation_impacts),
            "unimpacted_sections": (
                total_sections - len(documentation_impacts)
            ),
            "documented_sections": sum(
                mapping["documented"]
                for mapping in documentation_sections
            ),
            "components_matched": len(matched_component_keys),
            "components_unmatched": len(unmatched_components),
            "semantic_matches": sum(
                mapping["semantic_matches"]
                for mapping in documentation_sections
            ),
            "dependency_graph_nodes": len(
                _as_list(dependency_graph.get("nodes"))
            ),
            "dependency_graph_edges": len(
                _as_list(dependency_graph.get("edges"))
            ),
        },
        "error": None,
    }
