
from app.analysis.function_comparator import compare_functions


def test_added_function():

    old = []

    new = [
        {
            "name": "calculate",
            "parameters": ["price"],
            "return_type": "float",
        }
    ]

    result = compare_functions(old, new)

    assert len(result["added"]) == 1
    assert result["added"][0]["name"] == "calculate"


def test_removed_function():

    old = [
        {
            "name": "calculate",
            "parameters": ["price"],
            "return_type": "float",
        }
    ]

    new = []

    result = compare_functions(old, new)

    assert len(result["removed"]) == 1
    assert result["removed"][0]["name"] == "calculate"


def test_modified_function():

    old = [
        {
            "name": "calculate",
            "parameters": ["price"],
            "return_type": "float",
        }
    ]

    new = [
        {
            "name": "calculate",
            "parameters": ["price", "tax"],
            "return_type": "float",
        }
    ]

    result = compare_functions(old, new)

    assert len(result["modified"]) == 1
    assert result["modified"][0]["name"] == "calculate"


def test_unchanged_function():

    function = {
        "name": "calculate",
        "parameters": ["price"],
        "return_type": "float",
    }

    result = compare_functions([function], [function])

    assert result["unchanged"] == ["calculate"]
    assert result["modified"] == []


def test_multiple_function_changes():

    old = [
        {"name": "calculate", "parameters": ["price"]},
        {"name": "display", "parameters": []},
    ]

    new = [
        {"name": "calculate", "parameters": ["price", "tax"]},
        {"name": "save", "parameters": []},
    ]

    result = compare_functions(old, new)

    assert [item["name"] for item in result["added"]] == ["save"]
    assert [item["name"] for item in result["removed"]] == ["display"]
    assert [item["name"] for item in result["modified"]] == ["calculate"]
