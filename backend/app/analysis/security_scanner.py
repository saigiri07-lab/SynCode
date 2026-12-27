
import json
import subprocess
import sys
from pathlib import Path


def scan_repository_security(
    repository_path: str,
    severity: str = "LOW",
    confidence: str = "LOW",
) -> dict:

    root = Path(repository_path).resolve()

    if not root.exists():
        raise FileNotFoundError("Repository directory does not exist")

    if not root.is_dir():
        raise NotADirectoryError("Repository path must be a directory")

    valid_levels = {"LOW", "MEDIUM", "HIGH"}

    if severity not in valid_levels:
        raise ValueError("Invalid severity level")

    if confidence not in valid_levels:
        raise ValueError("Invalid confidence level")

    command = [
        sys.executable,
        "-m",
        "bandit",
        "-r",
        str(root),
        "-f",
        "json",
        "-ll" if severity == "LOW" else "-lll" if severity == "HIGH" else "-l",
        "-ii" if confidence == "LOW" else "-iii" if confidence == "HIGH" else "-i",
    ]

    process = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )

    try:
        report = json.loads(process.stdout)

    except json.JSONDecodeError:
        return {
            "success": False,
            "total_issues": 0,
            "issues": [],
            "error": process.stderr or "Unable to parse Bandit report",
        }

    results = report.get("results", [])

    issues = [
        {
            "filename": item.get("filename"),
            "line_number": item.get("line_number"),
            "test_id": item.get("test_id"),
            "test_name": item.get("test_name"),
            "issue_text": item.get("issue_text"),
            "severity": item.get("issue_severity"),
            "confidence": item.get("issue_confidence"),
        }
        for item in results
    ]

    return {
        "success": True,
        "total_issues": len(issues),
        "issues": issues,
        "metrics": report.get("metrics", {}),
        "error": None,
    }
