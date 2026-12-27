
import math

from sqlalchemy.orm import Session

from app.models.project_version import ProjectVersion
from app.models.version_performance_history import (
    VersionPerformanceHistory,
)


class PerformanceHistoryComparisonError(Exception):
    """Raised when historical performance comparison fails."""


def _validate_threshold(name: str, value: float) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(
            f"{name} must be a non-negative finite number."
        )


def _compare_metric(
    previous_value,
    current_value,
    regression_threshold_percent,
    improvement_threshold_percent,
):
    if (
        previous_value is None
        or current_value is None
        or isinstance(previous_value, bool)
        or isinstance(current_value, bool)
        or not isinstance(previous_value, (int, float))
        or not isinstance(current_value, (int, float))
        or not math.isfinite(previous_value)
        or not math.isfinite(current_value)
        or previous_value <= 0
        or current_value < 0
    ):
        status = "inconclusive"
        change_percent = None

    else:
        change_percent = (
            (current_value - previous_value)
            / previous_value
        ) * 100

        if not math.isfinite(change_percent):
            status = "inconclusive"
            change_percent = None

        elif change_percent >= regression_threshold_percent:
            status = "regression"

        elif change_percent <= -improvement_threshold_percent:
            status = "improvement"

        else:
            status = "stable"

    return {
        "previous_value": previous_value,
        "current_value": current_value,
        "change_percent": change_percent,
        "status": status,
    }


def _determine_overall_status(
    execution_time_status,
    memory_status,
):
    statuses = {
        execution_time_status,
        memory_status,
    }

    if "regression" in statuses:
        return "regression"

    if statuses == {"improvement"}:
        return "improvement"

    if statuses == {"stable"}:
        return "stable"

    return "inconclusive"


def compare_version_performance(
    previous_record: VersionPerformanceHistory,
    current_record: VersionPerformanceHistory,
    regression_threshold_percent: float = 10.0,
    improvement_threshold_percent: float = 10.0,
) -> dict:
    """
    Compare two persisted performance-history records.

    Higher execution time and memory usage are treated as worse.
    """

    if previous_record is None or current_record is None:
        raise ValueError(
            "Both previous and current performance records are required."
        )

    _validate_threshold(
        "regression_threshold_percent",
        regression_threshold_percent,
    )

    _validate_threshold(
        "improvement_threshold_percent",
        improvement_threshold_percent,
    )

    execution_time = _compare_metric(
        previous_record.median_execution_time_ms,
        current_record.median_execution_time_ms,
        regression_threshold_percent,
        improvement_threshold_percent,
    )

    # A stored memory number is not sufficient evidence that the
    # measurement was actually available.
    if (
        previous_record.memory_measurement_available is False
        or current_record.memory_measurement_available is False
    ):
        memory = _compare_metric(
            None,
            None,
            regression_threshold_percent,
            improvement_threshold_percent,
        )
    else:
        memory = _compare_metric(
            previous_record.peak_traced_memory_bytes,
            current_record.peak_traced_memory_bytes,
            regression_threshold_percent,
            improvement_threshold_percent,
        )

    overall_status = _determine_overall_status(
        execution_time["status"],
        memory["status"],
    )

    return {
        "previous_version_id": previous_record.project_version_id,
        "current_version_id": current_record.project_version_id,
        "measurement_type": "repository_analysis_pipeline",
        "overall_status": overall_status,
        "execution_time": execution_time,
        "peak_traced_memory": memory,
        "thresholds": {
            "regression_percent": regression_threshold_percent,
            "improvement_percent": improvement_threshold_percent,
        },
    }


