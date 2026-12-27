import pytest

from app.services import documentation_impact_service as service
from app.ai.suggestion_generator import GeminiGenerationError


def test_extract_added_function():
    report = {
        "function_changes": {
            "added": [
                {
                    "file_path": "app/utils.py",
                    "function": {"name": "calculate"},
                }
            ]
        }
    }

    result = service._extract_changed_components(report)

    assert result == [
        {
            "file_path": "app/utils.py",
            "name": "calculate",
            "qualified_name": "calculate",
            "change_type": "added",
        }
    ]


def test_extract_modified_function():
    report = {
        "function_changes": {
            "modified": [
                {
                    "file_path": "app/utils.py",
                    "name": "calculate",
                    "old": {"name": "calculate"},
                    "new": {"name": "calculate"},
                }
            ]
        }
    }

    result = service._extract_changed_components(report)

    assert result[0]["change_type"] == "modified"
    assert result[0]["qualified_name"] == "calculate"


def test_extract_removed_function():
    report = {
        "function_changes": {
            "removed": [
                {
                    "file_path": "app/utils.py",
                    "function": {"name": "calculate"},
                }
            ]
        }
    }

    result = service._extract_changed_components(report)

    assert result[0]["change_type"] == "removed"


def test_extract_added_class():
    report = {
        "class_changes": {
            "added": [
                {
                    "file_path": "app/service.py",
                    "class": {"name": "PaymentService"},
                }
            ]
        }
    }

    result = service._extract_changed_components(report)

    assert result[0]["qualified_name"] == "PaymentService"
    assert result[0]["change_type"] == "added"


def test_extract_modified_class_method():
    report = {
        "class_changes": {
            "modified": [
                {
                    "file_path": "app/service.py",
                    "name": "PaymentService",
                    "method_changes": {
                        "modified": [
                            {"name": "process_payment"}
                        ]
                    },
                }
            ]
        }
    }

    result = service._extract_changed_components(report)

    assert len(result) == 2

    method = result[1]

    assert method["qualified_name"] == (
        "PaymentService.process_payment"
    )
    assert method["change_type"] == "modified"


def test_empty_report():
    result = service._extract_changed_components({})

    assert result == []


def test_gemini_failure_preserves_deterministic_analysis(
    tmp_path,
    monkeypatch,
):
    current_root = tmp_path / "current"
    previous_root = tmp_path / "previous"

    current_root.mkdir()
    previous_root.mkdir()

    current_analysis = {
        "total_files": 3,
        "total_errors": 0,
        "errors": [],
        "files": [],
    }

    dependencies = {
        "success": True,
        "summary": {"total_modules": 2},
    }

    graph = {
        "success": True,
        "summary": {"total_nodes": 2},
    }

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
        "summary": {"added_functions": 1},
    }

    impact_result = {
        "success": True,
        "impacts": [],
        "unmatched_changes": [],
        "affected_files": [],
        "summary": {},
        "error": None,
    }

    documentation_result = {
        "success": True,
        "documentation_impacts": [],
        "unmatched_components": [],
        "summary": {},
    }

    graph_result = {
        "success": True,
        "validation": {"errors": []},
    }

    performance_result = {
        "success": True,
        "comparison": {"overall_status": "stable"},
    }

    monkeypatch.setattr(
        service,
        "analyze_repository",
        lambda path: current_analysis,
    )

    monkeypatch.setattr(
        service,
        "resolve_repository_dependencies",
        lambda path: dependencies,
    )

    monkeypatch.setattr(
        service,
        "build_dependency_graph",
        lambda result: graph,
    )

    monkeypatch.setattr(
        service,
        "generate_code_change_report",
        lambda previous, current: change_report,
    )

    monkeypatch.setattr(
        service,
        "analyze_change_impact",
        lambda dependency_graph, changes: impact_result,
    )

    monkeypatch.setattr(
        service,
        "map_documentation_impact",
        lambda **kwargs: documentation_result,
    )

    monkeypatch.setattr(
        service,
        "build_documentation_impact_graph",
        lambda **kwargs: graph_result,
    )

    monkeypatch.setattr(
        service,
        "analyze_version_performance",
        lambda **kwargs: performance_result,
    )

    monkeypatch.setattr(
        service,
        "generate_documentation_suggestions",
        lambda **kwargs: (
            (_ for _ in ()).throw(
                GeminiGenerationError("Gemini unavailable")
            )
        ),
    )

    result = service.analyze_repository_documentation(
        str(current_root),
        str(previous_root),
    )

    assert result["ai_status"] == "unavailable"
    assert result["ai_error"]

    assert result["analysis"]["ai_status"] == "unavailable"
    assert result["analysis"]["suggested_updates"] == []

    assert result["changed_components"] == [
        {
            "file_path": "app/utils.py",
            "name": "calculate",
            "qualified_name": "calculate",
            "change_type": "added",
        }
    ]

    assert result["change_report"] == change_report
    assert result["impact_analysis"]["success"] is True
    assert result["documentation_impact"]["success"] is True
    assert result["documentation_impact_graph"] == graph_result
    assert result["performance_analysis"] == performance_result

    assert result["repository_analysis"]["total_files"] == 3


def test_gemini_success_marks_ai_available(
    tmp_path,
    monkeypatch,
):
    current_root = tmp_path / "current"
    current_root.mkdir()

    current_analysis = {
        "total_files": 2,
        "total_errors": 0,
        "errors": [],
        "files": [],
    }

    dependencies = {
        "success": True,
        "summary": {},
    }

    graph = {
        "success": True,
        "summary": {},
    }

    graph_result = {
        "success": True,
        "validation": {"errors": []},
    }

    ai_result = {
        "code_analysis": {
            "summary": "Analysis completed.",
            "changed_components": [],
        },
        "documentation_analysis": {
            "summary": "Documentation checked.",
            "outdated_documentation": [],
            "missing_documentation": [],
        },
        "suggested_updates": [],
        "limitations": [],
    }

    monkeypatch.setattr(
        service,
        "analyze_repository",
        lambda path: current_analysis,
    )

    monkeypatch.setattr(
        service,
        "resolve_repository_dependencies",
        lambda path: dependencies,
    )

    monkeypatch.setattr(
        service,
        "build_dependency_graph",
        lambda result: graph,
    )

    monkeypatch.setattr(
        service,
        "build_documentation_impact_graph",
        lambda **kwargs: graph_result,
    )

    monkeypatch.setattr(
        service,
        "generate_documentation_suggestions",
        lambda **kwargs: ai_result,
    )

    result = service.analyze_repository_documentation(
        str(current_root)
    )

    assert result["ai_status"] == "available"
    assert result["ai_error"] is None
    assert result["analysis"] == ai_result