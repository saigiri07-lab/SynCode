import pytest

import app.services.documentation_impact_service as service


def fake_repository_analysis(repository_path):
    return {
        "repository_path": repository_path,
        "total_files": 2,
        "total_errors": 0,
        "errors": [],
        "files": [
            {
                "path": "README.md",
                "file_type": "documentation",
                "analysis": {
                    "content": "Application documentation.",
                    "sections": [
                        {
                            "heading": "Usage",
                            "content": "Use calculate() to calculate totals.",
                        }
                    ],
                },
            },
            {
                "path": "app/utils.py",
                "file_type": "python_source",
                "analysis": {
                    "functions": [
                        {"name": "calculate"}
                    ],
                    "classes": [],
                },
            },
        ],
    }


def fake_ai_response():
    return {
        "code_analysis": {
            "summary": "One function was analysed.",
            "changed_components": [],
        },
        "documentation_analysis": {
            "summary": "Documentation was analysed.",
            "outdated_documentation": [],
            "missing_documentation": [],
        },
        "suggested_updates": [],
        "limitations": [],
    }


def install_initial_analysis_mocks(monkeypatch):
    captured = {}

    monkeypatch.setattr(
        service,
        "analyze_repository",
        fake_repository_analysis,
    )

    monkeypatch.setattr(
        service,
        "resolve_repository_dependencies",
        lambda path: {
            "success": True,
            "imports": [],
            "calls": [],
        },
    )

    monkeypatch.setattr(
        service,
        "build_dependency_graph",
        lambda dependencies: {
            "success": True,
            "nodes": [],
            "edges": [],
            "summary": {"nodes": 0, "edges": 0},
        },
    )

    def fake_generate_documentation_suggestions(
        code_changes,
        existing_documentation,
    ):
        captured["code_changes"] = code_changes
        captured["existing_documentation"] = (
            existing_documentation
        )
        return fake_ai_response()

    monkeypatch.setattr(
        service,
        "generate_documentation_suggestions",
        fake_generate_documentation_suggestions,
    )

    return captured


def test_initial_repository_analysis(tmp_path, monkeypatch):
    repository = tmp_path / "current"
    repository.mkdir()

    captured = install_initial_analysis_mocks(monkeypatch)

    result = service.analyze_repository_documentation(
        str(repository)
    )

    assert result["analysis"] == fake_ai_response()

    assert result["changed_components"] == []
    assert result["impact_analysis"]["impacts"] == []

    assert result["documentation_impact"]["success"] is True

    assert "README.md" in captured["existing_documentation"]
    assert "Usage" in captured["existing_documentation"]

    assert captured["code_changes"].strip()


def test_version_comparison_analysis(tmp_path, monkeypatch):
    previous_repository = tmp_path / "previous"
    current_repository = tmp_path / "current"

    previous_repository.mkdir()
    current_repository.mkdir()

    captured = install_initial_analysis_mocks(monkeypatch)

    change_report = {
        "function_changes": {
            "added": [
                {
                    "file_path": "app/utils.py",
                    "function": {"name": "calculate"},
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
    }

    monkeypatch.setattr(
        service,
        "generate_code_change_report",
        lambda old, new: change_report,
    )

    def fake_impact_analysis(graph, changes):
        return {
            "success": True,
            "impacts": [
                {
                    "changed_component": {
                        "file_path": "app/utils.py",
                        "qualified_name": "calculate",
                    },
                    "change_type": "modified",
                    "direct_dependants": [],
                    "indirect_dependants": [],
                }
            ],
            "unmatched_changes": [],
            "affected_files": [],
            "summary": {},
            "error": None,
        }

    monkeypatch.setattr(
        service,
        "analyze_change_impact",
        fake_impact_analysis,
    )

    monkeypatch.setattr(
        service,
        "map_documentation_impact",
        lambda **kwargs: {
            "success": True,
            "documentation_impacts": [],
            "unmatched_components": [],
            "summary": {
                "documentation_files_analyzed": 1,
                "sections_analyzed": 1,
                "impacted_sections": 0,
                "unimpacted_sections": 1,
                "components_matched": 0,
                "components_unmatched": 0,
            },
        },
    )

    result = service.analyze_repository_documentation(
        str(current_repository),
        str(previous_repository),
    )

    assert len(result["changed_components"]) == 1

    assert result["changed_components"][0]["name"] == "calculate"

    assert result["changed_components"][0]["change_type"] == "added"

    assert result["impact_analysis"]["success"] is True

    assert result["documentation_impact"]["success"] is True

    assert "DOCUMENTATION IMPACT MAPPING" in (
        captured["code_changes"]
    )


def test_invalid_current_repository_path():
    with pytest.raises(service.DocumentationImpactError):
        service.analyze_repository_documentation(
            "this_repository_does_not_exist"
        )


def test_invalid_previous_repository_path(tmp_path):
    current_repository = tmp_path / "current"
    current_repository.mkdir()

    with pytest.raises(service.DocumentationImpactError):
        service.analyze_repository_documentation(
            str(current_repository),
            str(tmp_path / "missing_previous"),
        )


def test_dependency_resolution_failure(tmp_path, monkeypatch):
    repository = tmp_path / "current"
    repository.mkdir()

    monkeypatch.setattr(
        service,
        "analyze_repository",
        fake_repository_analysis,
    )

    monkeypatch.setattr(
        service,
        "resolve_repository_dependencies",
        lambda path: {
            "success": False,
            "error": "Dependency resolution failed.",
        },
    )

    with pytest.raises(
        service.DocumentationImpactError,
        match="Dependency resolution failed",
    ):
        service.analyze_repository_documentation(
            str(repository)
        )


def test_gemini_failure_propagates(tmp_path, monkeypatch):
    repository = tmp_path / "current"
    repository.mkdir()

    install_initial_analysis_mocks(monkeypatch)

    def fake_gemini_failure(**kwargs):
        raise RuntimeError("Gemini unavailable")

    monkeypatch.setattr(
        service,
        "generate_documentation_suggestions",
        fake_gemini_failure,
    )

    with pytest.raises(RuntimeError, match="Gemini unavailable"):
        service.analyze_repository_documentation(
            str(repository)
        )