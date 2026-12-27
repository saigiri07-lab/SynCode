
import pytest

from app.analysis.documentation_impact_graph import (
    build_documentation_impact_graph,
)


@pytest.fixture
def graph_inputs():
    checkout_id = (
        "component:src/checkout.py::Checkout.process"
    )
    pricing_id = (
        "component:src/pricing.py::calculate_price"
    )

    dependency_path = [
        checkout_id,
        pricing_id,
    ]

    dependency_path_nodes = [
        {
            "id": checkout_id,
            "file_path": "src/checkout.py",
            "qualified_name": "Checkout.process",
        },
        {
            "id": pricing_id,
            "file_path": "src/pricing.py",
            "qualified_name": "calculate_price",
        },
    ]

    dependency_path_evidence = [
        {
            "source": checkout_id,
            "target": pricing_id,
            "relationship": "calls",
            "line_number": 12,
        }
    ]

    dependency_graph = {
        "success": True,
        "nodes": [
            {
                "id": checkout_id,
                "type": "method",
                "name": "process",
                "qualified_name": "Checkout.process",
                "file_path": "src/checkout.py",
            },
            {
                "id": pricing_id,
                "type": "function",
                "name": "calculate_price",
                "qualified_name": "calculate_price",
                "file_path": "src/pricing.py",
            },
        ],
        "edges": [
            {
                "source": checkout_id,
                "target": pricing_id,
                "type": "calls",
                "resolution_status": "resolved",
                "line_number": 12,
                "source_file": "src/checkout.py",
                "target_file": "src/pricing.py",
                "callee": "calculate_price",
            }
        ],
    }

    impact_analysis = {
        "success": True,
        "impacts": [
            {
                "changed_component": {
                    "file_path": "src/pricing.py",
                    "name": "calculate_price",
                    "qualified_name": "calculate_price",
                },
                "change_type": "modified",
                "direct_dependants": [
                    {
                        "node": {
                            "file_path": "src/checkout.py",
                            "name": "process",
                            "qualified_name": "Checkout.process",
                        },
                        "depth": 1,
                        "relationship": "calls",
                        "evidence": dependency_path_evidence,
                        "path": dependency_path,
                        "path_nodes": dependency_path_nodes,
                        "path_evidence": dependency_path_evidence,
                    }
                ],
                "indirect_dependants": [],
            }
        ],
    }

    documentation_impact = {
        "success": True,
        "documentation_impacts": [
            {
                "documentation_file": "README.md",
                "section_id": "checkout",
                "heading": "Checkout",
                "heading_level": 2,
                "start_line": 10,
                "end_line": 20,
                "matched_components": [
                    {
                        "impact_type": "direct",
                        "matches": ["Checkout.process"],
                        "documentation_evidence": [
                            {
                                "text": "Checkout.process",
                                "line_number": 14,
                            }
                        ],
                        "code_evidence": {
                            "file_path": "src/checkout.py",
                            "identifiers": ["Checkout.process"],
                            "line_number": 12,
                            "change_type": "modified",
                            "impact_source": "dependency",
                            "depth": 1,
                            "relationship": "calls",
                            "dependency_evidence": (
                                dependency_path_evidence
                            ),
                            "dependency_path": dependency_path,
                            "dependency_path_nodes": (
                                dependency_path_nodes
                            ),
                            "dependency_path_evidence": (
                                dependency_path_evidence
                            ),
                        },
                    }
                ],
            }
        ],
        "unmatched_components": [],
        "summary": {
            "impacted_sections": 1,
        },
    }

    return {
        "dependency_graph": dependency_graph,
        "impact_analysis": impact_analysis,
        "documentation_impact": documentation_impact,
        "dependency_path": dependency_path,
        "dependency_path_nodes": dependency_path_nodes,
        "dependency_path_evidence": dependency_path_evidence,
        "checkout_id": checkout_id,
        "pricing_id": pricing_id,
    }


def build_graph(inputs):
    return build_documentation_impact_graph(
        inputs["dependency_graph"],
        inputs["impact_analysis"],
        inputs["documentation_impact"],
    )


def get_documentation_edge(result):
    return next(
        edge
        for edge in result["edges"]
        if edge["type"] == "documented_by"
    )


def test_documentation_edge_preserves_dependency_path_evidence(
    graph_inputs,
):
    result = build_graph(graph_inputs)

    assert result["success"] is True

    edge = get_documentation_edge(result)
    evidence = edge["evidence"]

    assert evidence["dependency_path"] == (
        graph_inputs["dependency_path"]
    )
    assert evidence["dependency_path_nodes"] == (
        graph_inputs["dependency_path_nodes"]
    )
    assert evidence["dependency_path_evidence"] == (
        graph_inputs["dependency_path_evidence"]
    )


