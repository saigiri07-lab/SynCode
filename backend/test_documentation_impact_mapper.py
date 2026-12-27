
import pytest

from app.analysis.documentation_impact_mapper import (
    map_documentation_impact,
)


# ---------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------

@pytest.fixture
def dependency_graph():
    return {
        "success": True,
        "nodes": [
            {"id": "component:src/pricing.py::calculate_price"},
            {"id": "component:src/checkout.py::Checkout.process"},
        ],
        "edges": [
            {
                "source": "component:src/checkout.py::Checkout.process",
                "target": "component:src/pricing.py::calculate_price",
                "relationship": "calls",
                "resolution_status": "resolved",
                "line_number": 12,
            }
        ],
        "summary": {},
        "error": None,
    }


@pytest.fixture
def repository_analysis():
    return {
        "files": [
            {
                "path": "README.md",
                "file_type": "documentation",
                "analysis": {
                    "content": (
                        "# Pricing\n\n"
                        "The calculate_price function determines "
                        "the final price.\n\n"
                        "# Checkout\n\n"
                        "Checkout.process calls calculate_price."
                    ),
                    "sections": [
                        {
                            "id": "section-1",
                            "heading": "Pricing",
                            "heading_level": 1,
                            "parent_heading": None,
                            "start_line": 1,
                            "end_line": 3,
                            "content": (
                                "The calculate_price function determines "
                                "the final price."
                            ),
                        },
                        {
                            "id": "section-2",
                            "heading": "Checkout",
                            "heading_level": 1,
                            "parent_heading": None,
                            "start_line": 5,
                            "end_line": 7,
                            "content": (
                                "Checkout.process calls calculate_price."
                            ),
                        },
                    ],
                    "paragraph_details": [
                        {
                            "text": (
                                "The calculate_price function determines "
                                "the final price."
                            ),
                            "start_line": 3,
                            "end_line": 3,
                            "section_id": "section-1",
                        },
                        {
                            "text": (
                                "Checkout.process calls calculate_price."
                            ),
                            "start_line": 7,
                            "end_line": 7,
                            "section_id": "section-2",
                        },
                    ],
                },
            }
        ]
    }


@pytest.fixture
def impact_analysis():
    return {
        "success": True,
        "affected_components": [
            {
                "file_path": "src/checkout.py",
                "qualified_name": "Checkout.process",
                "impact_type": "indirect",
                "line_number": 12,
            }
        ],
    }


@pytest.fixture
def change_report():
    return {
        "function_changes": {
            "added": [],
            "removed": [],
            "modified": [
                {
                    "file_path": "src/pricing.py",
                    "function": {
                        "qualified_name": "calculate_price",
                        "line_number": 5,
                    },
                }
            ],
        },
        "class_changes": {
            "added": [],
            "removed": [],
            "modified": [],
        },
    }


@pytest.fixture
def valid_empty_graph():
    return {
        "success": True,
        "nodes": [],
        "edges": [],
        "summary": {},
        "error": None,
    }


# ---------------------------------------------------------
# 1. DOCUMENTATION MAPPING
# ---------------------------------------------------------

def test_maps_changed_function_to_documentation(
    repository_analysis,
    impact_analysis,
    dependency_graph,
    change_report,
):
    result = map_documentation_impact(
        repository_analysis,
        impact_analysis,
        dependency_graph,
        change_report,
    )

    assert result["success"] is True
    assert result["summary"]["impacted_sections"] == 2

    headings = {
        item["heading"]
        for item in result["documentation_impacts"]
    }

    assert "Pricing" in headings
    assert "Checkout" in headings


# ---------------------------------------------------------
# 2. CODE EVIDENCE
# ---------------------------------------------------------

def test_records_code_evidence(
    repository_analysis,
    impact_analysis,
    dependency_graph,
    change_report,
):
    result = map_documentation_impact(
        repository_analysis,
        impact_analysis,
        dependency_graph,
        change_report,
    )

    pricing = next(
        item
        for item in result["documentation_impacts"]
        if item["heading"] == "Pricing"
    )

    evidence = pricing["matched_components"][0]["code_evidence"]

    assert evidence["file_path"] == "src/pricing.py"
    assert "calculate_price" in evidence["identifiers"]
    assert evidence["line_number"] == 5
    assert evidence["impact_source"] == "changed_component"
    assert evidence["change_type"] == "modified"


