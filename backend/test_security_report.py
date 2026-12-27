
from app.analysis.security_report import generate_security_report


def test_total_security_issues():
    scan = {
        "success": True,
        "issues": [
            {"severity": "HIGH"},
            {"severity": "MEDIUM"},
            {"severity": "LOW"},
        ],
    }

    report = generate_security_report(scan)

    assert report["summary"]["total_issues"] == 3


def test_severity_counts():
    scan = {
        "success": True,
        "issues": [
            {"severity": "HIGH"},
            {"severity": "HIGH"},
            {"severity": "MEDIUM"},
            {"severity": "LOW"},
        ],
    }

    report = generate_security_report(scan)

    assert report["summary"]["high"] == 2
    assert report["summary"]["medium"] == 1
    assert report["summary"]["low"] == 1


def test_issues_grouped_by_severity():
    scan = {
        "success": True,
        "issues": [
            {"severity": "HIGH", "test_id": "B307"},
            {"severity": "LOW", "test_id": "B101"},
        ],
    }

    report = generate_security_report(scan)

    assert len(report["issues_by_severity"]["HIGH"]) == 1
    assert len(report["issues_by_severity"]["LOW"]) == 1


def test_empty_security_report():
    report = generate_security_report({
        "success": True,
        "issues": [],
    })

    assert report["summary"]["total_issues"] == 0
    assert report["summary"]["high"] == 0
    assert report["summary"]["medium"] == 0
    assert report["summary"]["low"] == 0


def test_scan_failure_is_preserved():
    scan = {
        "success": False,
        "issues": [],
        "error": "Bandit execution failed",
    }

    report = generate_security_report(scan)

    assert report["success"] is False
    assert report["error"] == "Bandit execution failed"


def test_original_issue_details_are_preserved():
    issue = {
        "filename": "app.py",
        "line_number": 10,
        "test_id": "B307",
        "test_name": "blacklist",
        "issue_text": "Use of eval detected",
        "severity": "HIGH",
        "confidence": "HIGH",
    }

    report = generate_security_report({
        "success": True,
        "issues": [issue],
    })

    assert report["issues"][0] == issue
