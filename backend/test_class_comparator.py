
from app.analysis.class_comparator import compare_classes


def test_added_class():

    result = compare_classes(
        [],
        [{"name": "Calculator", "docstring": None, "methods": []}]
    )

    assert len(result["added"]) == 1
    assert result["added"][0]["name"] == "Calculator"


def test_removed_class():

    result = compare_classes(
        [{"name": "Calculator", "docstring": None, "methods": []}],
        []
    )

    assert len(result["removed"]) == 1
    assert result["removed"][0]["name"] == "Calculator"


def test_unchanged_class():

    calculator = {
        "name": "Calculator",
        "docstring": "Performs calculations.",
        "methods": [
            {
                "name": "add",
                "parameters": ["self", "a", "b"],
                "docstring": None,
            }
        ],
    }

    result = compare_classes([calculator], [calculator])

    assert result["unchanged"] == ["Calculator"]
    assert result["modified"] == []


def test_modified_method():

    old_class = {
        "name": "Calculator",
        "docstring": None,
        "methods": [
            {
                "name": "add",
                "parameters": ["self", "a", "b"],
                "docstring": None,
            }
        ],
    }

    new_class = {
        "name": "Calculator",
        "docstring": None,
        "methods": [
            {
                "name": "add",
                "parameters": ["self", "a", "b", "tax"],
                "docstring": None,
            }
        ],
    }

    result = compare_classes([old_class], [new_class])

    assert len(result["modified"]) == 1

    method_changes = result["modified"][0]["method_changes"]

    assert len(method_changes["modified"]) == 1
    assert method_changes["modified"][0]["name"] == "add"


def test_added_and_removed_methods():

    old_class = {
        "name": "Calculator",
        "docstring": None,
        "methods": [
            {"name": "add", "parameters": ["self", "a", "b"]}
        ],
    }

    new_class = {
        "name": "Calculator",
        "docstring": None,
        "methods": [
            {"name": "subtract", "parameters": ["self", "a", "b"]}
        ],
    }

    result = compare_classes([old_class], [new_class])

    method_changes = result["modified"][0]["method_changes"]

    assert method_changes["added"][0]["name"] == "subtract"
    assert method_changes["removed"][0]["name"] == "add"


def test_modified_class_docstring():

    old_class = {
        "name": "Calculator",
        "docstring": "Old description",
        "methods": [],
    }

    new_class = {
        "name": "Calculator",
        "docstring": "New description",
        "methods": [],
    }

    result = compare_classes([old_class], [new_class])

    assert len(result["modified"]) == 1
    assert result["modified"][0]["docstring_changed"] is True