@pytest.mark.parametrize(
    "impact_type",
    ["direct", "indirect"],
)
def test_documentation_edge_preserves_impact_type(
    graph_inputs,
    impact_type,
):
    graph_inputs["documentation_impact"][
        "documentation_impacts"
    ][0]["matched_components"][0]["impact_type"] = (
        impact_type
    )

    result = build_graph(graph_inputs)

    edge = get_documentation_edge(result)

    assert edge["impact_type"] == impact_type


def test_changed_component_is_marked_in_graph(graph_inputs):
    result = build_graph(graph_inputs)

    changed_node = next(
        node
        for node in result["nodes"]
        if node["id"] == graph_inputs["pricing_id"]
    )

    assert changed_node["changed"] is True
    assert changed_node["impact_status"] == "changed"
    assert changed_node["change_type"] == "modified"


def test_dependency_edge_points_from_dependency_to_dependant(
    graph_inputs,
):
    result = build_graph(graph_inputs)

    impact_edge = next(
        edge
        for edge in result["edges"]
        if edge["type"] == "impacts"
    )

    assert impact_edge["source"] == graph_inputs["pricing_id"]
    assert impact_edge["target"] == graph_inputs["checkout_id"]

    assert (
        impact_edge["evidence"]["original_source"]
        == graph_inputs["checkout_id"]
    )
    assert (
        impact_edge["evidence"]["original_target"]
        == graph_inputs["pricing_id"]
    )


def test_unresolved_documentation_component_is_explicit(
    graph_inputs,
):
    mapping = graph_inputs["documentation_impact"][
        "documentation_impacts"
    ][0]

    mapping["matched_components"][0]["code_evidence"] = {
        "file_path": "src/missing.py",
        "identifiers": ["MissingComponent.run"],
        "line_number": 5,
        "change_type": "modified",
    }

    result = build_graph(graph_inputs)

    edge = get_documentation_edge(result)

    assert edge["resolution_status"] == "unresolved"

    unresolved_node = next(
        node
        for node in result["nodes"]
        if node["id"] == edge["source"]
    )

    assert unresolved_node["type"] == "unresolved_component"
    assert unresolved_node["resolution_status"] == "unresolved"


def test_unmatched_documentation_components_appear_as_unresolved_nodes(
    graph_inputs,
):
    graph_inputs["documentation_impact"]["unmatched_components"] = [
        {
            "file_path": "src/missing.py",
            "identifiers": ["MissingComponent.run"],
            "impact_type": "indirect",
            "code_evidence": {
                "file_path": "src/missing.py",
                "identifiers": ["MissingComponent.run"],
                "line_number": 5,
            },
            "reason": (
                "No exact identifier match was found in the "
                "analysed documentation sections."
            ),
        }
    ]

    result = build_graph(graph_inputs)

    unresolved_nodes = [
        node
        for node in result["nodes"]
        if node.get("documentation_status") == "unmatched"
    ]

    assert len(unresolved_nodes) == 1

    unresolved_node = unresolved_nodes[0]

    assert unresolved_node["type"] == "unresolved_component"
    assert unresolved_node["resolution_status"] == "unresolved"
    assert unresolved_node["file_path"] == "src/missing.py"
    assert unresolved_node["identifiers"] == [
        "MissingComponent.run"
    ]
    assert unresolved_node["impact_type"] == "indirect"
    assert unresolved_node["unmatched_reason"] == (
        "No exact identifier match was found in the "
        "analysed documentation sections."
    )


def test_graph_validation_confirms_all_edge_endpoints(
    graph_inputs,
):
    result = build_graph(graph_inputs)

    node_ids = {
        node["id"] for node in result["nodes"]
    }

    assert result["validation"]["valid"] is True
    assert result["validation"]["errors"] == []

    for edge in result["edges"]:
        assert edge["source"] in node_ids
        assert edge["target"] in node_ids
def test_unmatched_components_are_included_without_documentation_mappings(
    graph_inputs,
):
    graph_inputs["documentation_impact"]["documentation_impacts"] = []
    graph_inputs["documentation_impact"]["unmatched_components"] = [
        {
            "file_path": "src/missing.py",
            "identifiers": ["MissingComponent.run"],
            "impact_type": "indirect",
            "code_evidence": {
                "file_path": "src/missing.py",
                "identifiers": ["MissingComponent.run"],
                "line_number": 5,
            },
            "reason": "No matching documentation section was found.",
        }
    ]

    result = build_graph(graph_inputs)

    assert result["success"] is True

    unresolved_nodes = [
        node
        for node in result["nodes"]
        if node.get("documentation_status") == "unmatched"
    ]

    assert len(unresolved_nodes) == 1

    unresolved_node = unresolved_nodes[0]

    assert unresolved_node["type"] == "unresolved_component"
    assert unresolved_node["resolution_status"] == "unresolved"
    assert unresolved_node["file_path"] == "src/missing.py"
    assert unresolved_node["identifiers"] == ["MissingComponent.run"]
    assert unresolved_node["impact_type"] == "indirect"