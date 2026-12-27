
from app.analysis.function_change_detector import detect_function_changes


def test_detect_added_function():

    old = {
        "files": [
            {
                "path": "main.py",
                "analysis": {"functions": []},
            }
        ]
    }

    new = {
        "files": [
            {
                "path": "main.py",
                "analysis": {
                    "functions": [
                        {"name": "calculate", "parameters": ["price"]}
                    ]
                },
            }
        ]
    }

    result = detect_function_changes(old, new)

    assert result["total_added"] == 1
    assert result["added_functions"][0]["file_path"] == "main.py"


def test_detect_removed_function():

    old = {
        "files": [
            {
                "path": "main.py",
                "analysis": {
                    "functions": [
                        {"name": "calculate", "parameters": ["price"]}
                    ]
                },
            }
        ]
    }

    new = {
        "files": [
            {
                "path": "main.py",
                "analysis": {"functions": []},
            }
        ]
    }

    result = detect_function_changes(old, new)

    assert result["total_removed"] == 1
    assert result["removed_functions"][0]["function"]["name"] == "calculate"


def test_function_in_added_file():

    old = {"files": []}

    new = {
        "files": [
            {
                "path": "billing.py",
                "analysis": {
                    "functions": [
                        {"name": "calculate_tax", "parameters": ["price"]}
                    ]
                },
            }
        ]
    }

    result = detect_function_changes(old, new)

    assert result["total_added"] == 1
    assert result["added_functions"][0]["file_path"] == "billing.py"


def test_function_in_removed_file():

    old = {
        "files": [
            {
                "path": "billing.py",
                "analysis": {
                    "functions": [
                        {"name": "calculate_tax", "parameters": ["price"]}
                    ]
                },
            }
        ]
    }

    new = {"files": []}

    result = detect_function_changes(old, new)

    assert result["total_removed"] == 1
    assert result["removed_functions"][0]["file_path"] == "billing.py"


def test_no_function_changes():

    functions = [
        {"name": "calculate", "parameters": ["price"]}
    ]

    version = {
        "files": [
            {
                "path": "main.py",
                "analysis": {"functions": functions},
            }
        ]
    }

    result = detect_function_changes(version, version)

    assert result["total_added"] == 0
    assert result["total_removed"] == 0
