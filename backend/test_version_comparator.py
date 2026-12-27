
from app.analysis.version_comparator import compare_repository_versions


def test_detect_added_file():

    old_version = {
        "files": []
    }

    new_version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {"functions": []},
            }
        ]
    }

    result = compare_repository_versions(old_version, new_version)

    assert result["added_files"] == ["main.py"]
    assert result["summary"]["added"] == 1


def test_detect_removed_file():

    old_version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {"functions": []},
            }
        ]
    }

    new_version = {
        "files": []
    }

    result = compare_repository_versions(old_version, new_version)

    assert result["removed_files"] == ["main.py"]
    assert result["summary"]["removed"] == 1


def test_detect_modified_file():

    old_version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {"functions": ["old_function"]},
            }
        ]
    }

    new_version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 150,
                "analysis": {"functions": ["new_function"]},
            }
        ]
    }

    result = compare_repository_versions(old_version, new_version)

    assert result["modified_files"] == ["main.py"]
    assert result["summary"]["modified"] == 1


def test_detect_unchanged_file():

    old_version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {"functions": ["calculate"]},
            }
        ]
    }

    new_version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {"functions": ["calculate"]},
            }
        ]
    }

    result = compare_repository_versions(old_version, new_version)

    assert result["unchanged_files"] == ["main.py"]
    assert result["summary"]["unchanged"] == 1


def test_compare_multiple_files():

    old_version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {"functions": ["calculate"]},
            },
            {
                "path": "README.md",
                "file_type": "documentation",
                "size": 50,
                "analysis": {"content": "Old documentation"},
            },
        ]
    }

    new_version = {
        "files": [
            {
                "path": "main.py",
                "file_type": "python_source",
                "size": 100,
                "analysis": {"functions": ["calculate"]},
            },
            {
                "path": "config.py",
                "file_type": "python_source",
                "size": 80,
                "analysis": {"functions": []},
            },
        ]
    }

    result = compare_repository_versions(old_version, new_version)

    assert result["added_files"] == ["config.py"]
    assert result["removed_files"] == ["README.md"]
    assert result["unchanged_files"] == ["main.py"]

    assert result["summary"] == {
        "total_old_files": 2,
        "total_new_files": 2,
        "added": 1,
        "removed": 1,
        "modified": 0,
        "unchanged": 1,
    }