# ---------------------------------------------------------
# 3. DOCUMENTATION LINE EVIDENCE
# ---------------------------------------------------------

def test_records_documentation_line_evidence(
    repository_analysis,
    impact_analysis,
    dependency_graph,
    change_report,
):
    result = map_documentation_impact(
        repository_analysis,
        impact_analysis,
        dependency_graph,
        change_report,
    )

    pricing = next(
        item
        for item in result["documentation_impacts"]
        if item["heading"] == "Pricing"
    )

    evidence = pricing["matched_components"][0][
        "documentation_evidence"
    ]

    assert evidence
    assert evidence[0]["start_line"] == 3
    assert evidence[0]["end_line"] == 3
    assert "calculate_price" in evidence[0]["text"]


# ---------------------------------------------------------
# 4. EXACT IDENTIFIER MATCHING
# ---------------------------------------------------------

def test_exact_identifier_matching(valid_empty_graph):
    repository = {
        "files": [
            {
                "path": "README.md",
                "file_type": "documentation",
                "analysis": {
                    "content": (
                        "# Overview\n\n"
                        "The save_record function is used."
                    ),
                    "sections": [
                        {
                            "id": "s1",
                            "heading": "Overview",
                            "heading_level": 1,
                            "start_line": 1,
                            "end_line": 3,
                            "content": (
                                "The save_record function is used."
                            ),
                        }
                    ],
                    "paragraph_details": [
                        {
                            "text": (
                                "The save_record function is used."
                            ),
                            "start_line": 3,
                            "end_line": 3,
                        }
                    ],
                },
            }
        ]
    }

    result = map_documentation_impact(
        repository,
        {
            "affected_components": [
                {
                    "file_path": "src/data.py",
                    "qualified_name": "save",
                }
            ]
        },
        valid_empty_graph,
    )

    # "save" must not match the larger identifier "save_record".
    assert result["summary"]["impacted_sections"] == 0
    assert result["summary"]["components_unmatched"] == 1


# ---------------------------------------------------------
# 5. DOCUMENTATION WITHOUT HEADINGS
# ---------------------------------------------------------

def test_supports_documentation_without_headings(
    valid_empty_graph,
):
    repository = {
        "files": [
            {
                "path": "notes.txt",
                "file_type": "documentation",
                "analysis": {
                    "content": (
                        "The calculate_price function calculates cost."
                    ),
                    "paragraph_details": [
                        {
                            "text": (
                                "The calculate_price function "
                                "calculates cost."
                            ),
                            "start_line": 1,
                            "end_line": 1,
                        }
                    ],
                    "sections": [],
                },
            }
        ]
    }

    result = map_documentation_impact(
        repository,
        {
            "affected_components": [
                {
                    "file_path": "src/pricing.py",
                    "qualified_name": "calculate_price",
                }
            ]
        },
        valid_empty_graph,
    )

    assert result["success"] is True
    assert result["summary"]["impacted_sections"] == 1
    assert result["documentation_impacts"][0]["section_id"] == "root"


# ---------------------------------------------------------
# 6. UNMATCHED COMPONENTS
# ---------------------------------------------------------

def test_unmatched_component_is_reported(
    valid_empty_graph,
):
    repository = {
        "files": [
            {
                "path": "README.md",
                "file_type": "documentation",
                "analysis": {
                    "content": (
                        "# Introduction\n\n"
                        "General project information."
                    ),
                    "sections": [
                        {
                            "id": "s1",
                            "heading": "Introduction",
                            "start_line": 1,
                            "end_line": 3,
                            "content": "General project information.",
                        }
                    ],
                    "paragraph_details": [
                        {
                            "text": "General project information.",
                            "start_line": 3,
                            "end_line": 3,
                        }
                    ],
                },
            }
        ]
    }

    result = map_documentation_impact(
        repository,
        {
            "affected_components": [
                {
                    "file_path": "src/payment.py",
                    "qualified_name": "process_payment",
                }
            ]
        },
        valid_empty_graph,
    )

    assert result["success"] is True
    assert result["summary"]["components_unmatched"] == 1
    assert result["unmatched_components"][0]["identifiers"] == [
        "process_payment"
    ]
    assert result["unmatched_components"][0]["file_path"] == (
        "src/payment.py"
    )


