import pytest

from app.services import documentation_impact_service as service


def _dependency_graph():
    return {
        "success": True,
        "nodes": [
            {
                "id": "component:src.py::calculate",
                "type": "function",
                "name": "calculate",
                "qualified_name": "calculate",
                "file_path": "src.py",
                "line_number": 1,
                "end_line_number": 5,
            }
        ],
        "edges": [],
        "summary": {
            "total_nodes": 1,
            "total_edges": 0,
        },
        "error": None,
    }


def _repository_analysis():
    return {
        "files": [],
        "total_files": 1,
        "total_errors": 0,
        "errors": [],
    }


def _dependency_data():
    return {
        "success": True,
        "files": {},
        "import_dependencies": [],
        "call_dependencies": [],
    }


def _impact_result():
    return {
        "success": True,
        "impacts": [
            {
                "changed_component": {
                    "file_path": "src.py",
                    "name": "calculate",
                    "qualified_name": "calculate",
                },
                "change_type": "added",
                "direct_dependants": [],
                "indirect_dependants": [],
                "total_affected": 0,
            }
        ],
        "unmatched_changes": [],
        "affected_files": [],
        "summary": {},
        "error": None,
    }


def _documentation_mapping():
    return {
        "success": True,
        "documentation_impacts": [
            {
                "documentation_file": "README.md",
                "section_id": "usage",
                "heading": "Usage",
                "heading_level": 1,
                "parent_heading": None,
                "start_line": 1,
                "end_line": 8,
                "matched_components": [
                    {
                        "impact_type": "changed",
                        "code_evidence": {
                            "file_path": "src.py",
                            "identifiers": ["calculate"],
                            "line_number": 1,
                            "change_type": "added",
                        },
                        "documentation_evidence": [
                            "The Usage section mentions calculate."
                        ],
                    }
                ],
            }
        ],
        "unmatched_components": [],
        "summary": {
            "impacted_sections": 1,
        },
    }


def _install_common_mocks(monkeypatch):
    monkeypatch.setattr(
        service,
        "analyze_repository",
        lambda repository_path: _repository_analysis(),
    )

    monkeypatch.setattr(
        service,
        "resolve_repository_dependencies",
        lambda repository_path: _dependency_data(),
    )

    monkeypatch.setattr(
        service,
        "build_dependency_graph",
        lambda dependency_data: _dependency_graph(),
    )

    monkeypatch.setattr(
        service,
        "generate_documentation_suggestions",
        lambda code_changes, existing_documentation: {
            "suggestions": []
        },
    )


def test_initial_analysis_returns_documentation_impact_graph(
    tmp_path,
    monkeypatch,
):
    _install_common_mocks(monkeypatch)

    repository = tmp_path / "current"
    repository.mkdir()

    result = service.analyze_repository_documentation(
        str(repository)
    )

    graph = result["documentation_impact_graph"]

    assert graph["success"] is True
    assert graph["validation"]["valid"] is True
    assert graph["nodes"]
    assert "documentation_impact_graph" in result


def test_version_comparison_returns_integrated_impact_graph(
    tmp_path,
    monkeypatch,
):
    _install_common_mocks(monkeypatch)

    current_repository = tmp_path / "current"
    previous_repository = tmp_path / "previous"

    current_repository.mkdir()
    previous_repository.mkdir()

    monkeypatch.setattr(
        service,
        "generate_code_change_report",
        lambda previous, current: {
            "function_changes": {
                "added": [
                    {
                        "file_path": "src.py",
                        "function": {
                            "name": "calculate"
                        },
                    }
                ],
                "modified": [],
                "removed": [],
            },
            "class_changes": {
                "added": [],
                "modified": [],
                "removed": [],
            },
            "summary": {},
        },
    )

    monkeypatch.setattr(
        service,
        "analyze_change_impact",
        lambda graph, changes: _impact_result(),
    )

    monkeypatch.setattr(
        service,
        "map_documentation_impact",
        lambda **kwargs: _documentation_mapping(),
    )

    result = service.analyze_repository_documentation(
        str(current_repository),
        str(previous_repository),
    )

    graph = result["documentation_impact_graph"]

    assert graph["success"] is True
    assert graph["validation"]["valid"] is True

    assert any(
        node.get("changed") is True
        for node in graph["nodes"]
    )

    assert any(
        edge["type"] == "documented_by"
        for edge in graph["edges"]
    )

    assert result["documentation_impact"]["summary"][
        "impacted_sections"
    ] == 1


def test_graph_validation_failure_stops_service_analysis(
    tmp_path,
    monkeypatch,
):
    _install_common_mocks(monkeypatch)

    repository = tmp_path / "current"
    repository.mkdir()

    monkeypatch.setattr(
        service,
        "build_documentation_impact_graph",
        lambda **kwargs: {
            "success": False,
            "nodes": [],
            "edges": [],
            "summary": {},
            "validation": {
                "valid": False,
                "errors": ["Test graph validation failure."],
                "warnings": [],
            },
            "error": "Graph validation failed.",
        },
    )

    with pytest.raises(
        service.DocumentationImpactError,
        match="Test graph validation failure",
    ):
        service.analyze_repository_documentation(
            str(repository)
        )