def get_project_performance_history(
    db: Session,
    project_id: int,
    regression_threshold_percent: float = 10.0,
    improvement_threshold_percent: float = 10.0,
) -> dict:
    """
    Retrieve and compare persisted performance history for a project.

    The latest benchmark record is selected for each project version.
    Versions without benchmark records remain visible in the timeline.
    """

    if (
        isinstance(project_id, bool)
        or not isinstance(project_id, int)
        or project_id <= 0
    ):
        raise ValueError(
            "project_id must be a positive integer."
        )

    _validate_threshold(
        "regression_threshold_percent",
        regression_threshold_percent,
    )

    _validate_threshold(
        "improvement_threshold_percent",
        improvement_threshold_percent,
    )

    versions = (
        db.query(ProjectVersion)
        .filter(ProjectVersion.project_id == project_id)
        .order_by(
            ProjectVersion.version_number.asc(),
            ProjectVersion.id.asc(),
        )
        .all()
    )

    if not versions:
        raise ValueError(
            "No project versions found."
        )

    version_ids = [
        version.id
        for version in versions
    ]

    records = (
        db.query(VersionPerformanceHistory)
        .filter(
            VersionPerformanceHistory.project_version_id.in_(
                version_ids
            )
        )
        .order_by(
            VersionPerformanceHistory.created_at.asc(),
            VersionPerformanceHistory.id.asc(),
        )
        .all()
    )

    latest_records = {}

    for record in records:
        latest_records[record.project_version_id] = record

    timeline = []

    for version in versions:
        record = latest_records.get(version.id)

        version_entry = {
            "project_version_id": version.id,
            "version_number": version.version_number,
            "created_at": version.created_at,
            "benchmark_available": record is not None,
            "performance": None,
        }

        if record is not None:
            version_entry["performance"] = {
                "history_id": record.id,
                "measurement_type": record.measurement_type,
                "repeats": record.repeats,
                "warmup_runs": record.warmup_runs,
                "total_files": record.total_files,
                "total_errors": record.total_errors,
                "average_execution_time_ms": (
                    record.average_execution_time_ms
                ),
                "median_execution_time_ms": (
                    record.median_execution_time_ms
                ),
                "minimum_execution_time_ms": (
                    record.minimum_execution_time_ms
                ),
                "maximum_execution_time_ms": (
                    record.maximum_execution_time_ms
                ),
                "peak_traced_memory_bytes": (
                    record.peak_traced_memory_bytes
                ),
                "memory_measurement_available": (
                    record.memory_measurement_available
                ),
            }

        timeline.append(version_entry)

    benchmarked_versions = [
        (version, latest_records[version.id])
        for version in versions
        if version.id in latest_records
    ]

    comparisons = []

    for index in range(1, len(benchmarked_versions)):
        previous_version, previous_record = (
            benchmarked_versions[index - 1]
        )

        current_version, current_record = (
            benchmarked_versions[index]
        )

        comparison = compare_version_performance(
            previous_record=previous_record,
            current_record=current_record,
            regression_threshold_percent=(
                regression_threshold_percent
            ),
            improvement_threshold_percent=(
                improvement_threshold_percent
            ),
        )

        comparison["previous_version_number"] = (
            previous_version.version_number
        )

        comparison["current_version_number"] = (
            current_version.version_number
        )

        comparisons.append(comparison)

    return {
        "success": True,
        "project_id": project_id,
        "measurement_type": "repository_analysis_pipeline",
        "total_versions": len(versions),
        "benchmarked_versions": len(benchmarked_versions),
        "versions_without_benchmarks": (
            len(versions) - len(benchmarked_versions)
        ),
        "total_comparisons": len(comparisons),
        "thresholds": {
            "regression_percent": regression_threshold_percent,
            "improvement_percent": improvement_threshold_percent,
        },
        "timeline": timeline,
        "comparisons": comparisons,
        "limitations": [
            "Only the latest saved benchmark for each version is used.",
            "Comparisons use persisted measurements and may be affected by machine load and filesystem caching.",
            "Peak traced memory measures Python allocations tracked by tracemalloc, not total process memory.",
            "The measurements describe SynCode's repository-analysis pipeline, not execution of the analysed application.",
        ],
    }