# ---------------------------------------------------------
# 7. MULTIPLE DOCUMENTATION FILES
# ---------------------------------------------------------

def test_multiple_documentation_files(
    valid_empty_graph,
):
    repository = {
        "files": [
            {
                "path": "README.md",
                "file_type": "documentation",
                "analysis": {
                    "content": "calculate_price",
                    "sections": [],
                    "paragraph_details": [
                        {
                            "text": "calculate_price",
                            "start_line": 1,
                            "end_line": 1,
                        }
                    ],
                },
            },
            {
                "path": "docs/pricing.md",
                "file_type": "documentation",
                "analysis": {
                    "content": "calculate_price",
                    "sections": [],
                    "paragraph_details": [
                        {
                            "text": "calculate_price",
                            "start_line": 1,
                            "end_line": 1,
                        }
                    ],
                },
            },
        ]
    }

    result = map_documentation_impact(
        repository,
        {
            "affected_components": [
                {
                    "file_path": "src/pricing.py",
                    "qualified_name": "calculate_price",
                }
            ]
        },
        valid_empty_graph,
    )

    assert result["success"] is True
    assert result["summary"]["documentation_files_analyzed"] == 2
    assert result["summary"]["impacted_sections"] == 2


# ---------------------------------------------------------
# 8. INVALID DEPENDENCY GRAPH
# ---------------------------------------------------------

def test_invalid_dependency_graph_returns_failure():
    result = map_documentation_impact(
        {},
        {},
        {
            "success": False,
            "error": "Graph construction failed",
        },
    )

    assert result["success"] is False
    assert result["documentation_impacts"] == []
    assert result["unmatched_components"] == []
    assert result["error"] == "Graph construction failed"


# ---------------------------------------------------------
# 9. INVALID INPUT TYPES
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "repository, impact, graph",
    [
        (
            [],
            {},
            {"success": True, "nodes": [], "edges": []},
        ),
        (
            {},
            [],
            {"success": True, "nodes": [], "edges": []},
        ),
        (
            {},
            {},
            [],
        ),
    ],
)
def test_invalid_input_type_raises_error(
    repository,
    impact,
    graph,
):
    with pytest.raises(TypeError):
        map_documentation_impact(
            repository,
            impact,
            graph,
        )


# ---------------------------------------------------------
# 10. EMPTY DOCUMENTATION
# ---------------------------------------------------------

def test_empty_documentation_returns_no_impacts(
    valid_empty_graph,
):
    result = map_documentation_impact(
        {"files": []},
        {"affected_components": []},
        valid_empty_graph,
    )

    assert result["success"] is True
    assert result["documentation_impacts"] == []
    assert result["unmatched_components"] == []
    assert result["summary"]["documentation_files_analyzed"] == 0
    assert result["summary"]["sections_analyzed"] == 0
    assert result["summary"]["impacted_sections"] == 0


# ---------------------------------------------------------
# 11. DEPENDENCY PATH EVIDENCE PRESERVATION
# ---------------------------------------------------------

