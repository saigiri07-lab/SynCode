
from app.analysis.dependency_resolver import (
    resolve_repository_dependencies,
)
from app.analysis.dependency_graph import build_dependency_graph
from app.analysis.impact_analyzer import analyze_change_impact


def create_file(root, path, content):
    file_path = root / path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")


def create_graph(tmp_path):

    create_file(
        tmp_path,
        "pricing.py",
        """
def calculate_price(amount):
    return amount * 2
"""
    )

    create_file(
        tmp_path,
        "checkout.py",
        """
from pricing import calculate_price

def process_order(amount):
    return calculate_price(amount)
"""
    )

    create_file(
        tmp_path,
        "main.py",
        """
from checkout import process_order

def main():
    return process_order(100)
"""
    )

    dependencies = resolve_repository_dependencies(
        str(tmp_path)
    )

    return build_dependency_graph(dependencies)


def test_trace_modified_function(tmp_path):

    graph = create_graph(tmp_path)

    result = analyze_change_impact(
        graph,
        [{
            "file_path": "pricing.py",
            "name": "calculate_price",
            "change_type": "modified",
        }],
    )

    assert result["success"] is True
    assert result["summary"]["successfully_traced"] == 1
    assert result["summary"]["total_affected_components"] >= 2


def test_direct_and_indirect_impacts(tmp_path):

    graph = create_graph(tmp_path)

    result = analyze_change_impact(
        graph,
        [{
            "file_path": "pricing.py",
            "name": "calculate_price",
            "change_type": "modified",
        }],
    )

    impact = result["impacts"][0]

    assert len(impact["direct_dependants"]) >= 1
    assert len(impact["indirect_dependants"]) >= 1


def test_affected_files_are_grouped(tmp_path):

    graph = create_graph(tmp_path)

    result = analyze_change_impact(
        graph,
        [{
            "file_path": "pricing.py",
            "name": "calculate_price",
            "change_type": "modified",
        }],
    )

    paths = {
        item["file_path"]
        for item in result["affected_files"]
    }

    assert "checkout.py" in paths
    assert "main.py" in paths


def test_unmatched_component(tmp_path):

    graph = create_graph(tmp_path)

    result = analyze_change_impact(
        graph,
        [{
            "file_path": "missing.py",
            "name": "missing_function",
            "change_type": "modified",
        }],
    )

    assert result["summary"]["unmatched_changes"] == 1
    assert result["impacts"] == []


def test_ambiguous_component_name(tmp_path):

    create_file(
        tmp_path,
        "sample.py",
        """
def calculate():
    return 1

class Example:
    def calculate(self):
        return 2
"""
    )

    dependencies = resolve_repository_dependencies(
        str(tmp_path)
    )

    graph = build_dependency_graph(dependencies)

    result = analyze_change_impact(
        graph,
        [{
            "file_path": "sample.py",
            "name": "calculate",
            "change_type": "modified",
        }],
    )

    assert result["summary"]["unmatched_changes"] == 1
    assert result["unmatched_changes"][0]["reason"] == "ambiguous"


def test_qualified_name_resolves_ambiguity(tmp_path):

    create_file(
        tmp_path,
        "sample.py",
        """
def calculate():
    return 1

class Example:
    def calculate(self):
        return 2
"""
    )

    dependencies = resolve_repository_dependencies(
        str(tmp_path)
    )

    graph = build_dependency_graph(dependencies)

    result = analyze_change_impact(
        graph,
        [{
            "file_path": "sample.py",
            "name": "calculate",
            "qualified_name": "Example.calculate",
            "change_type": "modified",
        }],
    )

    assert result["summary"]["successfully_traced"] == 1


def test_added_component_is_reported(tmp_path):

    graph = create_graph(tmp_path)

    result = analyze_change_impact(
        graph,
        [{
            "file_path": "pricing.py",
            "name": "calculate_price",
            "change_type": "added",
        }],
    )

    assert result["success"] is True
    assert result["impacts"][0]["change_type"] == "added"
    assert result["impacts"][0]["total_affected"] == 0


def test_multiple_changed_components(tmp_path):

    graph = create_graph(tmp_path)

    result = analyze_change_impact(
        graph,
        [
            {
                "file_path": "pricing.py",
                "name": "calculate_price",
                "change_type": "modified",
            },
            {
                "file_path": "checkout.py",
                "name": "process_order",
                "change_type": "modified",
            },
        ],
    )

    assert result["summary"]["total_changed_components"] == 2
    assert result["summary"]["successfully_traced"] == 2


def test_invalid_graph():

    result = analyze_change_impact(
        {"success": False},
        [],
    )

    assert result["success"] is False


def test_empty_change_list(tmp_path):

    graph = create_graph(tmp_path)

    result = analyze_change_impact(graph, [])

    assert result["success"] is True
    assert result["impacts"] == []
    assert result["summary"]["total_changed_components"] == 0
