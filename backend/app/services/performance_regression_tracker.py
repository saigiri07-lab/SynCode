import math

from sqlalchemy.orm import Session

from app.services.performance_history_comparison import (
    get_project_performance_history,
)


class PerformanceRegressionError(Exception):
    """Raised when performance regression tracking fails."""


def _validate_severity_thresholds(
    medium_threshold_percent,
    high_threshold_percent,
):
    for name, value in (
        ("medium_threshold_percent", medium_threshold_percent),
        ("high_threshold_percent", high_threshold_percent),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError(
                f"{name} must be a non-negative finite number."
            )

    if high_threshold_percent < medium_threshold_percent:
        raise ValueError(
            "High severity threshold cannot be lower "
            "than medium severity threshold."
        )


def _classify_regression_severity(
    change_percent,
    comparison_threshold_percent,
    medium_threshold_percent,
    high_threshold_percent,
):
    if change_percent is None:
        return "inconclusive"

    if change_percent < comparison_threshold_percent:
        return "below_threshold"

    if change_percent >= high_threshold_percent:
        return "high"

    if change_percent >= medium_threshold_percent:
        return "medium"

    return "low"


def track_project_performance_regressions(
    db: Session,
    project_id: int,
    regression_threshold_percent: float = 10.0,
    improvement_threshold_percent: float = 10.0,
    medium_threshold_percent: float = 20.0,
    high_threshold_percent: float = 30.0,
) -> dict:
    """
    Identify performance regressions across a project's versions.

    Only comparisons classified as regressions by the historical
    comparison service are included.

    Severity is determined by the percentage increase in each
    regressed metric.
    """

    _validate_severity_thresholds(
        medium_threshold_percent,
        high_threshold_percent,
    )

    if medium_threshold_percent < regression_threshold_percent:
        raise ValueError(
            "Medium severity threshold cannot be lower than "
            "the regression comparison threshold."
        )

    history = get_project_performance_history(
        db=db,
        project_id=project_id,
        regression_threshold_percent=(
            regression_threshold_percent
        ),
        improvement_threshold_percent=(
            improvement_threshold_percent
        ),
    )

    regressions = []

    for comparison in history["comparisons"]:
        regressed_metrics = []

        for metric_name in (
            "execution_time",
            "peak_traced_memory",
        ):
            metric = comparison[metric_name]

            if metric["status"] != "regression":
                continue

            change_percent = metric["change_percent"]

            severity = _classify_regression_severity(
                change_percent=change_percent,
                comparison_threshold_percent=(
                    regression_threshold_percent
                ),
                medium_threshold_percent=(
                    medium_threshold_percent
                ),
                high_threshold_percent=(
                    high_threshold_percent
                ),
            )

            regressed_metrics.append({
                "metric": metric_name,
                "previous_value": metric["previous_value"],
                "current_value": metric["current_value"],
                "change_percent": change_percent,
                "severity": severity,
            })

        if not regressed_metrics:
            continue

        severity_order = {
            "low": 1,
            "medium": 2,
            "high": 3,
        }

        transition_severity = max(
            (
                metric["severity"]
                for metric in regressed_metrics
            ),
            key=lambda severity: severity_order[severity],
        )

        regressions.append({
            "previous_version_number": (
                comparison["previous_version_number"]
            ),
            "current_version_number": (
                comparison["current_version_number"]
            ),
            "previous_version_id": (
                comparison["previous_version_id"]
            ),
            "current_version_id": (
                comparison["current_version_id"]
            ),
            "severity": transition_severity,
            "regressed_metrics": regressed_metrics,
        })

    severity_counts = {
        "low": 0,
        "medium": 0,
        "high": 0,
    }

    for regression in regressions:
        severity_counts[regression["severity"]] += 1

    affected_versions = sorted({
        regression["current_version_number"]
        for regression in regressions
    })

    if severity_counts["high"]:
        overall_status = "high_regression_detected"
    elif severity_counts["medium"]:
        overall_status = "medium_regression_detected"
    elif severity_counts["low"]:
        overall_status = "low_regression_detected"
    elif history["total_comparisons"] == 0:
        overall_status = "insufficient_history"
    else:
        overall_status = "no_regression_detected"

    return {
        "success": True,
        "project_id": project_id,
        "overall_status": overall_status,
        "total_versions": history["total_versions"],
        "benchmarked_versions": history["benchmarked_versions"],
        "total_comparisons": history["total_comparisons"],
        "total_regressions": len(regressions),
        "affected_versions": affected_versions,
        "severity_counts": severity_counts,
        "thresholds": {
            "regression_percent": regression_threshold_percent,
            "improvement_percent": improvement_threshold_percent,
            "medium_severity_percent": medium_threshold_percent,
            "high_severity_percent": high_threshold_percent,
        },
        "regressions": regressions,
        "limitations": [
            "Regression detection compares the latest saved benchmark for each version.",
            "A regression is relative to the preceding version with an available benchmark.",
            "Severity is based on percentage change, not on a statistically established confidence interval.",
            "Machine load and filesystem caching can affect benchmark measurements.",
        ],
    }