def test_preserves_dependency_path_evidence_in_documentation_mapping(
    repository_analysis,
    dependency_graph,
):
    dependency_path = [
        "component:src/checkout.py::Checkout.process",
        "component:src/pricing.py::calculate_price",
    ]

    dependency_path_nodes = [
        {
            "id": "component:src/checkout.py::Checkout.process",
            "file_path": "src/checkout.py",
            "qualified_name": "Checkout.process",
        },
        {
            "id": "component:src/pricing.py::calculate_price",
            "file_path": "src/pricing.py",
            "qualified_name": "calculate_price",
        },
    ]

    dependency_path_evidence = [
        {
            "source": "component:src/checkout.py::Checkout.process",
            "target": "component:src/pricing.py::calculate_price",
            "relationship": "calls",
            "line_number": 12,
        }
    ]

    impact_analysis = {
        "success": True,
        "impacts": [
            {
                "changed_component": {
                    "file_path": "src/pricing.py",
                    "qualified_name": "calculate_price",
                },
                "change_type": "modified",
                "direct_dependants": [],
                "indirect_dependants": [
                    {
                        "node": {
                            "file_path": "src/checkout.py",
                            "qualified_name": "Checkout.process",
                            "line_number": 12,
                        },
                        "depth": 1,
                        "relationship": "calls",
                        "evidence": [
                            {
                                "source": (
                                    "component:src/checkout.py::"
                                    "Checkout.process"
                                ),
                                "target": (
                                    "component:src/pricing.py::"
                                    "calculate_price"
                                ),
                                "relationship": "calls",
                                "line_number": 12,
                            }
                        ],
                        "path": dependency_path,
                        "path_nodes": dependency_path_nodes,
                        "path_evidence": dependency_path_evidence,
                    }
                ],
            }
        ],
    }

    result = map_documentation_impact(
        repository_analysis,
        impact_analysis,
        dependency_graph,
    )

    assert result["success"] is True

    checkout = next(
        item
        for item in result["documentation_impacts"]
        if item["heading"] == "Checkout"
    )

    # Select Checkout.process specifically.
    # The Checkout section also mentions calculate_price,
    # so selecting index 0 would select the changed component.
    checkout_component = next(
        component
        for component in checkout["matched_components"]
        if "Checkout.process" in component["identifiers"]
    )

    evidence = checkout_component["code_evidence"]

    assert evidence["dependency_path"] == dependency_path
    assert evidence["dependency_path_nodes"] == dependency_path_nodes
    assert evidence["dependency_path_evidence"] == (
        dependency_path_evidence
    )

    assert evidence["depth"] == 1
    assert evidence["relationship"] == "calls"
    assert evidence["dependency_evidence"]


# ---------------------------------------------------------
# 12. IMPACT CLASSIFICATION
# ---------------------------------------------------------

def test_preserves_direct_and_indirect_impact_classification(
    repository_analysis,
    dependency_graph,
    change_report,
):
    result = map_documentation_impact(
        repository_analysis,
        {
            "success": True,
            "affected_components": [
                {
                    "file_path": "src/checkout.py",
                    "qualified_name": "Checkout.process",
                    "impact_type": "indirect",
                    "line_number": 12,
                }
            ],
        },
        dependency_graph,
        change_report,
    )

    pricing = next(
        item
        for item in result["documentation_impacts"]
        if item["heading"] == "Pricing"
    )

    checkout = next(
        item
        for item in result["documentation_impacts"]
        if item["heading"] == "Checkout"
    )

    assert pricing["matched_components"][0]["impact_type"] == "direct"
    assert checkout["matched_components"][0]["impact_type"] == "indirect"

    assert pricing["direct_matches"] == 1
    assert checkout["indirect_matches"] == 1


# ---------------------------------------------------------
# 13. SUMMARY COUNTS
# ---------------------------------------------------------

def test_returns_correct_summary_counts(
    repository_analysis,
    impact_analysis,
    dependency_graph,
    change_report,
):
    result = map_documentation_impact(
        repository_analysis,
        impact_analysis,
        dependency_graph,
        change_report,
    )

    summary = result["summary"]

    assert summary["documentation_files_analyzed"] == 1
    assert summary["sections_analyzed"] == 2
    assert summary["impacted_sections"] == 2
    assert summary["unimpacted_sections"] == 0
    assert summary["components_matched"] == 2
    assert summary["components_unmatched"] == 0
    assert summary["dependency_graph_nodes"] == 2
    assert summary["dependency_graph_edges"] == 1
