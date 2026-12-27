
from app.analysis.change_report import generate_code_change_report


def test_complete_version_comparison_workflow():

    old_version = {
        "files": [
            {
                "path": "calculator.py",
                "file_type": "python_source",
                "size": 150,
                "analysis": {
                    "functions": [
                        {
                            "name": "calculate",
                            "parameters": ["price"],
                            "return_type": "float",
                        },
                        {
                            "name": "old_helper",
                            "parameters": [],
                            "return_type": None,
                        },
                    ],
                    "classes": [
                        {
                            "name": "Calculator",
                            "docstring": "Old calculator.",
                            "methods": [
                                {
                                    "name": "add",
                                    "parameters": ["self", "a", "b"],
                                    "return_type": None,
                                    "docstring": None,
                                }
                            ],
                        }
                    ],
                },
            },
            {
                "path": "old_module.py",
                "file_type": "python_source",
                "size": 80,
                "analysis": {
                    "functions": [
                        {
                            "name": "old_function",
                            "parameters": [],
                            "return_type": None,
                        }
                    ],
                    "classes": [],
                },
            },
        ]
    }

    new_version = {
        "files": [
            {
                "path": "calculator.py",
                "file_type": "python_source",
                "size": 200,
                "analysis": {
                    "functions": [
                        {
                            "name": "calculate",
                            "parameters": ["price", "tax"],
                            "return_type": "float",
                        },
                        {
                            "name": "new_helper",
                            "parameters": [],
                            "return_type": None,
                        },
                    ],
                    "classes": [
                        {
                            "name": "Calculator",
                            "docstring": "Updated calculator.",
                            "methods": [
                                {
                                    "name": "add",
                                    "parameters": ["self", "a", "b", "tax"],
                                    "return_type": None,
                                    "docstring": None,
                                },
                                {
                                    "name": "subtract",
                                    "parameters": ["self", "a", "b"],
                                    "return_type": None,
                                    "docstring": None,
                                },
                            ],
                        }
                    ],
                },
            },
            {
                "path": "new_module.py",
                "file_type": "python_source",
                "size": 90,
                "analysis": {
                    "functions": [
                        {
                            "name": "new_function",
                            "parameters": [],
                            "return_type": None,
                        }
                    ],
                    "classes": [],
                },
            },
        ]
    }

    report = generate_code_change_report(
        old_version,
        new_version,
    )

    # File-level changes
    assert report["summary"]["files_added"] == 1
    assert report["summary"]["files_removed"] == 1
    assert report["summary"]["files_modified"] == 1

    # Function-level changes
    assert report["summary"]["functions_added"] == 2
    assert report["summary"]["functions_removed"] == 2
    assert report["summary"]["functions_modified"] == 1

    # Class-level changes
    assert report["summary"]["classes_added"] == 0
    assert report["summary"]["classes_removed"] == 0
    assert report["summary"]["classes_modified"] == 1

    # Verify modified function
    modified_function = (
        report["function_changes"]["modified"][0]
    )

    assert modified_function["name"] == "calculate"
    assert modified_function["old"]["parameters"] == ["price"]
    assert modified_function["new"]["parameters"] == ["price", "tax"]

    # Verify modified class and its methods
    modified_class = (
        report["class_changes"]["modified"][0]
    )

    assert modified_class["name"] == "Calculator"
    assert modified_class["docstring_changed"] is True

    method_changes = modified_class["method_changes"]

    assert method_changes["added"][0]["name"] == "subtract"
    assert method_changes["modified"][0]["name"] == "add"
