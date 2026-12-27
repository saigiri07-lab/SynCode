
def generate_security_report(scan_result: dict) -> dict:

    issues = scan_result.get("issues", [])

    severity_counts = {
        "HIGH": 0,
        "MEDIUM": 0,
        "LOW": 0,
    }

    grouped_issues = {
        "HIGH": [],
        "MEDIUM": [],
        "LOW": [],
    }

    for issue in issues:

        severity = issue.get("severity", "").upper()

        if severity in severity_counts:
            severity_counts[severity] += 1
            grouped_issues[severity].append(issue)

    total_issues = len(issues)

    return {
        "success": scan_result.get("success", False),

        "summary": {
            "total_issues": total_issues,
            "high": severity_counts["HIGH"],
            "medium": severity_counts["MEDIUM"],
            "low": severity_counts["LOW"],
        },

        "severity_breakdown": severity_counts,

        "issues_by_severity": grouped_issues,

        "issues": issues,

        "error": scan_result.get("error"),
    }
