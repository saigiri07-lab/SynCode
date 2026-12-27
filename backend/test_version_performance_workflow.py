import pytest

import app.services.documentation_impact_service as service


def fake_repository_analysis(repository_path):
    return {
        "repository_path": repository_path,
        "total_files": 1,
        "total_errors": 0,
        "errors": [],
        "files": [
            {
                "path": "README.md",
                "file_type": "documentation",
                "size": 24,
                "analysis": {
                    "content": "Project documentation.",
                    "sections": [],
                },
            }
        ],
    }


def fake_ai_response():
    return {
        "suggested_updates": [],
        "limitations": [],
    }


def install_common_mocks(monkeypatch):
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
            "summary": {},
        },
    )

    monkeypatch.setattr(
        service,
        "build_documentation_impact_graph",
        lambda **kwargs: {
            "success": True,
            "nodes": [],
            "edges": [],
            "validation": {"errors": []},
        },
    )

    monkeypatch.setattr(
        service,
        "generate_documentation_suggestions",
        lambda **kwargs: fake_ai_response(),
    )


def test_initial_analysis_has_no_performance_comparison(
    tmp_path,
    monkeypatch,
):
    repository = tmp_path / "current"
    repository.mkdir()

    install_common_mocks(monkeypatch)

    def unexpected_performance_call(**kwargs):
        pytest.fail(
            "Performance comparison should not run without a previous version."
        )

    monkeypatch.setattr(
        service,
        "analyze_version_performance",
        unexpected_performance_call,
    )

    result = service.analyze_repository_documentation(
        str(repository)
    )

    assert result["performance_analysis"] is None


def test_version_analysis_includes_performance_comparison(
    tmp_path,
    monkeypatch,
):
    previous_repository = tmp_path / "previous"
    current_repository = tmp_path / "current"

    previous_repository.mkdir()
    current_repository.mkdir()

    install_common_mocks(monkeypatch)

    expected_performance = {
        "success": True,
        "measurement_type": "repository_analysis_pipeline",
        "previous_version": {
            "median_execution_time_ms": 100,
            "peak_traced_memory_bytes": 1000,
        },
        "current_version": {
            "median_execution_time_ms": 120,
            "peak_traced_memory_bytes": 1100,
        },
        "comparison": {
            "overall_status": "regression",
        },
    }

    captured = {}

    def fake_performance_analysis(**kwargs):
        captured.update(kwargs)
        return expected_performance

    monkeypatch.setattr(
        service,
        "analyze_version_performance",
        fake_performance_analysis,
    )

    result = service.analyze_repository_documentation(
        str(current_repository),
        str(previous_repository),
    )

    assert result["performance_analysis"] == expected_performance

    assert captured["previous_repository_path"] == str(
        previous_repository.resolve()
    )

    assert captured["current_repository_path"] == str(
        current_repository.resolve()
    )


def test_performance_failure_is_not_silently_ignored(
    tmp_path,
    monkeypatch,
):
    previous_repository = tmp_path / "previous"
    current_repository = tmp_path / "current"

    previous_repository.mkdir()
    current_repository.mkdir()

    install_common_mocks(monkeypatch)

    monkeypatch.setattr(
        service,
        "analyze_version_performance",
        lambda **kwargs: (_ for _ in ()).throw(
            RuntimeError("Benchmark failed")
        ),
    )

    with pytest.raises(RuntimeError, match="Benchmark failed"):
        service.analyze_repository_documentation(
            str(current_repository),
            str(previous_repository),
        )