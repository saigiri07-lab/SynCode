
from app.analysis.dependency_resolver import (
    resolve_repository_dependencies,
)

from app.analysis.dependency_graph import (
    build_dependency_graph,
    get_transitive_dependants,
)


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


def test_build_graph(tmp_path):

    graph = create_graph(tmp_path)

    assert graph["success"] is True
    assert graph["summary"]["total_nodes"] > 0
    assert graph["summary"]["total_edges"] > 0


def test_graph_contains_component_nodes(tmp_path):

    graph = create_graph(tmp_path)

    component_nodes = [
        node for node in graph["nodes"]
        if node["type"] in {
            "function", "method", "class", "async_function"
        }
    ]

    assert len(component_nodes) == 3


def test_graph_contains_import_edges(tmp_path):

    graph = create_graph(tmp_path)

    imports = [
        edge for edge in graph["edges"]
        if edge["type"] == "imports"
    ]

    assert len(imports) == 2


def test_graph_contains_call_edges(tmp_path):

    graph = create_graph(tmp_path)

    calls = [
        edge for edge in graph["edges"]
        if edge["type"] == "calls"
    ]

    assert len(calls) == 2


def test_find_direct_and_indirect_dependants(tmp_path):

    graph = create_graph(tmp_path)

    target = next(
        node["id"]
        for node in graph["nodes"]
        if node["type"] == "function"
        and node["name"] == "calculate_price"
    )

    result = get_transitive_dependants(graph, target)

    assert result["success"] is True
    assert result["total_dependants"] >= 2

    depths = [
        item["depth"]
        for item in result["dependants"]
    ]

    assert 1 in depths
    assert 2 in depths


def test_missing_target_node(tmp_path):

    graph = create_graph(tmp_path)

    result = get_transitive_dependants(
        graph,
        "component:missing.py::missing",
    )

    assert result["success"] is False


def test_circular_dependencies_do_not_loop(tmp_path):

    create_file(
        tmp_path,
        "first.py",
        """
from second import second_function

def first_function():
    return second_function()
"""
    )

    create_file(
        tmp_path,
        "second.py",
        """
from first import first_function

def second_function():
    return first_function()
"""
    )

    dependencies = resolve_repository_dependencies(
        str(tmp_path)
    )

    graph = build_dependency_graph(dependencies)

    target = next(
        node["id"]
        for node in graph["nodes"]
        if node["type"] == "function"
        and node["name"] == "first_function"
    )

    result = get_transitive_dependants(graph, target)

    assert result["success"] is True
    assert result["total_dependants"] >= 1


def test_invalid_dependency_data():

    graph = build_dependency_graph({
        "success": False
    })

    assert graph["success"] is False
    assert graph["nodes"] == []
    assert graph["edges"] == []


def test_graph_summary_counts(tmp_path):

    graph = create_graph(tmp_path)

    summary = graph["summary"]

    assert summary["total_nodes"] == len(graph["nodes"])
    assert summary["total_edges"] == len(graph["edges"])
    assert summary["import_edges"] == 2
    assert summary["call_edges"] == 2
