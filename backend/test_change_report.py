
from app.analysis.change_report import generate_code_change_report


def test_report_detects_file_changes():

    old = {
        "files": [
            {
                "path": "old.py",
                "file_type": "python_source",
                "size": 50,
                "analysis": {"functions": [], "classes": []},
            }
        ]
    }

    new = {
        "files": [
            {
                "path": "new.py",
                "file_type": "python_source",
                "size": 50,
                "analysis": {"functions": [], "classes": []},
            }
        ]
    }

    result = generate_code_change_report(old, new)

    assert result["summary"]["files_added"] == 1
    assert result["summary"]["files_removed"] == 1


def test_report_detects_function_changes():

    old = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {
                    "functions": [
                        {"name": "calculate", "parameters": ["price"]}
                    ],
                    "classes": [],
                },
            }
        ]
    }

    new = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 120,
                "analysis": {
                    "functions": [
                        {
                            "name": "calculate",
                            "parameters": ["price", "tax"],
                        }
                    ],
                    "classes": [],
                },
            }
        ]
    }

    result = generate_code_change_report(old, new)

    assert result["summary"]["functions_modified"] == 1
    assert result["function_changes"]["modified"][0]["name"] == "calculate"


def test_report_detects_added_and_removed_classes():

    old = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {
                    "functions": [],
                    "classes": [
                        {
                            "name": "OldCalculator",
                            "docstring": None,
                            "methods": [],
                        }
                    ],
                },
            }
        ]
    }

    new = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 120,
                "analysis": {
                    "functions": [],
                    "classes": [
                        {
                            "name": "NewCalculator",
                            "docstring": None,
                            "methods": [],
                        }
                    ],
                },
            }
        ]
    }

    result = generate_code_change_report(old, new)

    assert result["summary"]["classes_added"] == 1
    assert result["summary"]["classes_removed"] == 1


def test_report_detects_modified_class_method():

    old = {
        "files": [
            {
                "path": "calculator.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {
                    "functions": [],
                    "classes": [
                        {
                            "name": "Calculator",
                            "docstring": None,
                            "methods": [
                                {
                                    "name": "add",
                                    "parameters": ["self", "a", "b"],
                                }
                            ],
                        }
                    ],
                },
            }
        ]
    }

    new = {
        "files": [
            {
                "path": "calculator.py",
                "file_type": "python_source",
                "size": 120,
                "analysis": {
                    "functions": [],
                    "classes": [
                        {
                            "name": "Calculator",
                            "docstring": None,
                            "methods": [
                                {
                                    "name": "add",
                                    "parameters": ["self", "a", "b", "tax"],
                                }
                            ],
                        }
                    ],
                },
            }
        ]
    }

    result = generate_code_change_report(old, new)

    assert result["summary"]["classes_modified"] == 1

    method_changes = (
        result["class_changes"]["modified"][0]["method_changes"]
    )

    assert method_changes["modified"][0]["name"] == "add"


def test_report_for_identical_versions():

    version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {
                    "functions": [
                        {"name": "calculate", "parameters": ["price"]}
                    ],
                    "classes": [],
                },
            }
        ]
    }

    result = generate_code_change_report(version, version)

    assert result["summary"]["files_modified"] == 0
    assert result["summary"]["functions_added"] == 0
    assert result["summary"]["functions_removed"] == 0
    assert result["summary"]["functions_modified"] == 0
    assert result["summary"]["classes_added"] == 0
    assert result["summary"]["classes_removed"] == 0
    assert result["summary"]["classes_modified"] == 0
