
import app.services.documentation_impact_service as service


def test_trace_version_impacts_passes_modified_components(monkeypatch):
    captured = {}

    def fake_analyze_change_impact(graph, changes):
        captured["graph"] = graph
        captured["changes"] = changes

        return {
            "success": True,
            "impacts": [{"change_type": "modified"}],
            "unmatched_changes": [],
            "affected_files": [],
            "summary": {},
            "error": None,
        }

    monkeypatch.setattr(
        service,
        "analyze_change_impact",
        fake_analyze_change_impact,
    )

    components = [
        {
            "file_path": "app/utils.py",
            "name": "calculate",
            "qualified_name": "calculate",
            "change_type": "added",
        }
    ]

    graph = {"nodes": [], "edges": []}

    result = service._trace_version_impacts(
        components, graph, "added"
    )

    assert captured["graph"] == graph
    assert captured["changes"][0]["change_type"] == "modified"
    assert result["impacts"][0]["change_type"] == "added"


def test_trace_version_impacts_ignores_other_change_types():
    components = [
        {
            "file_path": "app/utils.py",
            "name": "calculate",
            "qualified_name": "calculate",
            "change_type": "modified",
        }
    ]

    result = service._trace_version_impacts(
        components, {}, "added"
    )

    assert result["success"] is True
    assert result["impacts"] == []
    assert result["unmatched_changes"] == []


def test_combine_impact_results():
    new_impact = {
        "impacts": [{"change_type": "added"}],
        "unmatched_changes": [],
        "affected_files": [
            {
                "file_path": "app/utils.py",
                "affected_components": [
                    {"component": "calculate", "depth": 1}
                ],
            }
        ],
    }

    old_impact = {
        "impacts": [{"change_type": "removed"}],
        "unmatched_changes": [],
        "affected_files": [
            {
                "file_path": "app/service.py",
                "affected_components": [
                    {"component": "process", "depth": 1}
                ],
            }
        ],
    }

    result = service._combine_impact_results(
        new_impact,
        old_impact,
        [{"name": "calculate"}, {"name": "process"}],
    )

    assert result["success"] is True
    assert len(result["impacts"]) == 2
    assert result["summary"]["total_changed_components"] == 2
    assert result["summary"]["total_affected_files"] == 2
    assert result["summary"]["total_affected_components"] == 2


def test_combine_impact_results_same_file():
    first = {
        "impacts": [],
        "unmatched_changes": [],
        "affected_files": [
            {
                "file_path": "app/utils.py",
                "affected_components": [
                    {"component": "calculate"}
                ],
            }
        ],
    }

    second = {
        "impacts": [],
        "unmatched_changes": [],
        "affected_files": [
            {
                "file_path": "app/utils.py",
                "affected_components": [
                    {"component": "validate"}
                ],
            }
        ],
    }

    result = service._combine_impact_results(
        first, second, []
    )

    assert len(result["affected_files"]) == 1
    assert result["affected_files"][0]["total_affected"] == 2


def test_extract_documentation_text():
    repository_analysis = {
        "files": [
            {
                "path": "README.md",
                "file_type": "documentation",
                "analysis": {
                    "sections": [
                        {
                            "heading": "Installation",
                            "content": "Install the application.",
                        },
                        {
                            "heading": "Usage",
                            "content": "Run the application.",
                        },
                    ],
                },
            },
            {
                "path": "app.py",
                "file_type": "python_source",
                "analysis": {},
            },
        ]
    }

    result = service._extract_documentation_text(
        repository_analysis
    )

    assert "README.md" in result
    assert "Installation" in result
    assert "Install the application." in result
    assert "Usage" in result
    assert "app.py" not in result


def test_extract_documentation_text_without_sections():
    repository_analysis = {
        "files": [
            {
                "path": "README.md",
                "file_type": "documentation",
                "analysis": {
                    "content": "Project overview and instructions."
                },
            }
        ]
    }

    result = service._extract_documentation_text(
        repository_analysis
    )

    assert "Project overview and instructions." in result


def test_serialize_context():
    data = {
        "component": "calculate",
        "change_type": "modified",
    }

    result = service._serialize_context(data, 1000)

    assert '"calculate"' in result
    assert '"modified"' in result


def test_serialize_context_truncation_preserves_valid_json():
    import json

    data = {"content": "A" * 1000}

    result = service._serialize_context(data, 100)
    parsed = json.loads(result)

    assert len(result) <= 100
    assert "Evidence excerpt shortened" in parsed["content"]
    assert parsed["content"].startswith("A")
